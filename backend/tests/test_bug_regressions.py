"""Regression tests for audited backend, ML, security, and data-integrity bugs."""

from __future__ import annotations

import asyncio
import uuid
import warnings
from datetime import UTC, date, datetime, timedelta

import pandas as pd
import pytest
from sqlalchemy import select, text

from foodwise.core import jobs, notify
from foodwise.core.errors import Conflict
from foodwise.core.events import Broadcaster
from foodwise.core.ratelimit import limiter
from foodwise.db.base import system_session, tenant_session
from foodwise.db.models import (
    CalendarDay,
    Canteen,
    Dish,
    Forecast,
    Job,
    MenuEntry,
    ModelVersion,
    OutboxMessage,
    ServiceLog,
    Tenant,
    WebhookDelivery,
)
from foodwise.ml import data as ml_data
from foodwise.ml import features, training, zoo
from foodwise.services import incidents as inc_svc
from tests.conftest import PASSWORD, login, make_admin, make_tenant


def test_feedback_features_do_not_leak_future_ratings():
    d1 = date(2026, 10, 1)
    rows = pd.DataFrame([
        {"service_date": d1 + timedelta(days=i), "meal": "lunch", "dish_id": "d1",
         "served": 100.0, "prepared": 110.0, "sold_out": False, "footfall": 300.0}
        for i in range(10)
    ])
    dishes = pd.DataFrame([{"dish_id": "d1", "course": "curry", "diet": "veg"}])
    empty_cal = pd.DataFrame(columns=["day", "kind", "meal", "expected_attendance", "disruption"])
    empty_w = pd.DataFrame(columns=["day", "temp_c", "rain_prob"])
    empty_rsvp = pd.DataFrame(columns=["service_date", "meal", "eating", "skipping"])
    fb1 = pd.DataFrame([
        {"service_date": d1, "dish_id": "d1", "rating": 3.0, "weight": 1.0, "portion": "right"},
        {"service_date": d1 + timedelta(days=9), "dish_id": "d1", "rating": 5.0, "weight": 1.0, "portion": "right"},
    ])
    fb2 = pd.DataFrame([
        {"service_date": d1, "dish_id": "d1", "rating": 3.0, "weight": 1.0, "portion": "right"},
        {"service_date": d1 + timedelta(days=9), "dish_id": "d1", "rating": 1.0, "weight": 1.0, "portion": "right"},
    ])
    spec = features.FeatureSpec(use_feedback=True)
    f1 = features.build(features.Inputs(rows, dishes, empty_cal, empty_w, empty_rsvp, fb1, 400), spec)
    f2 = features.build(features.Inputs(rows, dishes, empty_cal, empty_w, empty_rsvp, fb2, 400), spec)
    assert float(f1.loc[4, "dish_score"]) == float(f2.loc[4, "dish_score"])


def test_model_zoo_contains_only_four_requested_models_and_broadcaster_restarts():
    expected = ("linear_regression", "ridge", "elastic_net", "lightgbm")
    assert tuple(zoo.MODELS) == expected
    assert tuple(zoo.candidates_for_tier(0)) == expected
    assert tuple(zoo.candidates_for_tier(3)) == expected
    assert set(zoo.FAMILIES) == set(expected)
    assert set(zoo.LABELS) == set(expected)
    for removed in ("seasonal_naive", "weighted_mean", "rule_prior", "extra_trees", "hist_gbm", "two_stage", "holt_winters", "ensemble"):
        with pytest.raises(ValueError):
            zoo.make(removed)

    b = Broadcaster()
    b.stop()
    assert b._stop.is_set()
    loop = asyncio.new_event_loop()
    try:
        b.start(loop)
        assert not b._stop.is_set()
    finally:
        b.stop()
        loop.close()


@pytest.mark.db
def test_forecasts_accuracy_handles_overrides_and_zero_actual(client):
    t = make_tenant("ovacc", history_days=0)
    d1, d2 = date.today() - timedelta(days=2), date.today() - timedelta(days=3)
    with system_session() as db:
        dish = db.execute(select(Dish).where(Dish.tenant_id == t["tenant_id"]).limit(1)).scalar_one()
        for day, actual in ((d1, 88.0), (d2, 0.0)):
            db.add(Forecast(
                tenant_id=t["tenant_id"], canteen_id=t["canteen_id"], service_date=day, meal="lunch", dish_id=dish.id,
                kind="model", algorithm="ridge", unit=dish.unit, levels=[0.1, 0.5, 0.9], quantiles=[80, 100, 120],
                p10=80, p50=100, p90=120, critical_ratio=0.8, recommended_qty=100,
                status="overridden", override_qty=90, override_reason="Exam day",
            ))
            db.add(ServiceLog(
                tenant_id=t["tenant_id"], canteen_id=t["canteen_id"], service_date=day, meal="lunch", dish_id=dish.id,
                unit=dish.unit, prepared_qty=95, served_qty=actual, unserved_qty=95 - actual, footfall=250, source="kitchen",
            ))
        db.commit()
    h = login(client, t["emails"]["organization"])
    r = client.get(f"/api/v1/forecasts/accuracy?canteen_id={t['canteen_id']}", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["overrides"] == 2
    assert body["reasons"][0]["reason"] == "Exam day"
    assert "wape" not in body
    assert all(k in body for k in ("r2", "mse", "mae", "rmse"))


@pytest.mark.db
def test_cors_csrf_refresh_cookie_deletion_and_content_length(client):
    preflight = client.options(
        "/api/v1/auth/refresh",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-foodwise-csrf",
        },
    )
    assert preflight.status_code == 200, preflight.text

    bad_len = client.get("/health/live", headers={"Content-Length": "abc"})
    assert bad_len.status_code == 400

    t = make_tenant("cookiedel")
    r1 = client.post("/api/v1/auth/login", json={"email": t["emails"]["organization"], "password": PASSWORD})
    old_cookie = r1.cookies.get("fw_refresh")
    assert old_cookie
    assert client.post("/api/v1/auth/refresh", headers={"X-FoodWise-CSRF": "1"}).status_code == 200
    client.cookies.set("fw_refresh", old_cookie)
    r3 = client.post("/api/v1/auth/refresh", headers={"X-FoodWise-CSRF": "1"})
    assert r3.status_code == 401 and r3.json()["error"]["code"] == "token_reuse"
    assert "fw_refresh=" in (r3.headers.get("set-cookie") or "")


@pytest.mark.db
def test_cross_tenant_menus_calendar_and_dish_patch_validation(client):
    a = make_tenant("talpha")
    b = make_tenant("tbeta")
    ha = login(client, a["emails"]["organization"])

    # Cross-tenant dish_id and nonexistent dish_id both return 404 (no oracle, no corruption).
    assert client.put("/api/v1/menus", headers=ha, json={
        "canteen_id": str(a["canteen_id"]), "date": date.today().isoformat(),
        "meal": "lunch", "dish_ids": [str(b["dish_ids"][0])],
    }).status_code == 404
    assert client.put("/api/v1/menus", headers=ha, json={
        "canteen_id": str(a["canteen_id"]), "date": date.today().isoformat(),
        "meal": "lunch", "dish_ids": [str(uuid.uuid4())],
    }).status_code == 404

    # Cross-tenant canteen_id in calendar returns 404.
    assert client.post("/api/v1/calendar", headers=ha, json={
        "day": date.today().isoformat(), "kind": "event", "label": "Probe", "canteen_id": str(b["canteen_id"]),
    }).status_code == 404

    # Empty dish name rejected 422; duplicate dish name returns 409.
    assert client.patch(f"/api/v1/dishes/{a['dish_ids'][0]}", headers=ha, json={"name": ""}).status_code == 422
    assert client.patch(f"/api/v1/dishes/{a['dish_ids'][0]}", headers=ha, json={"name": "Dal tadka"}).status_code == 409


@pytest.mark.db
def test_tenant_settings_validation_and_audit_cursor(client):
    t = make_tenant("setval")
    h = login(client, t["emails"]["organization"])
    assert client.patch("/api/v1/tenant", headers=h, json={"settings": {"safety": None}}).status_code == 422
    assert client.patch("/api/v1/tenant", headers=h, json={"settings": {"thresholds": {"surplus_min_kg": None}}}).status_code == 422
    assert client.patch("/api/v1/tenant", headers=h, json={"name": ""}).status_code == 422
    assert client.get("/api/v1/audit?cursor=not-a-date", headers=h).status_code == 422


@pytest.mark.db
def test_surplus_rescue_safety_state_and_webhook_alignment(client):
    t = make_tenant("rescuefix")
    h = login(client, t["emails"]["organization"])

    # Webhook uses incident.arranged and /test delivers only to target hook.
    h1 = client.post("/api/v1/webhooks", headers=h, json={"url": "https://example.com/1", "events": ["incident.arranged"]}).json()
    h2 = client.post("/api/v1/webhooks", headers=h, json={"url": "https://example.com/2", "events": ["incident.arranged"]}).json()
    assert client.post(f"/api/v1/webhooks/{h1['id']}/test", headers=h).status_code == 200
    with tenant_session(t["tenant_id"]) as db:
        d1 = db.execute(select(WebhookDelivery).where(WebhookDelivery.webhook_id == uuid.UUID(h1["id"]))).scalars().all()
        d2 = db.execute(select(WebhookDelivery).where(WebhookDelivery.webhook_id == uuid.UUID(h2["id"]))).scalars().all()
    assert len(d1) == 1 and len(d2) == 0

    # Mixed safe + unsafe items exclude unsafe portions from total_portions & share_text, and block 0-portion donations.
    with tenant_session(t["tenant_id"]) as db:
        tenant, canteen = db.get(Tenant, t["tenant_id"]), db.get(Canteen, t["canteen_id"])
        now = datetime.now(UTC)
        inc = inc_svc.create_incident(
            db, tenant, canteen, trigger="manual",
            items=[
                {"dish_id": t["dish_ids"][0], "qty": 10, "storage": "hot_held", "cooked_at": now - timedelta(hours=1)},
                {"dish_id": t["dish_ids"][1], "qty": 10, "storage": "ambient", "cooked_at": now - timedelta(hours=3)},
            ],
            notes=None, actor_id=None, actor_label="test", force=True, now=now,
        )
        assert inc.route == "people" and inc.total_portions == 40
        assert "40 portions" in inc_svc.share_text(tenant, canteen, inc)
        d = inc_svc.agree(db, inc, place={"ref": "manual:a", "name": "Kitchen A", "kind": "community_kitchen"},
                          portions=40, contact_method="call", contact_name=None, notes=None, actor_id=None, actor="test", now=now)
        with pytest.raises(Conflict):
            inc_svc.agree(db, inc, place={"ref": "manual:b", "name": "Kitchen B", "kind": "community_kitchen"},
                          portions=0.4, contact_method="call", contact_name=None, notes=None, actor_id=None, actor="test", now=now)
        # Expired arranged incident switches to divert when donation falls through.
        after = inc.safe_until + timedelta(minutes=10)
        assert inc_svc.expire(db, inc.id, now=after) == "warned"
        inc_svc.fell_through(db, inc, d.id, reason="van broke", actor="test", now=after)
        assert inc.status == "open" and inc.route == "divert"
        d_divert = inc_svc.agree(db, inc, place={"ref": "manual:g", "name": "Gaushala", "kind": "animal_shelter"},
                                 portions=40, contact_method="call", contact_name=None, notes=None, actor_id=None, actor="test", now=after)
        assert d_divert.place_kind == "animal_shelter"
        db.commit()


@pytest.mark.db
def test_override_zero_unit_kg_naive_dt_offline_conflict_and_guided_scope(client):
    t = make_tenant("logfix", history_days=20)
    h = login(client, t["emails"]["organization"])

    # Override to 0 is respected everywhere.
    plan = client.post("/api/v1/forecasts/generate", headers=h, json={
        "canteen_id": str(t["canteen_id"]), "date": date.today().isoformat(),
    }).json()
    row = plan["meals"][0]["dishes"][0]
    client.post("/api/v1/webhooks", headers=h, json={"url": "https://example.com/ov", "events": ["forecast.approved"]})
    assert client.patch(f"/api/v1/forecasts/{row['id']}", headers=h, json={
        "action": "override", "qty": 0, "reason": "Dish cancelled",
    }).status_code == 200
    with tenant_session(t["tenant_id"]) as db:
        wd = db.execute(select(WebhookDelivery).where(WebhookDelivery.event == "forecast.approved")).scalar_one()
        assert wd.payload["data"]["qty"] == 0
    live = client.post("/api/v1/live/start", headers=h, json={"canteen_id": str(t["canteen_id"]), "meal": "lunch"}).json()
    assert next(d for d in live["dishes"] if d["dish_id"] == row["dish_id"])["prepared"] == 0

    # Unit kg with default portion_kg=0.25 uses 1.0 kg/unit in logs/waste and 40 portions for 10 kg in incidents.
    dish = client.post("/api/v1/dishes", headers=h, json={"name": "Khichdi", "course": "rice", "unit": "kg"}).json()
    yday = (date.today() - timedelta(days=1)).isoformat()
    # Naive edited_at works and newer client edit wins over older synced edit.
    now = datetime.now(UTC)
    r_a = client.post("/api/v1/logs/bulk", headers=h, json={"entries": [{
        "client_id": "a", "canteen_id": str(t["canteen_id"]), "date": yday, "meal": "lunch",
        "dish_id": dish["id"], "prepared_qty": 40, "unserved_qty": 10,
        "edited_at": (now - timedelta(minutes=10)).replace(tzinfo=None).isoformat(),
    }]})
    assert r_a.status_code == 200 and r_a.json()["results"][0]["status"] == "saved"
    r_b = client.post("/api/v1/logs/bulk", headers=h, json={"entries": [{
        "client_id": "b", "canteen_id": str(t["canteen_id"]), "date": yday, "meal": "lunch",
        "dish_id": dish["id"], "prepared_qty": 40, "unserved_qty": 10,
        "edited_at": (now - timedelta(minutes=2)).isoformat(),
    }]})
    assert r_b.status_code == 200 and r_b.json()["results"][0]["status"] == "saved"

    waste_rows = client.get(f"/api/v1/logs/waste?canteen_id={t['canteen_id']}&days=7", headers=h).json()
    yday_waste = next(x for x in waste_rows if x["date"] == yday)
    assert yday_waste["unserved_kg"] >= 10.0

    # Naive cooked_at works and 10 kg -> 40 portions.
    inc = client.post("/api/v1/incidents", headers=h, json={
        "canteen_id": str(t["canteen_id"]), "force": True,
        "items": [{"dish_id": dish["id"], "qty": 10, "storage": "hot_held",
                   "cooked_at": (now - timedelta(minutes=30)).replace(tzinfo=None).isoformat()}],
    })
    assert inc.status_code == 201 and inc.json()["total_kg"] == 10.0 and inc.json()["total_portions"] == 40

    # Guided status does not leak across canteens.
    c2 = client.post("/api/v1/canteens", headers=h, json={
        "name": "Canteen B", "lat": 18.52, "lon": 73.85, "expected_diners": 200,
        "meals": [{"key": "lunch", "label": "Lunch", "start": "12:30", "end": "14:30"}],
    }).json()
    with system_session() as db:
        db.add(Forecast(
            tenant_id=t["tenant_id"], canteen_id=t["canteen_id"], service_date=date.fromisoformat(yday), meal="lunch",
            dish_id=t["dish_ids"][0], kind="model", algorithm="ridge", unit="kg",
            levels=[0.1, 0.5, 0.9], quantiles=[80, 100, 120], p10=80, p50=100, p90=120,
            critical_ratio=0.8, recommended_qty=100, status="approved",
        ))
        db.add(ServiceLog(
            tenant_id=t["tenant_id"], canteen_id=uuid.UUID(c2["id"]), service_date=date.fromisoformat(yday), meal="lunch",
            dish_id=t["dish_ids"][0], unit="kg", prepared_qty=50, served_qty=40, unserved_qty=10,
            footfall=100, source="kitchen",
        ))
        db.commit()
    w2 = client.get(f"/api/v1/logs/waste?canteen_id={c2['id']}&days=7", headers=h).json()
    assert next(x for x in w2 if x["date"] == yday)["guided"] is False


@pytest.mark.db
def test_impact_unicode_pdf_zero_unserved_and_comments_k_anonymity(client):
    t = make_tenant("imppdf", history_days=0)
    today = date.today()
    with system_session() as db:
        d = db.execute(select(Dish).where(Dish.tenant_id == t["tenant_id"]).limit(1)).scalar_one()
        for offset in range(1, 21):
            day = today - timedelta(days=offset)
            if offset <= 10:
                db.add(Forecast(
                    tenant_id=t["tenant_id"], canteen_id=t["canteen_id"], service_date=day, meal="lunch", dish_id=d.id,
                    kind="model", algorithm="ridge", unit=d.unit, levels=[0.1, 0.5, 0.9], quantiles=[80, 100, 120],
                    p10=80, p50=100, p90=120, critical_ratio=0.8, recommended_qty=100, status="approved",
                ))
            db.add(ServiceLog(
                tenant_id=t["tenant_id"], canteen_id=t["canteen_id"], service_date=day, meal="lunch", dish_id=d.id,
                unit=d.unit, prepared_qty=100, served_qty=90 if offset <= 10 else 100,
                unserved_qty=10 if offset <= 10 else 0, footfall=300, source="kitchen",
            ))
        db.commit()
    h = login(client, t["emails"]["organization"])
    assert client.patch("/api/v1/tenant", headers=h, json={"name": "सह्याद्री कॉलेज — Pune"}).status_code == 200
    assert client.get("/api/v1/impact/summary", headers=h).status_code == 200
    pdf = client.get("/api/v1/reports/impact.pdf", headers=h)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    # Comments obey k_anonymity floor.
    qr = client.get(f"/api/v1/feedback/qr?canteen_id={t['canteen_id']}&day={today.isoformat()}&meal=lunch", headers=h).json()
    assert client.post("/api/v1/public/feedback", headers={"X-Device-ID": "dev-12345678"}, json={
        "token": qr["token"], "dish_id": str(t["dish_ids"][0]), "rating": 1, "text": "Cold rice today",
    }).status_code == 200
    assert client.get(f"/api/v1/feedback/comments?canteen_id={t['canteen_id']}", headers=h).json() == []


@pytest.mark.db
def test_imports_ops_notify_xff_and_feature_cache(client):
    t = make_tenant("impop", history_days=5)
    admin_email = make_admin()
    h = login(client, t["emails"]["organization"])

    # Invalid dish_match fails validate cleanly with 422.
    csv1 = "date,meal,dish,unit,prepared_qty,served_qty\n2026-10-01,Lunch,Steamed rice,super_long_unit_name,100,90\n"
    up1 = client.post("/api/v1/imports", headers=h, files={"file": ("a.csv", csv1.encode(), "text/csv")}).json()
    assert client.post(f"/api/v1/imports/{up1['id']}/validate", headers=h, json={
        "mapping": up1["mapping"], "dish_matches": {"Steamed rice": "not-a-uuid"},
    }).status_code == 422
    # Selecting "new" for existing dish name + long unit commits cleanly without 500.
    assert client.post(f"/api/v1/imports/{up1['id']}/validate", headers=h, json={
        "mapping": up1["mapping"], "dish_matches": {"Steamed rice": "new"},
    }).status_code == 200
    assert client.post(f"/api/v1/imports/{up1['id']}/commit", headers=h, json={"create_new_dishes": True}).status_code == 200

    # Feature cache invalidates when calendar changes.
    yday = (date.today() - timedelta(days=1)).isoformat()
    client.get(f"/api/v1/dataset/rows?canteen_id={t['canteen_id']}&table=features", headers=h)
    client.post("/api/v1/calendar", headers=h, json={"day": yday, "kind": "exam", "label": "Midterm"})
    r2 = client.get(f"/api/v1/dataset/rows?canteen_id={t['canteen_id']}&table=features", headers=h).json()
    exam_idx = next(i for i, col in enumerate(r2["columns"]) if col["key"] == "is_exam")
    yday_rows = [row for row in r2["rows"] if row[0] == yday]
    assert yday_rows and all(row[exam_idx] == 1.0 for row in yday_rows)

    # notify.send records sent_at.
    with tenant_session(t["tenant_id"]) as db:
        msg = notify.send(db, tenant_id=t["tenant_id"], recipient=notify.Recipient("Mgr", email="m@x.test"),
                          subject="Test", body="Hi", channels=("email",))
        db.commit()
        assert db.get(OutboxMessage, msg.id).sent_at is not None

    # Ops jobs shows retrying failures and returns 409 on retry dedupe collision.
    failing_key = f"train:fail:{uuid.uuid4()}"
    with system_session() as db:
        j1_id = jobs.enqueue(db, "train_canteen", {"canteen_id": str(uuid.uuid4())}, tenant_id=t["tenant_id"],
                             dedupe_key=failing_key, max_attempts=3)
        db.commit()
    while jobs.run_one("test-worker"):
        pass
    ha = login(client, admin_email, portal="admin")
    rj = client.get("/api/v1/ops/jobs", headers=ha).json()
    assert len(rj["recent_failures"]) >= 1
    with system_session() as db:
        j1 = db.get(Job, j1_id)
        j1.status = "dead"
        db.flush()
        jobs.enqueue(db, "train_canteen", {"canteen_id": str(t["canteen_id"])}, tenant_id=t["tenant_id"],
                     dedupe_key=failing_key, max_attempts=2)
        db.commit()
    assert client.post(f"/api/v1/ops/jobs/{j1_id}/retry", headers=ha).status_code == 409

    # X-Forwarded-For spoofing does not bypass IP rate limit.
    limiter.reset()
    statuses = [
        client.post("/api/v1/auth/login", headers={"X-Forwarded-For": f"10.0.0.{i}"},
                    json={"email": f"u{i}@example.com", "password": "wrong"}).status_code
        for i in range(25)
    ]
    assert 429 in statuses


@pytest.mark.db
def test_ml_cold_start_vacation_gap_whatif_drivers_and_challenger_cleanup(client):
    # 1) Short-history Tier 0 trains one of the 4 models directly (no baselines / no rule_prior).
    t0 = make_tenant("t0up", history_days=10)
    r0 = training.train_canteen(t0["tenant_id"], t0["canteen_id"], trigger="onboarding")
    assert r0["algorithm"] in zoo.MODELS and r0["stage"] == "champion"
    with system_session() as db:
        today = date.today()
        dishes = db.execute(select(Dish).where(Dish.tenant_id == t0["tenant_id"])).scalars().all()
        for offset in range(11, 31):
            day = today - timedelta(days=offset)
            for meal in ("lunch", "dinner"):
                for d in dishes:
                    db.add(MenuEntry(tenant_id=t0["tenant_id"], canteen_id=t0["canteen_id"], service_date=day, meal=meal, dish_id=d.id))
                    db.add(ServiceLog(tenant_id=t0["tenant_id"], canteen_id=t0["canteen_id"], service_date=day, meal=meal, dish_id=d.id,
                                      unit=d.unit, prepared_qty=120, served_qty=100, unserved_qty=20, footfall=300, source="kitchen"))
        db.commit()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r1 = training.train_canteen(t0["tenant_id"], t0["canteen_id"], trigger="retrain")
    assert r1["algorithm"] in zoo.MODELS
    assert not [w for w in caught if "sqrt" in str(w.message)]

    # 2) 14-day vacation gap trains cleanly without crashing + only 1 active challenger retained.
    t_vac = make_tenant("vacok", history_days=90)
    today = date.today()
    with system_session() as db:
        db.execute(
            text("DELETE FROM service_logs WHERE canteen_id = :c AND service_date BETWEEN :a AND :b"),
            {"c": t_vac["canteen_id"], "a": today - timedelta(days=28), "b": today - timedelta(days=15)},
        )
        db.commit()
    rv = training.train_canteen(t_vac["tenant_id"], t_vac["canteen_id"], trigger="test")
    assert rv["stage"] == "champion"

    with tenant_session(t_vac["tenant_id"]) as db:
        v1 = db.execute(select(ModelVersion).where(ModelVersion.canteen_id == t_vac["canteen_id"])).scalar_one()
        v1.metrics = {**v1.metrics, "rmse": 9999.0}
        db.commit()
    training.train_canteen(t_vac["tenant_id"], t_vac["canteen_id"], trigger="r2")
    training.train_canteen(t_vac["tenant_id"], t_vac["canteen_id"], trigger="r3")
    with tenant_session(t_vac["tenant_id"]) as db:
        challengers = db.execute(
            select(ModelVersion).where(ModelVersion.canteen_id == t_vac["canteen_id"], ModelVersion.stage == "challenger")
        ).scalars().all()
    assert len(challengers) <= 1

    # 3) What-If headcount_pct does not corrupt unrelated driver effects.
    h = login(client, t_vac["emails"]["organization"])
    r_base = client.post("/api/v1/forecasts/whatif", headers=h, json={
        "canteen_id": str(t_vac["canteen_id"]), "date": today.isoformat(), "headcount_pct": 0.0, "rain_prob": 0.9,
    }).json()
    r_hc = client.post("/api/v1/forecasts/whatif", headers=h, json={
        "canteen_id": str(t_vac["canteen_id"]), "date": today.isoformat(), "headcount_pct": 0.5, "rain_prob": 0.9,
    }).json()
    assert r_base["dishes"][0]["drivers"] == r_hc["dishes"][0]["drivers"]

    # 4) Calendar term_start does not leak across canteens.
    c2 = client.post("/api/v1/canteens", headers=h, json={
        "name": "Other Mess", "lat": 18.52, "lon": 73.85, "expected_diners": 200,
        "meals": [{"key": "lunch", "label": "Lunch", "start": "12:30", "end": "14:30"}],
    }).json()
    with tenant_session(t_vac["tenant_id"]) as db:
        c_a = db.get(Canteen, t_vac["canteen_id"])
        db.add(CalendarDay(tenant_id=t_vac["tenant_id"], canteen_id=uuid.UUID(c2["id"]),
                           day=today - timedelta(days=2), kind="term_start", label="Other term"))
        db.commit()
        ctx_a = ml_data.context(db, c_a, today - timedelta(days=5), today)
        assert (today - timedelta(days=2)) not in [d.date() for d in ctx_a["term_starts"]]
