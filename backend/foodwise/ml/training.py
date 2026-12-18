"""Training pipeline for one canteen.

    validated logs -> as-of features -> walk-forward folds -> candidate models
    (Linear regression, Ridge regression, Elastic net, LightGBM) -> conformal calibration
    -> promotion gates -> register (champion / challenger / rejected)

The first model a canteen gets becomes champion directly (there is nothing to shadow against).
Later winners become challengers that must also win a live shadow period before promotion.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta

import numpy as np
import pandas as pd
from sqlalchemy import update
from sqlalchemy.orm import Session

from foodwise.config import get_settings
from foodwise.core.timeutil import local_today
from foodwise.db.base import tenant_session
from foodwise.db.models import Canteen, ModelVersion, Tenant
from foodwise.domain.newsvendor import QUANTILE_LEVELS, critical_ratio
from foodwise.domain.readiness import readiness
from foodwise.domain.settings import effective_settings
from foodwise.ml import registry, zoo
from foodwise.ml.data import dishes_frame, history_frame, inputs_for
from foodwise.ml.features import FeatureSpec, build
from foodwise.ml.selection import (
    Scored,
    check_gates,
    mae,
    make_folds,
    mse,
    r2_score,
    recommended,
    rmse,
    run_candidates,
    sample_weights,
    score,
)

log = logging.getLogger("foodwise.ml")
Progress = Callable[[str, float], None]


def canteen_costs(tenant_settings: dict, canteen: Canteen) -> dict:
    costs = dict(tenant_settings["costs"])
    costs.update(canteen.costs or {})
    return costs


def _fit_final(name: str, frame: pd.DataFrame, spec: FeatureSpec) -> zoo.ZooModel:
    w = sample_weights(frame)
    return zoo.make(name, spec).fit(frame, w)


def _backtest_series(frame: pd.DataFrame, oof: np.ndarray, q: np.ndarray | None, cr: float,
                     kg: np.ndarray) -> list[dict]:
    """Daily totals in kg (dishes are logged in plates, kg and pieces; kg is the common unit)."""
    mask = np.isfinite(oof) & frame["demand"].notna().to_numpy()
    if not mask.any():
        return []
    df = pd.DataFrame({
        "date": frame["service_date"].to_numpy()[mask],
        "actual": (frame["demand"].to_numpy(dtype=float) * kg)[mask],
        "p50": (oof * kg)[mask],
        "prepared": (frame["prepared"].to_numpy(dtype=float) * kg)[mask],
    })
    if q is not None:
        qm = q[mask]
        has = np.isfinite(qm[:, 0])
        rec = np.full(len(qm), np.nan)
        rec[has] = recommended(qm[has], cr)
        df["p10"] = qm[:, QUANTILE_LEVELS.index(0.1)] * kg[mask]
        df["p90"] = qm[:, QUANTILE_LEVELS.index(0.9)] * kg[mask]
        df["recommended"] = rec * kg[mask]
    daily = df.groupby("date").sum(min_count=1).reset_index()
    out = []
    for _, r in daily.iterrows():
        out.append({k: (r[k].date().isoformat() if k == "date" else (None if pd.isna(r[k]) else round(float(r[k]), 1)))
                    for k in daily.columns})
    return out


def train_canteen(
    tenant_id: uuid.UUID,
    canteen_id: uuid.UUID,
    *,
    as_of: date | None = None,
    trigger: str = "manual",
    progress: Progress | None = None,
) -> dict:
    t_start = time.perf_counter()
    budget = get_settings().training_time_budget_s

    def step(label: str, frac: float) -> None:
        if progress:
            progress(label, frac)

    with tenant_session(tenant_id) as db:
        tenant = db.get(Tenant, tenant_id)
        canteen = db.get(Canteen, canteen_id)
        if tenant is None or canteen is None:
            raise ValueError("canteen not found for tenant")
        settings = effective_settings(tenant.settings)
        as_of = as_of or local_today(tenant.timezone) + timedelta(days=1)
        costs = canteen_costs(settings, canteen)
        cr = critical_ratio(costs["shortage_to_waste_ratio"])
        step("Loading history", 0.05)

        hist = history_frame(db, canteen_id, before=as_of)
        days = int(hist["service_date"].nunique()) if len(hist) else 0
        tier = readiness(days, settings["tiers"]).tier
        version = registry.next_version(db, canteen_id)
        current = registry.champion(db, canteen_id)

        if days < 4 or len(hist) < 12:
            return {"stage": "unchanged", "tier": tier, "message": "Not enough history to train yet (needs at least 4 days of logs)."}

        step("Building features", 0.12)
        start = hist["service_date"].min().date()
        inputs = inputs_for(db, canteen, hist, start, as_of)
        spec = FeatureSpec(use_feedback=False)
        frame = build(inputs, spec)
        frame = frame[frame["demand"].notna()].reset_index(drop=True)
        has_footfall = bool(frame["footfall"].notna().mean() > 0.8)
        folds = make_folds(
            frame["service_date"],
            n_folds=4 if tier >= 2 else 2,
            horizon_days=14 if tier >= 2 else (7 if tier == 1 else 3),
            min_train_days=28 if tier >= 2 else (10 if tier == 1 else 4),
        )
        if not folds:
            return {"stage": "unchanged", "tier": tier, "message": "Not enough history to build walk-forward folds yet."}

        dishes = dishes_frame(db).set_index("dish_id")
        cost_per_unit = frame["dish_id"].map(dishes["cost_per_unit"]).fillna(30.0).to_numpy(dtype=float)
        dish_unit = frame["dish_id"].map(dishes["unit"]).fillna("plates")
        kg = np.where(dish_unit.isin(["kg", "litres"]), 1.0, frame["dish_id"].map(dishes["portion_kg"]).fillna(0.3)).astype(float)
        ratio = float(costs["shortage_to_waste_ratio"])

        names = zoo.candidates_for_tier(tier, has_footfall)
        step(f"Backtesting {len(names)} models", 0.2)
        results = run_candidates(frame, names, folds, spec, budget)

        step("Scoring and calibrating", 0.78)
        scored: dict[str, Scored] = {
            n: score(r, frame, folds, cr, cost_per_unit, ratio)
            for n, r in results.items()
            if r.error is None and not r.skipped and np.isfinite(r.oof).any()
        }
        if not scored:
            raise RuntimeError("No candidate model completed backtesting.")

        replacing_legacy = current is None or current.algorithm not in zoo.MODELS
        champ_scored = scored.get(current.algorithm) if (current and not replacing_legacy) else None

        gates: dict[str, list[dict]] = {}
        passing: list[str] = []
        for name, s in scored.items():
            gates[name] = check_gates(s, champ_scored, settings["models"], tier_allows=True)
            if all(g["passed"] for g in gates[name]):
                passing.append(name)
        def _rmse_key(n: str) -> float:
            v = scored[n].metrics.get("rmse")
            return float(v) if v is not None else float("inf")

        winner = min(passing, key=_rmse_key) if passing else None

        ablation = None
        if tier >= 3 and winner:
            step("Testing feedback features", 0.84)
            ablation, spec, frame, scored = _feedback_ablation(
                inputs, winner, results, scored, folds, cr, cost_per_unit, ratio, budget, spec, frame
            )

        best_model = min(scored, key=_rmse_key)
        chosen = winner or (best_model if replacing_legacy else None)
        record_name = chosen or best_model
        res = results[record_name]

        step("Fitting the final model", 0.9)
        model = _fit_final(record_name, frame, spec)
        feat_importance, feat_importance_method = model.feature_importance_report()
        artifact = registry.Artifact(record_name, model, spec, scored[record_name].calibrator)
        uri = registry.save_artifact(tenant_id, canteen_id, version, artifact)

        now = datetime.now(UTC)
        if chosen and replacing_legacy:
            if current is not None:
                current.stage = "retired"
                current.retired_at = now
            db.execute(
                update(ModelVersion)
                .where(ModelVersion.canteen_id == canteen_id, ModelVersion.stage == "challenger")
                .values(stage="retired", retired_at=now)
            )
            stage, promoted = "champion", now
        elif winner:
            db.execute(
                update(ModelVersion)
                .where(ModelVersion.canteen_id == canteen_id, ModelVersion.stage == "challenger")
                .values(stage="retired", retired_at=now)
            )
            stage, promoted = "challenger", None
        else:
            stage, promoted = "rejected", None

        leaderboard = []
        for name, r in results.items():
            s = scored.get(name)
            status = (
                "skipped" if r.skipped else "failed" if r.error else
                "selected" if name == record_name and stage != "rejected" else
                "passed" if name in passing else "failed_gates"
            )
            leaderboard.append({
                "algorithm": name,
                "label": zoo.LABELS.get(name, name),
                "family": zoo.FAMILIES.get(name, "other"),
                "status": status,
                "metrics": s.metrics if s else {},
                "fold_rmse": s.fold_rmse if s else [],
                "fit_seconds": r.fit_seconds,
                "gates": gates.get(name, []),
                "error": r.error,
                "members": None,
                "weights": None,
            })
        leaderboard.sort(
            key=lambda e: (e["metrics"].get("rmse") is None, e["metrics"].get("rmse") if e["metrics"].get("rmse") is not None else float("inf"))
        )

        sc = scored[record_name]
        mv = ModelVersion(
            tenant_id=tenant_id,
            canteen_id=canteen_id,
            version=version,
            algorithm=record_name,
            framing="direct",
            stage=stage,
            tier=tier,
            metrics={**sc.metrics, "fold_rmse": sc.fold_rmse, "critical_ratio": round(cr, 3),
                     "by_meal": _by_meal(frame, res.oof),
                     "tradeoff": _tradeoff(frame, sc.q),
                     "feature_importance": feat_importance,
                     "feature_importance_method": feat_importance_method},
            leaderboard=leaderboard,
            gates=gates.get(record_name, []),
            backtest={"series": _backtest_series(frame, res.oof, sc.q, cr, kg), "unit": "kg"},
            feature_list=spec.columns,
            feature_hash=spec.hash(),
            data_window={
                "from": frame["service_date"].min().date().isoformat(),
                "to": frame["service_date"].max().date().isoformat(),
                "rows": len(frame),
                "days": days,
                "as_of": as_of.isoformat(),
                "folds": [{"test_start": f.test_start.date().isoformat(),
                           "test_end": (f.test_end - pd.Timedelta(days=1)).date().isoformat()} for f in folds],
                "trigger": trigger,
            },
            library_versions=registry.library_versions(),
            feedback_ablation=ablation,
            seed=42,
            artifact_uri=uri,
            training_seconds=round(time.perf_counter() - t_start, 1),
            shadow={"started": as_of.isoformat(), "days": settings["models"]["shadow_days"]} if stage == "challenger" else None,
            promoted_at=promoted,
        )
        db.add(mv)
        db.commit()
        step("Done", 1.0)
        log.info("trained %s v%d for canteen %s: %s (R2=%s, RMSE=%s, MAE=%s, MSE=%s)", record_name, version,
                 canteen.name, stage, sc.metrics.get("r2"), sc.metrics.get("rmse"), sc.metrics.get("mae"),
                 sc.metrics.get("mse"))
        return {"model_version_id": str(mv.id), "version": version, "algorithm": record_name, "stage": stage,
                "r2": sc.metrics.get("r2"), "mse": sc.metrics.get("mse"), "mae": sc.metrics.get("mae"),
                "rmse": sc.metrics.get("rmse"), "tier": tier, "seconds": mv.training_seconds}


TRADEOFF_LEVELS = (0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95)


def _tradeoff(frame: pd.DataFrame, q: np.ndarray | None) -> list[dict]:
    """What each service level would have cost on this canteen's own backtest: waste versus
    how often, and by how much, the kitchen would have run short."""
    if q is None:
        return []
    ok = np.isfinite(q[:, 0]) & frame["demand"].notna().to_numpy() & ~frame["sold_out"].to_numpy(dtype=bool)
    if ok.sum() < 30:
        return []
    y = frame["demand"].to_numpy(dtype=float)[ok]
    prepared = frame["prepared"].to_numpy(dtype=float)[ok]
    out = [{"level": None, "label": "As logged", "waste_pct": round(float(np.maximum(prepared - y, 0).sum() / y.sum()), 4),
            "short_rows_pct": None, "short_units_pct": None}]
    for level in TRADEOFF_LEVELS:
        rec = np.ceil(recommended(q[ok], level) - 1e-9)
        out.append({
            "level": level,
            "label": f"P{round(level * 100)}",
            "waste_pct": round(float(np.maximum(rec - y, 0).sum() / y.sum()), 4),
            "short_rows_pct": round(float(np.mean(y > rec + 0.5)), 4),
            "short_units_pct": round(float(np.maximum(y - rec, 0).sum() / y.sum()), 4),
        })
    return out


def _by_meal(frame: pd.DataFrame, oof: np.ndarray) -> dict[str, dict[str, float | None]]:
    out: dict[str, dict[str, float | None]] = {}
    ok = np.isfinite(oof) & ~frame["sold_out"].to_numpy(dtype=bool)
    for meal in frame["meal"].unique():
        m = ok & (frame["meal"] == meal).to_numpy()
        y = frame["demand"].to_numpy(dtype=float)[m]
        p = oof[m]
        if len(y) > 0:
            r2_v, mse_v, mae_v, rmse_v = r2_score(y, p), mse(y, p), mae(y, p), rmse(y, p)
            out[str(meal)] = {
                "r2": round(r2_v, 4) if np.isfinite(r2_v) else None,
                "mse": round(mse_v, 2) if np.isfinite(mse_v) else None,
                "mae": round(mae_v, 2) if np.isfinite(mae_v) else None,
                "rmse": round(rmse_v, 2) if np.isfinite(rmse_v) else None,
            }
    return out


def _feedback_ablation(inputs, winner, results, scored, folds, cr, cost_per_unit, ratio, budget, spec, frame):
    """Earn-your-place rule: feedback features stay only if they measurably reduce error."""
    spec_fb = FeatureSpec(use_feedback=True)
    frame_fb = build(inputs, spec_fb)
    frame_fb = frame_fb[frame_fb["demand"].notna()].reset_index(drop=True)
    res_fb = run_candidates(frame_fb, [winner], folds, spec_fb, budget)
    cand = res_fb.get(winner)
    if cand is None or cand.error:
        return {"tested": False, "message": "Feedback features could not be tested this run."}, spec, frame, scored
    s_fb = score(cand, frame_fb, folds, cr, cost_per_unit, ratio)
    before, after = scored[winner].metrics.get("rmse"), s_fb.metrics.get("rmse")
    delta = (after / before - 1) if (before and after is not None) else 0.0
    kept = delta <= -0.005
    ablation = {
        "tested": True,
        "rmse_without": before,
        "rmse_with": after,
        "delta": round(delta, 4),
        "kept": kept,
        "message": (
            f"Feedback features kept: they cut RMSE by {abs(delta):.1%}."
            if kept else "No measurable impact yet, so feedback features are left out of this model."
        ),
    }
    if kept:
        results[winner] = cand
        scored = dict(scored)
        scored[winner] = s_fb
        return ablation, spec_fb, frame_fb, scored
    return ablation, spec, frame, scored


def promote(db: Session, mv: ModelVersion, reason: str) -> None:
    now = datetime.now(UTC)
    current = registry.champion(db, mv.canteen_id)
    if current is not None and current.id != mv.id:
        current.stage = "retired"
        current.retired_at = now
    mv.stage = "champion"
    mv.promoted_at = now
    mv.shadow = {**(mv.shadow or {}), "decision": reason, "decided_at": now.isoformat()}
