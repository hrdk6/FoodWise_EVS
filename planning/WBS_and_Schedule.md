# FoodWise — Project Plan, WBS, Schedule & Risk Register

**Project Timeline:** 9 Weeks (October 5, 2026 – December 6, 2026)  
**Methodology:** Agile / Scrum (Sprint 0 + 4 Two-Week/Delivery Sprints)  
**Total Planned Effort:** 198 Person-Hours

---

## 1. Work Breakdown Structure (WBS)

- **1.0 Initiation, Scope & Process Model (24 hrs)**
  - 1.1 Problem identification, domain research & stakeholder analysis (8 hrs)
  - 1.2 Software Requirements Specification (FR/NFR, assumptions, non-goals) (10 hrs)
  - 1.3 Process model comparative evaluation & Agile/Scrum Sprint Charter (6 hrs)
- **2.0 Core Platform, Multi-Tenancy & Web Shell (40 hrs)**
  - 2.1 PostgreSQL 17 relational schema, Alembic migrations & `FORCE ROW LEVEL SECURITY` (14 hrs)
  - 2.2 Authentication & security (Argon2id, HS256 JWT, refresh rotation, append-only audit trigger) (12 hrs)
  - 2.3 React 19 + Vite 7 + TypeScript shell, OpenAPI client generation, Tailwind PostCSS fix (PR #1) (14 hrs)
- **3.0 Demand Forecasting & ML Engine (42 hrs)**
  - 3.1 Historical CSV/Excel importer, fuzzy matching, data-quality checks & impact PDF/CSV exports (10 hrs)
  - 3.2 Leak-free feature builder, right-censored demand imputation & model zoo tuning (18 hrs)
  - 3.3 Grouped conformal calibration (11 quantiles), newsvendor optimizer & counterfactual drivers (14 hrs)
- **4.0 Operations, Student Loop & Surplus Rescue (44 hrs)**
  - 4.1 Mobile-first bilingual (EN/HI) offline Kitchen PWA (IndexedDB) & live intraday tracker (14 hrs)
  - 4.2 Public Student QR sessions, Hinglish NLP, PII scrubbing, spam weighting & $k$-anonymity (12 hrs)
  - 4.3 Surplus incident state machine, food-safety gate, OSM Overpass discovery, atomic `FOR UPDATE` allocation & SSE stream (18 hrs)
- **5.0 Verification, Containerization & Software Design Models (28 hrs)**
  - 5.1 Automated unit, ML-leakage & PostgreSQL RLS test suite (129 tests), TypeScript check & Docker Compose (14 hrs)
  - 5.2 Formal SE design models: DFD Level 0/1/2, Data Dictionary, UML Sequence + Statechart, System Architecture (14 hrs)
- **6.0 Ethics, Documentation & Oral Demonstration (20 hrs)**
  - 6.1 Ethical risk register, OWASP security review, licensing attribution & LaTeX CCA report (12 hrs)
  - 6.2 Beamer presentation slides, live demo rehearsal & contribution audit (8 hrs)

---

## 2. Milestones & Deliverables

| Milestone | Target Date | Sprint | Key Exit Criteria / Deliverable |
|---|---|---|---|
| **M1: Scope & Architecture Freeze** | Oct 12, 2026 | Sprint 0 | Initial design doc & SRS committed (`a102890`), stakeholder list & Agile charter |
| **M2: Multi-Tenant Core & Prototype** | Oct 25, 2026 | Sprint 1 | Working prototype (`ae095b7`), PostgreSQL RLS migrations, React build & PR #1 merged (`685cf54`) |
| **M3: Validated ML Forecast Pipeline** | Nov 08, 2026 | Sprint 2 | Trimmed model zoo (`f64ef28`, `d1491f7`), walk-forward backtest, conformal intervals, newsvendor plan |
| **M4: End-to-End Rescue & PWA** | Nov 22, 2026 | Sprint 3 | Safety-gated surplus rescue, atomic claims, SSE stream, offline kitchen PWA & student QR |
| **M5: QA Sign-Off & CCA Submission** | Dec 06, 2026 | Sprint 4 | 129 passing tests, `.drawio` diagrams, LaTeX PDF report, Beamer slides & oral demonstration |

---

## 3. Project Risk Register

| Risk ID | Risk Description | Category | Prob. | Impact | Severity | Mitigation Strategy | Contingency Plan |
|---|---|---|---|---|---|---|---|
| **R-01** | **Train/Serve Feature Skew** between training scripts and online inference | Technical / ML | Medium | High | High | Consolidated into single Python backend sharing one `ml/features.py` builder; automated leakage tests | Pin `feature_hash` in `model_versions`; reject serving on hash mismatch |
| **R-02** | **Cold-Start Data Sparsity** for newly onboarded colleges | Domain / ML | High | Medium | High | Implement 4 readiness tiers (Tier 0–3); serve labelled rule-based prior from day one | Allow CSV/Excel historical log import with dry-run validation |
| **R-03** | **Censored Demand Bias** (sold-out meals teach model to under-cook) | ML Quality | Medium | High | High | Track `sold_out` flag, impute censored demand, exclude censored rows from WAPE, weight at $0.5\times$ | Fallback to high-quantile safety buffer (`CR >= 0.83`) until imputed history stabilizes |
| **R-04** | **OpenStreetMap Overpass Downtime / Rate Limit** during active rescue | External API | High | Medium | High | Daily background cache warming (`place_cache`, 3-day TTL), multi-mirror failover, serve stale results | Allow staff to manually enter/call known local shelters; remembered in donation history |
| **R-05** | **Concurrent Donation Over-Allocation** when two staff log pickups simultaneously | Concurrency | Medium | High | High | Acquire PostgreSQL `SELECT ... FOR UPDATE` row lock on `surplus_incidents` inside transaction | Return HTTP `409 Conflict` (`over_allocated`) and refresh live state via SSE |
| **R-06** | **Cross-Tenant Data Leakage** across multiple colleges | Security | Low | Critical | High | Enforce `FORCE ROW LEVEL SECURITY` on all 23 tenant tables (fails closed without `app.tenant_id`) | Dedicated cross-tenant 404 test suite run before every release |
| **R-07** | **Food-Safety Window Misconfiguration** leading to unsafe donation | Legal / Safety | Low | Critical | High | Enforce conservative defaults, require `>= 45 min` remaining, auto-divert expired food via scheduled job | Mandate explicit college food-safety officer review (`safety.reviewed = true`) before live rollout |
| **R-08** | **Offline Kitchen Sync Conflicts** on unstable hostel Wi-Fi | Operational | Medium | Medium | Medium | Queue logs in IndexedDB with idempotent upsert keys (`tenant, canteen, date, meal, dish`) | Surface pending queue badge and manual retry button in Kitchen PWA |
| **R-09** | **Scope Creep & Schedule Slip** during 9-week project timeline | Schedule | High | Medium | High | Time-boxed 2-week Agile sprints, MoSCoW prioritization (deferred SSO/S3/POS), weekly burndown review | Cut stretch goals (procurement/ERP) while protecting core CCA models and tests |
