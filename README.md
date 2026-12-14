# 🍽️ FoodWise

**Intelligent Demand Forecasting, Student Feedback Analytics & Surplus Food Rescue for College Canteens and Hostel Messes**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=111827)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17%20(FORCE%20RLS)-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![ML Models](https://img.shields.io/badge/ML-LR%20%7C%20Ridge%20%7C%20ElasticNet%20%7C%20LightGBM-FF6F00)](https://scikit-learn.org/)
[![Tests](https://img.shields.io/badge/pytest-144%20passing-16A34A?logo=pytest&logoColor=white)](#testing--verification)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose%20Ready-2496ED?logo=docker&logoColor=white)](docker-compose.yml)
[![UN SDG](https://img.shields.io/badge/UN%20SDG-9%20%26%2012.3-E5243B)](https://sdgs.un.org/goals/goal12)

---

FoodWise answers three operational questions every campus kitchen faces daily:

1. **How much of each dish should we cook tomorrow?** Produces an 11-quantile demand distribution per dish and meal, computes a cost-optimal prep quantity using **Newsvendor optimization**, and explains every number in plain language (e.g., *"Rain forecast −6%, Exam week −9%, 1,755 RSVPs"*).
2. **What did students actually think of today's food?** Captures zero-login QR ratings, Hinglish-aware comments (with automatic PII scrubbing and $k=5$ anonymity protection), meal RSVPs, and weekly menu votes—feeding real attendance and satisfaction signals back into future forecasts.
3. **Where can safe leftover food go right now?** Runs an FSSAI-aligned food-safety time-window check and surfaces nearby **community kitchens, gurdwara langars, food banks, shelters, and children's/elders' homes** from OpenStreetMap (or switches to **gaushalas, animal shelters, and compost sites** if past the human-consumption window), tracking handovers and verified kg, meal, ₹, and CO₂e impact.

Each college uses **one shared organisation sign-in** for managers and cooks, while platform engineers use an isolated **Admin Console** for fleet-wide MLOps monitoring and system telemetry. Every organisation's models are trained strictly on its own PostgreSQL RLS-isolated data.

---

## Table of Contents

- [1. System Architecture (Colorful Diagrams)](#1-system-architecture)
  - [1.1 High-Level Platform & Deployment Architecture](#11-high-level-platform--deployment-architecture)
  - [1.2 Machine Learning & MLOps Pipeline](#12-machine-learning--mlops-pipeline)
  - [1.3 End-to-End Daily Kitchen & Student Loop](#13-end-to-end-daily-kitchen--student-loop)
  - [1.4 Surplus Rescue & Food-Safety State Machine](#14-surplus-rescue--food-safety-state-machine)
  - [1.5 Multi-Tenant Security & PostgreSQL RLS Isolation](#15-multi-tenant-security--postgresql-rls-isolation)
- [2. Core Capabilities](#2-core-capabilities)
- [3. Machine Learning & Forecasting Methodology](#3-machine-learning--forecasting-methodology)
- [4. Live Demo Results & Digital Twin](#4-live-demo-results--digital-twin)
- [5. Quick Start & Local Development](#5-quick-start--local-development)
- [6. API Overview](#6-api-overview)
- [7. Technology Stack & Architectural Decisions](#7-technology-stack--architectural-decisions)
- [8. Testing & Verification](#8-testing--verification)
- [9. Environment Variables](#9-environment-variables)
- [10. Repository Layout](#10-repository-layout)
- [11. Software Engineering CCA — Team, Board & Deliverables](#11-software-engineering-cca--team-board--deliverables)
- [12. Status, Demo Data & Food-Safety Notes](#12-status-demo-data--food-safety-notes)

---

## 1. System Architecture

### 1.1 High-Level Platform & Deployment Architecture

FoodWise runs as a cohesive **4-container Docker Compose stack** (`web`, `api`, `worker`, `db`) with zero extra message-broker infrastructure—PostgreSQL 17 handles relational storage, `FORCE ROW LEVEL SECURITY`, `SKIP LOCKED` job queues, geospatial ranking, and `LISTEN/NOTIFY` real-time Server-Sent Events (SSE).

```mermaid
flowchart TB
    subgraph CLIENTS["Client Interfaces (Browser & Mobile PWA)"]
        direction LR
        ORG["Organisation Web App<br/>(Plan, What-If, Impact, Models)"]
        KIT["Kitchen Mode PWA<br/>(Offline IndexedDB + Hindi/EN)"]
        STU["Student QR Web Page<br/>(Zero-Login Rate, RSVP, Vote)"]
        ADM["Admin Console<br/>(MLOps, Jobs, Telemetry)"]
    end

    subgraph EDGE["Reverse Proxy & Static Edge (Port 8080)"]
        NGX["Nginx 1.27 Alpine<br/>(SPA Assets, /api/v1 Proxy, SSE Stream)"]
    end

    subgraph APP["Application & Background Tier (Python 3.12)"]
        direction LR
        API["FastAPI API Server<br/>(18 Routers, JWT/Argon2id, SSE)"]
        WRK["Background Worker<br/>(SKIP LOCKED Queue + Scheduler)"]
        DOM["Shared Domain & ML Engine<br/>(Newsvendor, Safety Gate, 4-Model Zoo,<br/>Conformal Intervals, Counterfactuals)"]
        API --- DOM
        WRK --- DOM
    end

    subgraph DATA["Data & Artifact Persistence"]
        direction LR
        PG[("PostgreSQL 17<br/>(FORCE RLS, Audit Trigger,<br/>Job Queue, LISTEN/NOTIFY)")]
        VOL[("Shared Volume /data/storage<br/>(.joblib Models & Dish JPEGs)")]
    end

    subgraph EXT["External Services (Graceful Fallback)"]
        direction LR
        OSM["OpenStreetMap Overpass<br/>(Nearby NGOs & Shelters)"]
        WIKI["Wikipedia / Wikimedia<br/>(Freely Licensed Dish Photos)"]
        METEO["Open-Meteo API<br/>(Daily Weather & Rain Prob)"]
    end

    ORG --> NGX
    KIT --> NGX
    STU --> NGX
    ADM --> NGX

    NGX -->|"REST + SSE"| API
    API -->|"tenant_session (RLS)"| PG
    PG -.->|"LISTEN/NOTIFY"| API
    WRK -->|"Claim Jobs & Heartbeat"| PG
    DOM -->|"Read/Write Artifacts"| VOL
    API -->|"Cached 3-day Geo Lookup"| OSM
    WRK -->|"Auto-Fetch Photos"| WIKI
    WRK -->|"Warm Places & Weather"| OSM
    WRK --> METEO

    classDef client fill:#E0F2FE,stroke:#0284C7,stroke-width:2px,color:#0C4A6E
    classDef edge fill:#FEF3C7,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef app fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef core fill:#EDE9FE,stroke:#7C3AED,stroke-width:2px,color:#4C1D95
    classDef data fill:#DBEAFE,stroke:#2563EB,stroke-width:2px,color:#1E3A8A
    classDef ext fill:#FFE4E6,stroke:#E11D48,stroke-width:2px,color:#881337

    class ORG,KIT,STU,ADM client
    class NGX edge
    class API,WRK app
    class DOM core
    class PG,VOL data
    class OSM,WIKI,METEO ext
```

---

### 1.2 Machine Learning & MLOps Pipeline

Every canteen trains **exclusively on its own historical data** using a strict **4-model zoo** (`Linear Regression`, `Ridge Regression`, `Elastic Net`, and `LightGBM`) with zero legacy baselines. All models are evaluated on **walk-forward expanding time folds** using **`R²`**, **`RMSE`**, **`MAE`**, and **`MSE`**, calibrated with **grouped conformal prediction**, and governed by promotion gates and 7-day shadow testing.

```mermaid
flowchart LR
    subgraph IN["1. Data & Leakage-Free Features"]
        SRC["Service Logs + Weather +<br/>Calendar + RSVPs + Feedback"]
        IMP["Censored Demand Imputation<br/>(Sold-Out Rows Adjusted)"]
        FEAT["As-Of Feature Matrix<br/>(Lags, Rolling Stats, Menu<br/>Competition, Rain, Events)"]
        SRC --> IMP --> FEAT
    end

    subgraph CV["2. Walk-Forward Validation (4-Model Zoo)"]
        FOLDS["Expanding Time-Ordered Folds<br/>(Strict No-Leakage Guard)"]
        LR["Linear Regression"]
        RG["Ridge Regression"]
        EN["Elastic Net"]
        LGB["LightGBM"]
        FOLDS --> LR & RG & EN & LGB
    end

    subgraph EVAL["3. Regression Scoring & Calibration"]
        MET["Out-of-Fold Regression Metrics<br/>R² Score | RMSE | MAE | MSE"]
        CONF["Grouped Conformal Calibrator<br/>(11 Quantiles P05..P95 by Meal)"]
        GATES["Promotion Gates<br/>(Beats Champion RMSE, 80% Calib,<br/>Unbiased +-5%, Lower Sim Cost)"]
        LR & RG & EN & LGB --> MET --> CONF --> GATES
    end

    subgraph REG["4. Lifecycle & Live MLOps"]
        CHAMP["Champion Model<br/>(Serves Tomorrow's Plans)"]
        CHALL["Challenger Model<br/>(7-Day Silent Shadow Period)"]
        MON["Live 28-Day Monitoring<br/>(Live R², RMSE, MAE, MSE,<br/>Page-Hinkley, PSI Drift)"]
        GATES -->|"First Model"| CHAMP
        GATES -->|"Beats Current Champion"| CHALL
        CHALL -->|"Wins Shadow RMSE"| CHAMP
        CHAMP --> MON
        MON -.->|"Drift or Degradation"| FOLDS
    end

    FEAT --> FOLDS

    classDef ingest fill:#E0F2FE,stroke:#0284C7,stroke-width:2px,color:#0C4A6E
    classDef model fill:#FEF3C7,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef eval fill:#EDE9FE,stroke:#7C3AED,stroke-width:2px,color:#4C1D95
    classDef live fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef shadow fill:#FCE7F3,stroke:#DB2777,stroke-width:2px,color:#831843
    classDef mon fill:#FFEDD5,stroke:#EA580C,stroke-width:2px,color:#7C2D12

    class SRC,IMP,FEAT ingest
    class FOLDS,LR,RG,EN,LGB model
    class MET,CONF,GATES eval
    class CHAMP live
    class CHALL shadow
    class MON mon
```

---

### 1.3 End-to-End Daily Kitchen & Student Loop

```mermaid
sequenceDiagram
    autonumber
    actor Mgr as Mess Manager
    actor Cook as Kitchen Staff (PWA)
    actor Stu as Students (QR)
    participant API as FastAPI + ML Engine
    participant DB as PostgreSQL 17

    rect rgb(238, 242, 255)
        Note over Mgr,DB: Evening Planning Cutoff (21:30 IST)
        API->>DB: Load menu, weather, calendar events & RSVPs
        API->>API: Run Champion Model -> 11 Quantiles + Newsvendor Qty + Counterfactual Drivers
        API->>DB: Store proposed prep plan & shadow challenger predictions
        Mgr->>API: Review dish ranges & approve / override with reason
        API->>DB: Persist decisions & audit log
    end

    rect rgb(236, 253, 245)
        Note over Cook,DB: Next-Day Kitchen Service & Live Tracking
        Cook->>API: Open phone-first Kitchen Sheet (EN / Hindi)
        Cook->>API: Start Live Service & log remaining stock checkpoints
        API-->>Cook: Depletion projection + batch-cook or early-surplus advice
        Cook->>API: Sync cooked, leftover & plate waste (offline IndexedDB queue -> idempotent upsert)
        API->>DB: Commit service logs & evaluate surplus threshold
    end

    rect rgb(255, 247, 237)
        Note over Stu,DB: Student Feedback & Next-Day Attendance Loop
        Stu->>API: Scan QR (/s/token) -> rate dish, leave Hinglish comment, RSVP tomorrow, vote weekly special
        API->>API: Scrub PII (emails/phones), run Hinglish sentiment & aspect analysis
        API->>DB: Store anonymized feedback (k >= 5 floor enforced on reads)
    end
```

---

### 1.4 Surplus Rescue & Food-Safety State Machine

```mermaid
stateDiagram-v2
    classDef detect fill:#E0F2FE,stroke:#0284C7,stroke-width:2px,color:#0C4A6E
    classDef openPeople fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef openDivert fill:#FEF3C7,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef arranged fill:#EDE9FE,stroke:#7C3AED,stroke-width:2px,color:#4C1D95
    classDef terminal fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
    classDef rejected fill:#FFE4E6,stroke:#E11D48,stroke-width:2px,color:#881337

    [*] --> detected : Kitchen log or manual report

    detected --> rejected : Below min portions / kg / P95 threshold
    detected --> open_people : Within food-safety window (hot/chilled/ambient)
    detected --> open_divert : Past human-safe window

    state "open (People Route)" as open_people
    state "open (Divert Route)" as open_divert

    open_people --> open_divert : Safe window expires (surplus_expiry job)
    open_people --> arranged : Confirm NGO via OSM + Call/WhatsApp (atomic portion lock)
    open_divert --> arranged : Confirm Gaushala / Animal Shelter / Compost

    arranged --> closed : Weighed handover recorded (kg, meals, Rs, CO2e impact)
    open_people --> cancelled : Cancelled by staff
    open_divert --> cancelled : Cancelled by staff
    arranged --> cancelled : Handover fell through

    rejected --> [*]
    closed --> [*]
    cancelled --> [*]

    class detected detect
    class open_people openPeople
    class open_divert openDivert
    class arranged arranged
    class closed,cancelled terminal
    class rejected rejected
```

---

### 1.5 Multi-Tenant Security & PostgreSQL RLS Isolation

```mermaid
flowchart LR
    REQ["Incoming HTTP Request<br/>(Bearer JWT + CSRF Header)"]
    AUTH{"Verify JWT &<br/>Account Scope"}
    ORG_CTX["Organisation Principal<br/>(role = organization,<br/>tenant_id = UUID)"]
    ADM_CTX["Admin Principal<br/>(role = admin,<br/>tenant_id = NULL)"]
    SESS["tenant_session(tid)<br/>SET LOCAL app.tenant_id = :tid"]
    SYS["system_session()<br/>SET LOCAL app.bypass_rls = 'on'<br/>(Aggregates Only)"]
    RLS[("PostgreSQL 17 FORCE RLS<br/>20+ Tenant Tables Isolated<br/>+ Append-Only audit_logs Trigger")]

    REQ --> AUTH
    AUTH -->|"Org Token"| ORG_CTX --> SESS --> RLS
    AUTH -->|"Admin Token"| ADM_CTX --> SYS --> RLS

    classDef req fill:#FEF3C7,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef gate fill:#EDE9FE,stroke:#7C3AED,stroke-width:2px,color:#4C1D95
    classDef org fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef adm fill:#FFE4E6,stroke:#E11D48,stroke-width:2px,color:#881337
    classDef db fill:#DBEAFE,stroke:#2563EB,stroke-width:2px,color:#1E3A8A

    class REQ req
    class AUTH gate
    class ORG_CTX,SESS org
    class ADM_CTX,SYS adm
    class RLS db
```

---

## 2. Core Capabilities

| Area | Implemented Capabilities |
|---|---|
| **Dual Account Separation** | One shared organisation account for managers and cooks inside a college; a dedicated `/admin/login` console for FoodWise engineers. Sign-in portals enforce strict account-type isolation, Argon2id password hashing, rotating refresh tokens with reuse detection, and brute-force lockout. |
| **Tomorrow's Prep Plan** | Per dish & meal: 11-quantile demand distribution (`P05`–`P95`), Newsvendor cost-optimal quantity, counterfactual plain-language drivers (*Rain forecast*, *Exam week*, *RSVPs*, *Recent rating*), one-click approval, or override with reason & expected waste/shortage preview. |
| **4-Model Forecasting Zoo** | Exclusively trains and compares **Linear Regression**, **Ridge Regression**, **Elastic Net**, and **LightGBM** per canteen via walk-forward time-series backtesting (no baselines, no redundant ensembles). |
| **Regression Metrics (`R²`, `RMSE`, `MAE`, `MSE`)** | Evaluates every candidate model, hold-out fold, meal breakdown, live 28-day window, and daily admin telemetry chart using **`R²` score**, **`RMSE`**, **`MAE`**, and **`MSE`**. |
| **Conformal Intervals & Gates** | Grouped conformal prediction calibrated on out-of-fold residuals by meal and special calendar days. Promotion gates verify beating champion `RMSE`, 80% interval coverage (`±5 pp`), bias (`±5%`), and simulated cost. |
| **Champion / Challenger MLOps** | New winners shadow the active champion for 7 unseen live days before automatic promotion. Continuous monitoring tracks live `R²`/`RMSE`/`MAE`/`MSE`, Page-Hinkley error shifts, PSI footfall drift, shortage rates, auto-retraining, and one-click rollback. |
| **Censored Demand Handling** | Sold-out servings are treated as right-censored lower bounds and imputed rather than accepted as true demand, preventing shortage spirals. |
| **What-If Simulator** | Interactive scenario explorer allowing staff to vary expected headcount (`%`), rain probability, and campus events to preview real-time forecast shifts before locking menus. |
| **Offline-First Kitchen PWA** | Phone-first kitchen logging in English and Hindi with steppers, IndexedDB queue (`idb-keyval`), background sync, idempotent natural-key upserts, and outlier/unit-mismatch quality flags. |
| **Live Service Depletion Tracker** | Intraday remaining-stock checkpoints fitted to $F(t) = 1 - (1 - t)^k$ project end-of-service leftovers, trigger batch-cooking run-out alerts, and warn early if a surplus rescue will be needed. |
| **Bring-Your-Own-Data Import** | CSV/XLSX upload with fuzzy column & dish mapping, automated data-quality scoring report, dry-run validation, and transactional commit. |
| **Student QR Feedback Loop** | Lazy-loaded zero-login mobile page (`/s/<token>`) for one-tap dish ratings, aspect chips, multilingual/Hinglish comments (regex PII redaction + 90-day text auto-purge), next-day meal RSVPs, and weekly special votes. Scores stay hidden below a $k = 5$ anonymity floor. |
| **Surplus Rescue Engine** | Configurable portion/kg/P95 threshold, FSSAI-style food-safety time-window gate, live OpenStreetMap Overpass place discovery (ranked by distance, category, phone availability, opening hours, and past donation success), one-tap Call/WhatsApp/Directions, concurrency-safe allocation, weighed handovers, and real-time SSE updates. |
| **Automatic Dish Photography** | Automatically fetches lead Wikipedia / Wikimedia Commons photos (scored on title match & free licences, with photographer credit), square-cropped to 480×480 JPEG with EXIF/GPS metadata stripped. Supports kitchen photo uploads and alternative picks. |
| **Impact & Sustainability Reports** | Bootstrap 90% confidence interval comparing FoodWise-guided vs hand-planned waste alongside sell-out rates; computes kg avoided, ₹ saved, kg CO₂e avoided, and meals rescued. One-click **PDF report** and **CSV export**. |
| **Engineering Admin Console** | Fleet-wide model health table, daily live `RMSE` chart (with `MAE`/`MSE` tooltips), version drill-down modal, API RPS/latency/5xx charts, job queue & dead-letter inspector, worker heartbeats, PostgreSQL size/connections/cache hit, external API health, Core Web Vitals, and auth security events. |

---

## 3. Machine Learning & Forecasting Methodology

### 3.1 Candidate Models
Every canteen trains and evaluates strictly four interpretable-to-nonlinear regression models on the shared as-of feature pipeline (`backend/foodwise/ml/zoo.py`):

| Algorithm | Key | Family | Role in Zoo |
|---|---|---|---|
| **Linear Regression** | `linear_regression` | Linear | Unregularized ordinary least-squares baseline reference inside the 4-model suite |
| **Ridge Regression** | `ridge` | Linear ($L_2$) | Regularized linear model tuned via inner CV for correlated lag/calendar features |
| **Elastic Net** | `elastic_net` | Linear ($L_1 + L_2$) | Sparse regularized model strong on structured campus seasonality & high-dimensional dish indicators |
| **LightGBM** | `lightgbm` | Gradient Boosting | Tree ensemble capturing nonlinear interactions (rain × snack dishes, exams × weekday, menu rivalry) |

### 3.2 Evaluation Metrics
All backtest folds, hold-out splits, meal breakdowns, shadow comparisons, and rolling 28-day live monitors are evaluated with four standard regression metrics (`backend/foodwise/ml/selection.py`):

- **Coefficient of Determination ($R^2$):**
  $$R^2 = 1 - \frac{\sum_{i=1}^{n} (y_i - \hat{y}_i)^2}{\sum_{i=1}^{n} (y_i - \bar{y})^2}$$
- **Mean Squared Error ($\text{MSE}$):**
  $$\text{MSE} = \frac{1}{n} \sum_{i=1}^{n} (y_i - \hat{y}_i)^2$$
- **Root Mean Squared Error ($\text{RMSE}$):**
  $$\text{RMSE} = \sqrt{\text{MSE}}$$
- **Mean Absolute Error ($\text{MAE}$):**
  $$\text{MAE} = \frac{1}{n} \sum_{i=1}^{n} |y_i - \hat{y}_i|$$

Models are ranked by lowest **`RMSE`** (with highest **`R²`**, lowest **`MAE`**, and lowest **`MSE`** displayed side-by-side everywhere). Sold-out rows are excluded from accuracy metrics because their uncensored true demand is unobserved.

### 3.3 Newsvendor Cost-Optimal Prep Quantities
Instead of cooking the median forecast (`P50`), FoodWise maps the calibrated 11-quantile distribution (`P05`–`P95`) to the cost-optimal **critical ratio**:

$$CR = \frac{c_u}{c_u + c_o} = \frac{r}{r + 1}$$

where $r = c_u / c_o$ is the canteen's configurable `shortage_to_waste_ratio` (e.g., $r = 5.0 \Rightarrow 83\text{rd percentile}$ for a prepaid hostel mess; $r = 3.5 \Rightarrow 78\text{th percentile}$ for a walk-in counter canteen).

### 3.4 Counterfactual Plain-Language Drivers
For every forecasted dish, `backend/foodwise/ml/explain.py` perturbs each active feature group (rain, exam/holiday/fest calendar, student RSVPs, menu competition, feedback sentiment) back to its neutral state and re-runs the exact champion model to measure its percentage impact—guaranteeing model-agnostic, human-readable explanations.

---

## 4. Live Demo Results & Digital Twin

`foodwise seed` builds **Sahyadri Institute of Technology** as a live **digital twin**: true demand is generated from a simulated Pune academic calendar (semesters, mid/end-sem exams, vacations, holidays, cultural fest, placement drives), weather, dish quality, and menu rivalry. Eight months are cooked using manual buffers, then FoodWise trains a champion and the simulated kitchen cooks FoodWise plans for three weeks against true demand—so every impact and accuracy figure is genuinely produced by the running system.

### Verified Seeded Demo Metrics (4-Model Pipeline)

| College / Canteen | Champion Model | Backtest `R²` | Backtest `RMSE` | Backtest `MAE` | Backtest `MSE` | Live 28d `R²` | Live 28d `RMSE` |
|---|---|---:|---:|---:|---:|---:|---:|
| **Sahyadri — North Mess** | `Elastic Net v2` (won 7d shadow) | **0.984** | 89.05 | 49.42 | 7,930.51 | **0.986** | 84.85 |
| **Sahyadri — Central Canteen** | `Elastic Net v1` (`v3` in shadow) | **0.957** | 17.22 | 12.04 | 296.37 | **0.974** | 14.20 |
| **Riverside — Riverside Canteen** | `LightGBM v1` (10-day cold start) | **0.290** | 37.67 | 28.25 | 1,418.75 | – | – |

- **Sahyadri 90-Day Impact:** **21–25% reduction in unserved food** (`1,105–1,304 kg` avoided before cooking, **₹1.21–1.43 lakh** ingredient cost saved, **3.4–3.9 tonnes CO₂e** avoided, **268 kg / 669 meals** rescued across 9 historical incidents).
- **Daily Progression:** A scheduled `demo_tick` worker job advances the digital twin each day so menus, weather, RSVPs, logs, and tomorrow's plans stay current.

---

## 5. Quick Start & Local Development

### Prerequisites
- **Docker Desktop** (for PostgreSQL 17 or full containerized stack)
- **Python 3.12+** with [uv](https://docs.astral.sh/uv/) (for local host development)
- **Node.js 20+** & `npm` (for local frontend dev server)

### Option A: Full Stack via Docker Compose (Recommended)

```bash
docker compose up -d --build
```

Wait ~15 seconds for migrations and initial demo seeding, then open:
- **Organisation App:** http://localhost:8080
- **Admin Console:** http://localhost:8080/admin/login
- **API OpenAPI Docs:** http://localhost:8080/docs

### Option B: Local Host Development (Hot Reload)

```bash
# 1. Start PostgreSQL 17 (exposes localhost:5433)
docker compose up -d db

# 2. Install backend dependencies, migrate schema, and seed demo colleges
cd backend
uv sync
uv run foodwise migrate
uv run foodwise seed

# 3. Start API server (Terminal 1)
uv run foodwise api --port 8000

# 4. Start background worker & scheduler (Terminal 2)
uv run foodwise worker

# 5. Start React 19 + Vite 7 dev server (Terminal 3)
cd ../web
npm install
npm run dev
```

Open http://localhost:5173 (or http://localhost:5173/admin/login).

### Development Demo Accounts (Password: `foodwise-demo`)

| Portal | Email | Description |
|---|---|---|
| Organisation (`/login`) | `team@sahyadri.example` | **Sahyadri Institute of Technology** — 8 months history, 2 canteens, 32 dish photos, 46k+ ratings, 9 past rescues |
| Organisation (`/login`) | `team@riverside.example` | **Riverside College of Commerce** — 10-day cold-start onboarding tier, 6 dish photos |
| Admin Console (`/admin/login`) | `admin@foodwise.example` | **FoodWise Engineering** — fleet-wide MLOps, job queue, workers, DB & API telemetry |

> Demo accounts are strictly development-only: `foodwise seed` refuses to run when `FOODWISE_ENV=production`, and the API refuses to boot in production if any seeded account exists.

---

## 6. API Overview

All application routes live under `/api/v1` and generate typed TypeScript clients via `openapi-typescript` ([openapi.json](web/openapi.json) → [schema.d.ts](web/src/api/schema.d.ts)).

| Router Module | Prefix / Endpoints | Purpose |
|---|---|---|
| `auth.py` | `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me`, `/auth/password`, `/auth/demo` | Argon2id login, rotating refresh cookies, CSRF enforcement, demo one-click sign-in |
| `tenant.py` | `/tenant`, `/tenant/settings`, `/tenant/canteens`, `/tenant/audit` | Organisation profile, cost/safety settings, canteen CRUD, append-only audit log |
| `catalog.py` | `/dishes`, `/menu`, `/calendar` | Dish catalogue, weekly menu scheduling, campus holidays/exams/events |
| `forecasts.py` | `/forecasts/plan`, `/forecasts/{id}/decide`, `/forecasts/approve-all`, `/forecasts/whatif`, `/forecasts/accuracy`, `/forecasts/disruption` | Tomorrow's plans, overrides, What-If simulation, `R²`/`RMSE`/`MAE`/`MSE` accuracy & override FVA |
| `models.py` | `/models`, `/models/{id}`, `/models/train`, `/models/{id}/promote`, `/models/rollback`, `/jobs/{id}` | Model versions, 4-model leaderboards, training jobs, manual promotion & rollback |
| `logs.py` | `/logs/sheet`, `/logs/bulk`, `/logs/summary` | Kitchen sheet, offline-friendly idempotent bulk sync, outlier quality flags |
| `live.py` | `/live`, `/live/start`, `/live/{id}/checkpoint` | Intraday depletion tracking & early surplus alerts |
| `imports.py` | `/imports`, `/imports/{id}/preview`, `/imports/{id}/commit` | CSV/XLSX upload, fuzzy column/dish mapping, quality scoring, dry-run & commit |
| `dataset.py` | `/dataset/summary`, `/dataset/rows` | Historical dataset explorer & feature readiness inspection |
| `feedback.py` & `public.py` | `/feedback/summary`, `/feedback/qr`, `/public/s/{token}` | Student feedback analytics, QR token signing, zero-login mobile rating/RSVP/vote API |
| `incidents.py` & `places.py` | `/incidents`, `/incidents/{id}/donations`, `/incidents/{id}/handover`, `/incidents/stream`, `/places/nearby` | Surplus rescue lifecycle, OpenStreetMap Overpass lookup, atomic allocations, SSE stream |
| `media.py` | `/media/dishes/{id}`, `/dishes/{id}/image/*` | Cached Wikimedia/uploaded dish JPEGs, candidate picker, EXIF-stripped uploads |
| `impact.py` | `/impact/summary`, `/reports/impact.pdf`, `/reports/logs.csv` | Bootstrap waste reduction, CO₂e/₹/meals metrics, PDF & CSV downloads |
| `webhooks.py` | `/webhooks`, `/webhooks/{id}/test` | HMAC-SHA256 signed event webhooks (`forecast.generated`, `model.promoted`, etc.) |
| `ops.py` & `health.py` | `/ops/overview`, `/ops/models`, `/ops/jobs`, `/ops/system`, `/ops/people`, `/health/live`, `/health/ready`, `/metrics` | Engineering admin telemetry, Prometheus metrics, liveness/readiness probes |

---

## 7. Technology Stack & Architectural Decisions

| Layer | Technology |
|---|---|
| **Frontend** | React 19, Vite 7, TypeScript 5.9, Tailwind CSS 4, TanStack Query, React Router 7, Recharts, Leaflet, `vite-plugin-pwa`, `idb-keyval`, `openapi-fetch` |
| **Backend & Worker** | Python 3.12+, FastAPI, Uvicorn, SQLAlchemy 2, Alembic, Pydantic 2, Argon2id, PyJWT, `fpdf2`, Pillow, `prometheus-client` |
| **Machine Learning** | `scikit-learn` (Linear, Ridge, Elastic Net), `LightGBM`, `pandas`, `numpy`, `scipy`, `joblib` |
| **Database & Queue** | PostgreSQL 17 (`FORCE RLS`, `SKIP LOCKED` job queue, `LISTEN/NOTIFY` SSE, `cube`/`earthdistance`, append-only audit trigger) |
| **Infrastructure** | Multi-stage Dockerfiles (`infra/backend.Dockerfile`, `infra/web.Dockerfile`), Nginx 1.27 reverse proxy, Docker Compose |

### Key Design Evolutions (Original Spec → Built System)

| Original Design | As Built | Engineering Rationale |
|---|---|---|
| Node API + separate Python ML service | Unified Python FastAPI + Worker runtime | Shared feature builder between training and serving eliminates train/serve skew |
| MongoDB | PostgreSQL 17 | Relational schema, database-enforced `FORCE RLS`, transactional atomic donation claims, and geospatial extensions |
| Redis + BullMQ | PostgreSQL `FOR UPDATE SKIP LOCKED` queue | Eliminates an extra stateful service while supporting retries, backoff, deduplication, and dead-lettering |
| SHAP | Counterfactual driver perturbations | Model-agnostic across all 4 models and yields direct kitchen-readable percentage deltas |
| MAPIE | Custom grouped conformal calibration | Calibrates intervals by meal and special calendar days with zero extra dependency overhead |
| P10/P50/P90 only | Full 11-quantile grid (`P05`–`P95`) | Enables exact Newsvendor lookup at any custom service level |
| Separate student mobile app | Lazy-loaded public route (`/s/<token>`) | Single deployment; students download only a tiny public bundle on mobile |
| Pre-registered NGO partner portal | Live OpenStreetMap Overpass discovery | Zero onboarding friction for local shelters/langars; past handovers boost ranking automatically |
| 7-model zoo + WAPE + baselines | Focused 4-model zoo + `R²`, `MSE`, `MAE`, `RMSE` | Cleaner regression evaluation with standard academic & production error metrics |

---

## 8. Testing & Verification

```bash
# Backend linter (Ruff)
cd backend && uv run ruff check .

# Full backend test suite (144 tests — uses foodwise_test in Docker Postgres)
docker compose up -d db
cd backend && uv run pytest

# Regenerate OpenAPI & TypeScript client types (after API schema changes)
cd backend && uv run python -c "import json; from foodwise.main import create_app; open('../web/openapi.json', 'w', encoding='utf-8').write(json.dumps(create_app().openapi(), indent=2) + '\n')"
cd ../web && npm run api:types

# Frontend TypeScript check & production PWA build
cd web && npm run typecheck && npm run build
```

**Test coverage (144 passing tests):**
- **Domain rules:** Newsvendor optimality, FSSAI-style safety windows, OpenStreetMap place classification/opening-hours/ranking, dish-photo matching, CSV data-quality checks, Hinglish NLP & PII redaction.
- **ML guarantees:** Exact `R²`/`MSE`/`MAE`/`RMSE` unit checks, future-row leakage perturbation guard, strictly ordered expanding folds, conformal coverage, 4-model zoo integrity, and golden-dataset accuracy tests.
- **Database, Security & API flows:** Cross-tenant `404` & PostgreSQL `FORCE RLS` isolation on every endpoint, org/admin sign-in separation, refresh-token reuse revocation, brute-force lockout, concurrent rescue allocation race safety, EXIF stripping on uploads, offline log sync, webhook signing, and regression tests ([test_bug_regressions.py](backend/tests/test_bug_regressions.py)).

---

## 9. Environment Variables

| Variable | Default (Dev) | Purpose |
|---|---|---|
| `FOODWISE_ENV` | `development` | `development` or `production` (blocks demo seeding/accounts in production) |
| `FOODWISE_DATABASE_URL` | `postgresql+psycopg://foodwise:foodwise@db:5432/foodwise` | PostgreSQL 17 connection URL |
| `FOODWISE_DB_PORT` | `5433` | Host port mapped to PostgreSQL in Docker Compose |
| `FOODWISE_JWT_SECRET` | Dev placeholder | Secret for signing access/refresh JWTs (must be changed in production) |
| `FOODWISE_LINK_SECRET` | Dev placeholder | Secret for signing Student QR session tokens |
| `FOODWISE_PUBLIC_BASE_URL` | `http://localhost:8080` | Base URL used in generated QR links & notifications |
| `FOODWISE_CORS_ORIGINS` | `["http://localhost:8080"]` | JSON list of allowed frontend origins |
| `FOODWISE_STORAGE_DIR` | `/data/storage` | Local/mounted directory for `.joblib` artifacts and dish JPEGs |

---

## 10. Repository Layout

```text
FoodWise/
├── backend/
│   ├── foodwise/
│   │   ├── api/            # 18 FastAPI routers (auth, forecasts, models, logs, live, feedback, incidents, places, ops, ...)
│   │   ├── core/           # Config, RLS sessions, Argon2id/JWT security, SKIP LOCKED jobs, LISTEN/NOTIFY SSE, storage
│   │   ├── domain/         # Pure rules: newsvendor, safety windows, OSM place ranking, data quality, readiness, Hinglish NLP
│   │   ├── ml/             # 4-model zoo (LR, Ridge, Elastic Net, LightGBM), features, conformal, R2/MSE/MAE/RMSE selection, monitoring
│   │   ├── services/       # Surplus rescue engine, Overpass places, Wikimedia dish photos, weather, webhooks
│   │   ├── sim/            # Digital twin world simulation, seeder, daily demo_tick
│   │   └── cli.py, main.py, tasks.py, worker.py
│   ├── migrations/         # Alembic schema, PostgreSQL FORCE RLS policies, append-only audit trigger
│   └── tests/              # 144 pytest unit, ML, security & integration regression tests
├── web/
│   ├── openapi.json        # Exported FastAPI OpenAPI schema
│   └── src/
│       ├── api/            # Generated TypeScript types (schema.d.ts), fetch client, TanStack Query hooks
│       ├── pages/          # Staff pages + admin/ console + public/StudentSession.tsx
│       ├── ui/             # Design system, DemandShape, DishPhoto, PlaceFinder, Recharts & Leaflet maps
│       └── lib/            # Offline IndexedDB queue, formatters, i18n (EN/HI), Web Vitals
├── infra/                  # backend.Dockerfile, web.Dockerfile, nginx.conf, postgres/init.sql
├── requirements/           # Stage 1 SRS, stakeholders, scope & non-goals
├── planning/               # Stage 3/5 WBS, 9-week Gantt, Kanban CSV & GitHub Projects board screenshot
├── diagrams/               # Stage 4 editable diagrams.net (.drawio) models (DFD L0–L2, UML, Layered Arch)
├── report/                 # Stage 7 modular LaTeX CCA report + compiled FoodWise_CCA_Report.pdf
├── presentation/           # Stage 7 CCA & EVS Review 2 slides (.pptx/.pdf) + oral demo script
└── docker-compose.yml      # Full 4-service deployment stack
```

---

## 11. Software Engineering CCA — Team, Board & Deliverables

- **Course & Assessment:** Software Engineering — Continuous Comprehensive Assessment (CCA Team Activity | **CO1, CO3, CO5** | **UN SDG 9 & SDG 12.3**)
- **Public Kanban Board (GitHub Projects):** [FoodWise SE CCA Board](https://github.com/users/hrdk6/projects/1) — Views: [Kanban Board](https://github.com/users/hrdk6/projects/1/views/1) | [WBS & Schedule Table](https://github.com/users/hrdk6/projects/1/views/2) | [Project Roadmap](https://github.com/users/hrdk6/projects/1/views/3)
- **Issue Tracking & Milestones:** [Issues (`#2`–`#15`)](https://github.com/hrdk6/FoodWise_EVS/issues) | [Milestones (`M1`–`M5`)](https://github.com/hrdk6/FoodWise_EVS/milestones)

### Team Members & Assigned Roles

| Team Member | Assigned Role | Primary Engineering & CCA Contributions |
|---|---|---|
| **Hardik Gaonkar** | Backend/RLS & ML Architecture | Initial SRS/design doc, PostgreSQL 17 `FORCE RLS` & audit trigger, Argon2id/JWT auth, 4-model ML pipeline (`R²`/`MSE`/`MAE`/`RMSE`) & conformal calibration, surplus rescue engine, Docker deployment |
| **Deepak Kumar** | Frontend Engineering (React PWA) & System Design | React 19 + Vite 7 PWA, offline IndexedDB kitchen queue, balanced DFD Levels 0/1/2, 7 editable `.drawio` models, architecture & deployment design |
| **Aman K** | Student QR Loop, QA Testing & Ethical Review | Zero-login Student QR feedback/RSVP loop, Hinglish NLP & PII scrubbing, $k=5$ anonymity check, `pytest` verification audit (`144` tests), 10-area ACM/IEEE & OWASP ethical risk register |
| **Prathweesh Dixit** | Planning, Documentation & Presentation | 198-hour WBS & 9-week Gantt schedule, GitHub Projects Kanban board & CSV export, Data Dictionary compilation, compiled LaTeX CCA report, PowerPoint decks & oral walkthrough script |

### CCA Folder Map

| Directory | CCA Stage | Key Deliverables |
|---|---|---|
| [`requirements/`](requirements/) | Stage 1 | [`SRS_and_Stakeholders.md`](requirements/SRS_and_Stakeholders.md) — Problem statement, 6 stakeholders, scope, non-goals, FR-01..18, NFR-01..08 |
| [`planning/`](planning/) | Stages 3 & 5 | [`WBS_and_Schedule.md`](planning/WBS_and_Schedule.md), [`kanban_board.csv`](planning/kanban_board.csv), [`github_project_board_screenshot.png`](planning/github_project_board_screenshot.png), [`BOARD_SETUP.md`](planning/BOARD_SETUP.md) |
| [`diagrams/`](diagrams/) | Stage 4 | 7 editable [diagrams.net](https://app.diagrams.net/) (`.drawio`) models: Process Model, DFD L0/L1/L2, UML Sequence, State Machine, Layered Architecture |
| [`report/`](report/) | Stages 1–7 | [`FoodWise_CCA_Report.pdf`](report/FoodWise_CCA_Report.pdf) & modular LaTeX source (`FoodWise_CCA_Report.tex`, `sections/`, `figures/`) |
| [`presentation/`](presentation/) | Stage 7 | [`FoodWise_CCA_Presentation.pptx`](presentation/FoodWise_CCA_Presentation.pptx), [`FoodWise_CCA_Presentation.pdf`](presentation/FoodWise_CCA_Presentation.pdf), [`FoodWise_BAIP508_EVS_Review2.pptx`](presentation/FoodWise_BAIP508_EVS_Review2.pptx), [`FoodWise_BAIP508_EVS_Review2.pdf`](presentation/FoodWise_BAIP508_EVS_Review2.pdf), [`oral_demo_script.md`](presentation/oral_demo_script.md) |

---

## 12. Status, Demo Data & Food-Safety Notes

### Verified in Current Build
- Full Docker Compose stack (`db`, `api`, `worker`, `web`) built and verified live on `http://localhost:8080`.
- **144/144** backend `pytest` tests passing, `ruff check .` clean, `tsc -b` + `vite build` passing, and end-to-end live browser verification across Sahyadri, Riverside, Student QR, and Admin Console with zero console or HTTP 5xx errors.

### Planned Future Work
- Automated Playwright end-to-end suite & dedicated phone-width visual regression tests.
- CI/CD GitHub Actions workflow, college SSO (OIDC), S3-compatible object storage adapter, and self-service organisation sign-up.
- Inventory and procurement planning module (stretch goal).

### Demo Data & Food-Safety Disclaimers
- Historical rescue recipients in the seeded demo dataset are fictional and explicitly marked `(demo)`.
- Live recipient suggestions come from **OpenStreetMap**; coverage and phone numbers vary by city, and staff should always call and verify a recipient before dispatching food.
- Configurable food-safety holding windows are conservative defaults—a college's food-safety officer and legal counsel must review all food-safety windows and donation policies (e.g., FSSAI surplus food recovery guidelines) before live human donations.

## Project overview
FoodWise_EVS is the name of this project.

## Contribution guidelines
Keep changes focused and explain their purpose in the commit message.

## Reporting issues
When reporting an issue, include steps to reproduce it and the expected and actual results.

## Keeping documentation current
Update the documentation when setup instructions or project behavior changes.

## Before pushing
Review your changes and run the project's relevant checks before pushing.
