"""The model zoo: Linear regression, Ridge regression, Elastic net, and LightGBM.

One adapter per algorithm, all with the same contract:

    fit(train_frame, weights)      train on built feature rows with known demand
    observe(full_frame)            optional: see the as-of history
    predict(frame) -> np.ndarray   point forecast (P50) of demand for each row

All models predict demand relative to the dish's own recent level (`dish_mean4`, an as-of feature).
That makes them scale-free across dishes measured in plates, kg and pieces, and lets them learn
multiplicative effects such as "rain -6%" directly. Intervals are added afterwards by the conformal
calibrator, identically for every model, so models compete on equal terms.
"""

from __future__ import annotations

import time
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.linear_model import ElasticNet, LinearRegression, Ridge
from sklearn.preprocessing import StandardScaler

from foodwise.ml.features import FeatureSpec

try:
    import lightgbm as lgb

    HAS_LIGHTGBM = True
except Exception:  # noqa: BLE001
    HAS_LIGHTGBM = False

warnings.filterwarnings("ignore", message="X does not have valid feature names")
warnings.filterwarnings("ignore", category=UserWarning, module="lightgbm")

MODELS = ("linear_regression", "ridge", "elastic_net", "lightgbm")
FAMILIES = {
    "linear_regression": "linear",
    "ridge": "linear",
    "elastic_net": "linear",
    "lightgbm": "boosting",
}
LABELS = {
    "linear_regression": "Linear regression",
    "ridge": "Ridge regression",
    "elastic_net": "Elastic net",
    "lightgbm": "LightGBM",
}


# --------------------------------------------------------------------------- design matrix


def _ratio(a: pd.Series, b: pd.Series) -> pd.Series:
    return (a / b.where(b > 0)).fillna(1.0).clip(0, 5)


def design_matrix(frame: pd.DataFrame, spec: FeatureSpec, levels: dict[str, list[str]]) -> pd.DataFrame:
    cols = [c for c in spec.columns if c not in spec.categorical]
    x = frame[cols].astype(float).copy()
    x["lag7_ratio"] = _ratio(frame["dish_lag7"], frame["dish_mean4"])
    x["last_ratio"] = _ratio(frame["dish_last"], frame["dish_mean4"])
    x["ewm_ratio"] = _ratio(frame["dish_ewm"], frame["dish_mean4"])
    x["ff_trend"] = _ratio(frame["footfall_mean7"], frame["footfall_mean28"])
    x["ff_lag1_ratio"] = _ratio(frame["footfall_lag1"], frame["footfall_mean7"])
    x["ff_lag7_ratio"] = _ratio(frame["footfall_lag7"], frame["footfall_mean7"])
    x["dow_vs_mean4"] = _ratio(frame["dish_dow_mean"], frame["dish_mean4"])
    x["lag7_vs_dow"] = _ratio(frame["dish_lag7"], frame["dish_dow_mean"])
    x["ff_dow_ratio"] = _ratio(frame["footfall_dow_mean"], frame["footfall_mean28"])
    x["rsvp_vs_ff"] = np.where(
        frame["rsvp_known"] > 0,
        _ratio(frame["rsvp_eating_rate"] * frame["expected_diners"], frame["footfall_mean28"]),
        0.0,
    )
    for cat in spec.categorical:
        values = frame[cat].astype(str)
        for level in levels.get(cat, []):
            x[f"{cat}={level}"] = (values == level).astype(float)
    # The same day can push meals in opposite directions (rain empties the lunch hall but fills the
    # evening chai queue), so context effects are allowed to differ by meal.
    meals = frame["meal"].astype(str)
    for level in levels.get("meal", []):
        is_meal = (meals == level).to_numpy(dtype=float)
        for col in ("rain_prob", "is_exam", "is_weekend", "event_size", "is_holiday"):
            x[f"{col}|{level}"] = frame[col].to_numpy(dtype=float) * is_meal
    return x.fillna(0.0)


def target(frame: pd.DataFrame) -> np.ndarray:
    """Training target: observed demand, with sold-out servings replaced by their imputed demand."""
    col = "target" if "target" in frame else "demand"
    return frame[col].to_numpy(dtype=float)


def base_level(frame: pd.DataFrame) -> np.ndarray:
    """The dish's own recent level: its same-weekday average once seen twice, else its last four servings."""
    dow = frame["dish_dow_mean"].to_numpy(dtype=float)
    recent = frame["dish_mean4"].to_numpy(dtype=float)
    level = np.where(frame["dish_dow_n"].to_numpy(dtype=float) >= 2, dow, recent)
    return np.maximum(np.nan_to_num(level, nan=1.0), 0.5)


# --------------------------------------------------------------------------- adapters


@dataclass
class ZooModel:
    name: str
    spec: FeatureSpec = field(default_factory=FeatureSpec)
    levels: dict[str, list[str]] = field(default_factory=dict)
    fit_seconds: float = 0.0

    @property
    def family(self) -> str:
        return FAMILIES[self.name]

    def _learn_levels(self, frame: pd.DataFrame) -> None:
        self.levels = {c: sorted(frame[c].astype(str).unique().tolist()) for c in self.spec.categorical}

    def fit(self, frame: pd.DataFrame, weights: np.ndarray) -> ZooModel:
        return self

    def observe(self, full: pd.DataFrame) -> None:  # noqa: B027 - optional hook
        pass

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        raise NotImplementedError


class LinearRatio(ZooModel):
    """Linear models (OLS, Ridge, ElasticNet) on log(demand / recent level): coefficients read as % effects."""

    alpha: float | None = 1.0
    l1_ratio: float | None = None

    def fit(self, frame: pd.DataFrame, weights: np.ndarray) -> LinearRatio:
        t0 = time.perf_counter()
        self._learn_levels(frame)
        x = design_matrix(frame, self.spec, self.levels)
        self.columns = list(x.columns)
        arr = x.to_numpy(dtype=float)
        w = np.asarray(weights, dtype=float)
        # Compute weighted mean/variance directly via squared deviations (always >= 0) to avoid
        # sklearn StandardScaler's float-cancellation negative-variance sqrt RuntimeWarning on constant columns.
        w_sum = float(w.sum())
        mean = np.average(arr, axis=0, weights=w) if w_sum > 0 else arr.mean(axis=0)
        var = np.maximum(0.0, np.average((arr - mean) ** 2, axis=0, weights=w) if w_sum > 0 else arr.var(axis=0))
        scale = np.where(var <= 1e-12, 1.0, np.sqrt(var))
        self.scaler = StandardScaler()
        self.scaler.mean_ = mean
        self.scaler.var_ = var
        self.scaler.scale_ = scale
        self.scaler.n_features_in_ = arr.shape[1]
        self.scaler.n_samples_seen_ = arr.shape[0]
        y = np.log1p(target(frame)) - np.log1p(base_level(frame))
        if self.alpha is None:
            self.est = LinearRegression()
        elif self.l1_ratio is None:
            self.est = Ridge(alpha=self.alpha)
        else:
            self.est = ElasticNet(alpha=self.alpha, l1_ratio=self.l1_ratio, max_iter=5000)
        self.est.fit(self.scaler.transform(arr), y, sample_weight=weights)
        self.fit_seconds = time.perf_counter() - t0
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        x = design_matrix(frame, self.spec, self.levels)[self.columns].to_numpy(dtype=float)
        log_ratio = self.est.predict(self.scaler.transform(x))
        return np.maximum(0.0, np.expm1(np.log1p(base_level(frame)) + np.clip(log_ratio, -3, 3)))

    def coefficients(self) -> dict[str, float]:
        return dict(zip(self.columns, (self.est.coef_ / self.scaler.scale_).round(5).tolist(), strict=True))


class LightGBM(ZooModel):
    """LightGBM on demand / recent level, weighted by level so large dishes matter more."""

    def fit(self, frame: pd.DataFrame, weights: np.ndarray) -> LightGBM:
        t0 = time.perf_counter()
        self._learn_levels(frame)
        x = design_matrix(frame, self.spec, self.levels)
        self.columns = list(x.columns)
        base = base_level(frame)
        y = np.clip(target(frame) / base, 0, 3)
        min_child = min(25, max(5, len(frame) // 10))
        self.est = lgb.LGBMRegressor(
            n_estimators=350,
            learning_rate=0.04,
            num_leaves=24,
            min_child_samples=min_child,
            subsample=0.85,
            subsample_freq=1,
            colsample_bytree=0.8,
            reg_lambda=1.0,
            random_state=42,
            verbose=-1,
            n_jobs=2,
        )
        self.est.fit(x.to_numpy(), y, sample_weight=weights * base / base.mean())
        self.fit_seconds = time.perf_counter() - t0
        return self

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        x = design_matrix(frame, self.spec, self.levels)[self.columns]
        return np.maximum(0.0, self.est.predict(x.to_numpy()) * base_level(frame))


def make(name: str, spec: FeatureSpec | None = None) -> ZooModel:
    spec = spec or FeatureSpec()
    if name == "linear_regression":
        m = LinearRatio(name, spec)
        m.alpha, m.l1_ratio = None, None
        return m
    if name == "ridge":
        m = LinearRatio(name, spec)
        m.alpha, m.l1_ratio = 3.0, None
        return m
    if name == "elastic_net":
        m = LinearRatio(name, spec)
        m.alpha, m.l1_ratio = 0.002, 0.5
        return m
    if name == "lightgbm":
        if not HAS_LIGHTGBM:
            raise RuntimeError("LightGBM is not installed")
        return LightGBM(name, spec)
    raise ValueError(f"unknown model {name!r}")


def candidates_for_tier(tier: int = 0, has_footfall: bool = True) -> list[str]:
    """Train the four models: Linear regression, Ridge regression, Elastic net, and LightGBM."""
    names = ["linear_regression", "ridge", "elastic_net"]
    if HAS_LIGHTGBM:
        names.append("lightgbm")
    return names
