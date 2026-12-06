# FoodWise — Software Requirements Specification (SRS) & Scope

**Project:** FoodWise — Demand Forecasting, Student Feedback, and Surplus Food Rescue Platform for College Canteens & Hostel Messes  
**Course:** Software Engineering (CCA – Team Activity)  
**CO Mapping:** CO1, CO3, CO5 | **SDG Mapping:** SDG 9 (Industry, Innovation and Infrastructure) & SDG 12.3 (Food Waste Reduction)  
**Repository:** https://github.com/hrdk6/FoodWise_hrdk

---

## 1. Problem Statement

College canteens and hostel messes prepare hundreds to thousands of meals per day without quantitative demand forecasts. Mess managers typically rely on static headcounts or manual intuition, failing to account for day-of-week habits, academic calendar events (exams, fests, vacations), weather (heavy rain shifts footfall between campus canteens and hostel messes), and student dish preferences. Because running out of food triggers immediate student dissatisfaction—an asymmetric cost penalty ($C_u \gg C_o$)—kitchens systematically over-prepare, resulting in substantial daily food waste, financial loss, and avoidable greenhouse-gas emissions ($\approx 2.5\text{ kg CO}_2\text{e}$ per kg of cooked food). Conversely, when unexpected disruptions (cancelled events, sudden rain, exam schedule shifts) leave large quantities of freshly cooked, safe surplus food unserved, kitchens lack a rapid, food-safety-compliant coordination mechanism to channel edible surplus to nearby community kitchens, shelters, gurdwara langars, or food banks before it expires.

## 2. Project Objectives

1. **Cost-Optimal Probabilistic Demand Forecasting:** Generate dish- and meal-level 11-quantile demand distributions via a per-canteen walk-forward ML model zoo with conformal calibration and newsvendor optimization ($q^* = F^{-1}(C_u / (C_u + C_o))$), accompanied by plain-language counterfactual reason codes.
2. **Closed-Loop Student Participation:** Provide a zero-friction, anonymous QR web interface for students to rate dishes, submit multilingual (English/Hindi/Hinglish) feedback, cast weekly menu votes, and submit meal RSVPs that feed directly into tomorrow's forecast.
3. **Rapid, Safe Surplus Food Rescue:** Detect large surplus events via configurable/P95 historical thresholds, enforce category- and storage-aware food-safety time gates, rank nearby redistribution places via OpenStreetMap Overpass API, enforce concurrency-safe portion allocation, and compute verified rescue impact (kg, meals, INR, $\text{CO}_2\text{e}$).
4. **Offline-Resilient Kitchen Operations:** Deliver a mobile-first, bilingual (English/Hindi) Progressive Web App (PWA) backed by IndexedDB so cooks can log prepared/served/leftover quantities even with intermittent hostel connectivity.
5. **Production Multi-Tenancy & Observability:** Isolate every college's operational data at the database layer using PostgreSQL 17 Row-Level Security (`FORCE ROW LEVEL SECURITY`), maintain an append-only audit trail, and provide a dedicated platform engineering admin console exposing only aggregate health metrics.

## 3. Stakeholders

| Stakeholder | Role / Interaction | Primary Needs |
|---|---|---|
| **College Mess / Canteen Manager** | Primary organisation user | Accurate daily prep plans with reasons, approval/override control, surplus rescue coordination, waste impact reports |
| **Kitchen Staff / Cooks** | Daily operational logger | Fast phone-first bilingual (EN/HI) 3-input logging, offline sync, visual dish photos, live depletion warnings |
| **College Students / Diners** | Public QR participant | Frictionless anonymous QR feedback, weekly dish voting, meal skip/eat RSVP without creating an account |
| **Nearby Food-Rescue Places** *(NGOs, Shelters, Langars, Food Banks, Gaushalas)* | External surplus recipients | Timely phone/WhatsApp alerts with clear dish details, allergen info, safe-until time, and pickup point (no mandatory portal sign-up) |
| **College Administration / Sustainability Office** | Oversight & compliance | Quantified waste reduction (before vs. after with bootstrap confidence intervals), PDF/CSV exports, food-safety window review |
| **Platform Admin / FoodWise Engineers** | System operators | Champion/challenger ML health, drift alerts, API latency/errors, job queue & dead-letter monitoring, DB health (aggregates only) |

## 4. System Scope

### In-Scope
- Multi-tenant web application (Organisation portal, Offline Kitchen PWA, Public Student QR page, Platform Admin Console).
- CSV/Excel historical data onboarding with fuzzy column/dish matching, data-quality checks, and dry-run validation.
- Automated ML training/serving pipeline: readiness tiers (Tier 0–3), censored demand imputation, walk-forward backtest across baselines/linear/tree models + NNLS ensemble, grouped conformal calibration, champion/challenger shadow evaluation, drift monitoring, and rollback.
- Live intraday service stock tracking with depletion curves and early surplus warnings.
- Surplus incident lifecycle (`detected -> open -> arranged -> closed/cancelled/rejected`), safety-window diversion (`people -> divert`), OpenStreetMap Overpass geo-search with privacy rounding (~1 km) and caching, atomic `FOR UPDATE` donation recording, and SSE real-time updates.
- Automated Wikimedia Commons dish-photo lookup (with photographer/licence attribution) and EXIF-stripped kitchen photo upload.
- Impact analytics (bootstrap waste reduction, sell-out rate, kg, INR, $\text{CO}_2\text{e}$, meals) with PDF/CSV export.

### Out-of-Scope (Non-Goals)
- Point-of-Sale (POS) billing, student mess fee payments, or inventory/procurement ERP.
- Operating a physical food-delivery fleet (FoodWise coordinates; recipients/volunteers collect).
- Legally certifying food safety (windows are tenant-configurable defaults requiring review by the college food-safety officer against local FSSAI guidelines).
- Native iOS/Android binaries (delivered as an installable PWA).

## 5. Functional Requirements

| ID | Category | Requirement Description |
|---|---|---|
| **FR-01** | Auth & Tenancy | Support two strictly separated account types (`organization` shared per college and `admin` for FoodWise engineers) with Argon2id hashing, short-lived JWT access tokens, rotating refresh tokens with reuse detection, and brute-force lockout. |
| **FR-02** | Tenancy Isolation | Enforce database-level multi-tenant isolation via PostgreSQL Row-Level Security (`FORCE ROW LEVEL SECURITY`) on all 23 tenant-owned tables so cross-tenant reads return 404/empty. |
| **FR-03** | Menu & Catalog | Manage campuses, canteens, meal schedules, dishes (course, diet, unit, portion kg, cost, food category, allergens, Hindi name), daily menu entries, and academic calendar events/disruptions. |
| **FR-04** | Historical Import | Import CSV/Excel service logs with fuzzy column/dish mapping, automated data-quality flags, and dry-run preview prior to commit. |
| **FR-05** | Offline Kitchen Log | Log daily prepared, served, leftover, and sold-out indicators per dish via a bilingual (EN/HI) PWA with IndexedDB offline queue and idempotent synchronization. |
| **FR-06** | Cold-Start Readiness | Classify each canteen into Tier 0 (<14 days), Tier 1 (14–59 days), Tier 2 (60–179 days), or Tier 3 ($\ge 180$ days) so new canteens receive a clearly labelled rule-based plan from day one. |
| **FR-07** | ML Forecasting | Train candidate models (Seasonal Naive, Weighted Mean, Ridge, Elastic Net, Extra Trees, HistGBM, NNLS Ensemble) on expanding-window time-ordered folds with right-censored demand imputation and conformal 11-quantile calibration. |
| **FR-08** | Prep Plan & Newsvendor | Compute cost-optimal preparation quantities $q^* = F^{-1}(C_u/(C_u+C_o))$, generate counterfactual reason codes, and allow managers to approve or override with mandatory justification. |
| **FR-09** | Champion / Challenger | Shadow newly trained challenger models for 7 unseen days and promote to champion only if promotion gates (skill $\ge 3\%$, calibration within $\pm 5\text{ pp}$, $|\text{bias}| \le 5\%$) pass; support rollback. |
| **FR-10** | Live Intraday Service | Record mid-service stock checkpoints, project depletion curves, and issue batch-cook or early-surplus warnings. |
| **FR-11** | Student QR Interface | Issue HMAC-signed session QR links allowing students to submit 1–5 ratings, aspect tags, portion feedback, free-text comments, meal RSVPs, and weekly dish votes without login. |
| **FR-12** | Feedback NLP & Privacy | Detect English/Hindi/Hinglish text, scrub phone numbers/emails/profanity, compute sentiment and spam down-weighting, and hide dish aggregates below the $k$-anonymity threshold ($k=5$). |
| **FR-13** | Surplus Detection & Safety | Validate surplus incidents against configurable minimums (`20 portions` / `5 kg`) and 90-day P95 waste; evaluate per-item food-safety time windows and divert expired or $<45\text{ min}$ items to animal feed/compost. |
| **FR-14** | Geo-Ranked Rescue Discovery | Query OpenStreetMap Overpass API around a 1 km-rounded coordinate cell (with 3-day PostgreSQL cache and stale fallback), rank places by distance, kind, phone availability, opening hours, and donation history, and generate ready-to-send WhatsApp/phone templates. |
| **FR-15** | Atomic Donation & Handover | Record agreed portions using `SELECT ... FOR UPDATE` row locking to prevent concurrent over-allocation, track weighed handovers and fell-through reversals, auto-reroute expired open incidents via scheduled jobs, and stream live snapshots over SSE. |
| **FR-16** | Dish Imagery | Fetch freely licensed Wikimedia Commons dish photos with photographer/licence credits or accept kitchen uploads (square-cropped with EXIF/GPS metadata stripped). |
| **FR-17** | Impact Reporting | Compute before-vs-after waste reduction with 400-sample day-level bootstrap 90% confidence intervals alongside sell-out rates, kg, INR, $\text{CO}_2\text{e}$, and meals; export as PDF and CSV. |
| **FR-18** | Admin Console & Webhooks | Expose engineer-only dashboards (ML monitoring, API latency/errors, job queue/dead letters, DB health, external service checks, Core Web Vitals, security lockouts) plus HMAC-signed tenant webhooks and an immutable audit log. |

## 6. Non-Functional Requirements

| ID | Quality Attribute | Target Specification |
|---|---|---|
| **NFR-01** | Performance | API p95 read latency $< 400\text{ ms}$; cached nearby-place discovery $< 250\text{ ms}$; SSE live rescue snapshots delivered within $< 2\text{ s}$ of database commit. |
| **NFR-02** | Availability & Resilience | Target $99.5\%$ API availability; kitchen logging remains $100\%$ functional offline via PWA Service Worker + IndexedDB; graceful degradation to cached/manual places when OpenStreetMap or Wikimedia APIs are unreachable. |
| **NFR-03** | Security & Tenant Isolation | Zero cross-tenant data leakage enforced at PostgreSQL engine level (`FORCE ROW LEVEL SECURITY`); OWASP-aligned password hashing (Argon2id), HMAC link binding, rate limiting, and zero plaintext secrets in source control. |
| **NFR-04** | Privacy | Per-tenant salted HMAC device hashes; $k$-anonymity floor ($k=5$) on student feedback; automatic 90-day text expiry; 1 km coordinate rounding before external Overpass queries; EXIF/GPS stripping on uploaded images. |
| **NFR-05** | Concurrency & Integrity | Zero portion over-allocation under concurrent rescue agreements (`FOR UPDATE` row locks); at-least-once background job execution with deduplication (`FOR UPDATE SKIP LOCKED`) and dead-lettering; append-only `audit_logs` database trigger. |
| **NFR-06** | Usability & Accessibility | Mobile-first responsive UI with bilingual English/Hindi support in Kitchen Mode, dish photography for rapid visual recognition, and WCAG 2.1 AA contrast guidelines. |
| **NFR-07** | Maintainability & Testability | Single Python 3.12 backend sharing one feature builder between training and serving (zero train/serve skew); auto-generated OpenAPI TypeScript client; $\ge 120$ automated unit, ML-leakage, and PostgreSQL integration tests (129 currently passing). |
| **NFR-08** | Portability | Containerized deployment via Docker Compose (`db`, `api`, `worker`, `web`/Nginx) runnable on a local laptop, institutional server, or cloud VM. |

## 7. Key Assumptions & Constraints

1. Kitchens have at least one smartphone or tablet with a modern web browser for daily logging and QR generation (continuous internet is *not* required during service).
2. Food-safety holding windows stored in tenant settings are conservative defaults and **must** be reviewed and signed off by the institution's food-safety officer against local regulations (e.g., FSSAI surplus food regulations in India) prior to live human donations.
3. OpenStreetMap coverage of shelters/NGOs varies by city; staff can always manually enter known local recipients, which are saved in donation history and prioritized in future rescues.
4. External weather (Open-Meteo), mapping (OpenStreetMap Overpass), and photo (Wikimedia Commons) APIs operate under fair-use/rate-limit policies and require caching and graceful fallback.
5. Each organisation's ML models train exclusively on its own historical data (`data_sharing = "none"` by default) to respect institutional data sovereignty.
