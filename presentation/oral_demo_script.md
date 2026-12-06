# FoodWise — Oral Demonstration & Walkthrough Guide (CCA Section 7)

This guide maps every bullet in **Section 7 (Oral Demonstration – What Each Team Should Show)** to an exact timed walkthrough and suggested speaker rotation so **every team member speaks clearly and answers questions confidently** (Rubric Criterion 6: 3/3 marks).

---

## Suggested Team Speaking Rotation (10–12 Minute Presentation + Live Demo)

| Segment | Duration | Suggested Speaker | Slides & Live Tool to Show |
|---|---|---|---|
| **1. Problem, Scope & Stakeholders** | 1.5 min | Hardik Gaonkar (BE/ML) | Slides 1–3; mention UN SDG 9 & SDG 12.3 |
| **2. Process Model & Iterative Evidence** | 1.5 min | Hardik Gaonkar (BE/ML) | Slides 4–5; show `git log` / README "Changes from original design" |
| **3. Project Plan, WBS & 9-Week Gantt** | 2.0 min | Prathweesh Dixit (Planning/Docs) | Slides 6–7; **Open GitHub Issues/Milestones** (`hrdk6/FoodWise_hrdk/issues`) & Kanban board |
| **4. DFD L0 -> L1 -> L2 & Data Dictionary** | 2.5 min | Deepak Kumar (Frontend/Design) | Slides 8–10; **Open `diagrams/*.drawio`** in diagrams.net to show level balancing |
| **5. Sequence Scenario & State Transitions** | 2.0 min | Aman K (Student Loop/QA) | Slides 11–12; walk through `detected -> open -> arranged -> closed` + `409 Conflict` & `people -> divert` |
| **6. Architecture, Deployment & Scalability** | 1.5 min | Hardik Gaonkar & Deepak Kumar | Slides 13–14; explain single-DB Postgres 17 RLS + Docker Compose + bottlenecks |
| **7. GitHub Repo, Commits & Ethics/QA** | 2.0 min | Aman K & Prathweesh Dixit | Slides 15–18; **Open GitHub Repo**, README, `/requirements /planning /diagrams /report /presentation`, PR `#1`, ethical mitigations |

*(If your team has 2 or 3 members, simply pair adjacent segments evenly so every student presents both a conceptual design section and a live tool walkthrough.)*

---

## Step-by-Step Live Browser Checklist (Before Your Turn)

Open these 4 browser tabs before walking up to present:
1. **GitHub Repository:** `https://github.com/hrdk6/FoodWise_hrdk` (show README with team roles, `/requirements /planning /diagrams /report /presentation`, commit history, PR `#1` & PR `#18`).
2. **Public GitHub Projects Kanban Board & Milestones:** `https://github.com/users/hrdk6/projects/1` (show **Kanban Board**, **WBS & Schedule Table**, and **Semester Roadmap** views) and `https://github.com/hrdk6/FoodWise_hrdk/milestones` (`M1`–`M5`).
3. **diagrams.net (draw.io):** Pre-load `diagrams/03_dfd_level1_system.drawio` and `diagrams/06_state_transition_rescue.drawio`.
4. **Optional Live App Demo (`http://localhost:5173`):** If running locally (`docker compose up -d db`, API, worker, Vite), sign in as `team@sahyadri.example` / `foodwise-demo` to show:
   - **Prep Plan** (11-quantile demand shape + newsvendor quantity + counterfactual reasons like *"Rain forecast −6%"*)
   - **Surplus Rescue** (food-safety countdown, nearby OpenStreetMap places, recording a donation, live SSE update)
   - **Admin Console** (`/admin/login`, `admin@foodwise.example`) showing aggregate model health with zero tenant PII.

---

## Top 12 Examiner / Viva Questions & Model Answers

1. **Why did you choose Agile/Scrum instead of Waterfall or Spiral?**
   > Requirements evolved directly from operational realities and ML experiments—for example, replacing a mandatory NGO registration portal with zero-onboarding OpenStreetMap nearby discovery, simplifying 6 staff roles to 1 shared canteen login plus a separate admin console, and trimming the ML model zoo after walk-forward latency budgets. Waterfall locks specifications upfront; Agile 2-week sprints let us validate every architectural change against our digital-twin simulation (`Sahyadri Institute of Technology`) and 129 automated tests.

2. **How did you ensure balancing across DFD Level 0, Level 1, and Level 2?**
   > Every external entity (`Mess Staff`, `Students`, `Platform Admin`, `OSM Overpass`, `Open-Meteo`, `Wikimedia`) and every boundary data flow in Level 0 appears identically across the decomposed Level 1 processes (`1.0`–`6.0`) with zero net-new or dropped external flows. Likewise, Level 2 Process `5.0` (`5.1`–`5.5`) preserves the exact external inputs/outputs of `5.0` (Staff surplus reports, donations, weighed handovers, OSM queries/places, and stores `D2`, `D5`, `D6`).

3. **Walk us through one critical state transition in your Sequence Diagram.**
   > In `domain/incident_state.py`, when a kitchen reports leftover food, `create_incident()` creates a `SurplusIncident` in `detected`. If it meets the large-surplus threshold (`>= 20 portions`, `>= 5 kg`, and `>= 90-day P95`), `safety.assess()` calculates `safe_until` and transitions it to `open` (`route="people"`). When a shelter agrees to take portions, `services/incidents.py:agree()` acquires a PostgreSQL `SELECT ... FOR UPDATE` row lock, verifies `portions <= remaining_portions`, inserts the `Donation`, and transitions `open -> arranged`. Two critical safeguards: (a) if two cooks claim portions concurrently, the second fails safely with HTTP `409 Conflict (over_allocated)`; (b) if `safe_until` expires while still `open`, a background worker runs `expire()` and flips `route: people -> divert` so unsafe food is routed only to animal shelters/gaushalas/compost.

4. **Why did you pick PostgreSQL 17 alone instead of MongoDB + Redis + BullMQ?**
   > Our domain data is strongly relational (tenants -> campuses -> canteens -> dishes -> logs -> donations), requires ACID row locks (`FOR UPDATE`) to prevent over-allocating rescued portions, and needs hard multi-tenant isolation via `FORCE ROW LEVEL SECURITY` across all 23 tenant tables. PostgreSQL also natively provides `earthdistance` GiST indexes, `FOR UPDATE SKIP LOCKED` for our durable job queue, and `LISTEN/NOTIFY` for SSE updates—eliminating two extra infrastructure services.

5. **Why merge Node API + Python ML into a single Python FastAPI backend?**
   > Sharing one `ml/features.py` feature builder in-process between offline worker training and online API serving eliminates train/serve skew and removes an extra internal network serialization contract.

6. **What are your main scalability bottlenecks?**
   > Five concrete bottlenecks: (1) single PostgreSQL primary handling OLTP + job queue polling + `LISTEN/NOTIFY` (remedy: PgBouncer + read replicas); (2) CPU spikes during weekly multi-canteen ML retraining on the worker container (remedy: dedicated horizontal worker pool via `SKIP LOCKED`); (3) local Docker volume `/data/storage` blocks multi-node API replicas (remedy: swap to S3/GCS storage adapter); (4) synchronous Overpass API rate limits (mitigated by 3-day `place_cache` & daily warming); (5) long-lived SSE connections on a single Uvicorn worker (remedy: multi-worker + Redis pub/sub fan-out at high concurrency).

7. **How do you prevent ML data leakage and handle sold-out meals?**
   > `ml/selection.py:assert_time_ordered()` enforces strictly expanding-window temporal folds (`train.max() < test.min()`), verified by an automated pytest leakage test that perturbs future rows. Sold-out servings are right-censored (served < true demand), so they are imputed before training, weighted at `0.5x`, and excluded from WAPE evaluation so running out never teaches the model to cook less.

8. **How does FoodWise decide *how much* to cook, not just predict average demand?**
   > Running out hurts students much more than wasting a few plates ($C_u \gg C_o$, default ratio $5:1$). We calibrate an 11-quantile conformal distribution and apply the newsvendor critical ratio $q^* = F^{-1}(C_u / (C_u + C_o)) = F^{-1}(5/6) \approx P83.3$.

9. **How do you protect student privacy on the public QR page?**
   > Students never sign in; device IDs are hashed with a per-tenant HMAC salt (`hash_device()`), preventing cross-college correlation. Free-text comments pass through regex PII scrubbing (`textanalysis.py` strips phone numbers and emails) and expire after 90 days. Aggregate dish scores are hidden unless at least $k = 5$ responses exist (`k_anonymity`).

10. **How do you ensure food safety and legal accountability during surplus rescue?**
    > Every item is checked against category- and storage-specific holding windows (`safety.py`), requires at least 45 minutes remaining (`min_useful_window_min`), and auto-diverts to animal feed/compost on expiry. Crucially, FoodWise does *not* legally certify safety: windows are flagged `reviewed = false` until reviewed by the college's food-safety officer against FSSAI surplus food regulations.

11. **How are OpenStreetMap and Wikimedia Commons licensing & privacy respected?**
    > Before querying Overpass, coordinates are rounded to ~1 km (`round(lat, 2)` in `services/places.py`) and never tied to an individual user; OSM ODbL attribution is rendered on Leaflet maps. Wikimedia dish images store photographer credit, licence string (CC-BY / CC-BY-SA), and source URL directly on the `dishes` table; kitchen uploads strip all EXIF/GPS camera metadata via Pillow.

12. **How did you verify security and multi-tenant isolation?**
    > Our 129-test `pytest` suite includes database-backed integration tests verifying cross-tenant `404` isolation on every endpoint and directly at the PostgreSQL `FORCE RLS` policy layer, Argon2id password hashing, refresh-token reuse revocation, brute-force account lockout, separate organisation vs. admin logins, and the PostgreSQL trigger preventing `UPDATE`/`DELETE` on `audit_logs`.
