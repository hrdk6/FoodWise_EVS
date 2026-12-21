<div align="center">

# FoodWise

**Intelligent Demand Forecasting, Student Feedback Analytics, and Surplus Food Rescue for College Canteens and Hostel Messes**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-1E3A5F?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-0D9488?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-0284C7?style=flat-square&logo=react&logoColor=white)](https://react.dev/)
[![TypeScript 5.9](https://img.shields.io/badge/TypeScript-5.9-2563EB?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17%20FORCE%20RLS-3730A3?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker Compose](https://img.shields.io/badge/Docker-4--Service%20Stack-0369A1?style=flat-square&logo=docker&logoColor=white)](docker-compose.yml)

[![ML Zoo](https://img.shields.io/badge/ML%20Zoo-LR%20%7C%20Ridge%20%7C%20ElasticNet%20%7C%20LightGBM-D97706?style=flat-square)](backend/foodwise/ml/zoo.py)
[![Metrics](https://img.shields.io/badge/Metrics-R%C2%B2%20%7C%20RMSE%20%7C%20MAE%20%7C%20MSE-7C3AED?style=flat-square)](backend/foodwise/ml/selection.py)
[![Automated Tests](https://img.shields.io/badge/Tests-149%20pytest%20%2B%204%20Vitest-15803D?style=flat-square)](#9-testing-linting-and-quality-verification)
[![UN SDG](https://img.shields.io/badge/UN%20SDG-9%20%26%2012.3-BE123C?style=flat-square)](https://sdgs.un.org/goals/goal12)

<br/>

[Architecture](#1-system-architecture) &middot;
[Capabilities](#2-core-capabilities) &middot;
[ML Methodology](#3-machine-learning-and-forecasting-methodology) &middot;
[Surplus Rescue](#4-surplus-food-rescue-and-safety-engineering) &middot;
[Demo Results](#5-live-demo-results-and-digital-twin) &middot;
[Quick Start](#6-quick-start-and-local-development) &middot;
[API Reference](#7-api-architecture-and-router-reference) &middot;
[Testing](#9-testing-linting-and-quality-verification) &middot;
[Team](#12-software-engineering-cca-team-board-and-deliverables)

</div>

---

## Executive Overview

**FoodWise** is a multi-tenant operations, machine learning, and food-rescue platform built specifically for college canteens and hostel messes. It answers three daily operational questions through one unified, offline-capable web platform:

| Operational Question | How FoodWise Solves It |
|---|---|
| **1. How much of each dish should we cook tomorrow?** | Produces a calibrated **11-quantile demand distribution (`P05`–`P95`)** per dish and meal, computes cost-optimal prep quantities using **Newsvendor optimization**, extracts **global feature importance**, and explains every forecast with plain-language counterfactual drivers (e.g., *"Rain forecast -6%, Exam week -9%, 1,755 RSVPs"*). |
| **2. What did students actually think of today's food?** | Captures zero-login mobile QR ratings, multilingual/Hinglish comments (with regex PII redaction, 90-day text auto-purge, and a $k = 5$ anonymity floor), next-day meal RSVPs, and weekly menu votes—feeding real satisfaction and attendance signals straight back into future forecasts. |
| **3. Where can safe leftover food go right now?** | Runs an FSSAI-aligned configurable food-safety holding-window check and surfaces nearby **community kitchens, gurdwara langars, food banks, shelters, and care homes** from OpenStreetMap (or automatically diverts to **gaushalas, animal shelters, and compost sites** once past the human-safe window), tracking atomic portion claims and verified kg, meal, ₹, and CO₂e impact. |

Each college operates through **one shared organisation sign-in** for mess managers and kitchen staff, while platform engineers use a strictly isolated **Admin Console** (`/admin/login`) for fleet-wide MLOps telemetry, job queues, and database health. Every organisation's models train strictly on its own PostgreSQL `FORCE ROW LEVEL SECURITY` isolated history.

### Platform at a Glance

| Dimension | Specification |
|---|---|
| **Deployment Footprint** | 4-container Docker Compose stack (`web`, `api`, `worker`, `db`) with zero external broker dependency |
| **Forecasting Engine** | 4-model regression zoo (`Linear Regression`, `Ridge`, `Elastic Net`, `LightGBM`) + grouped conformal intervals |
| **Multi-Tenant Isolation** | PostgreSQL 17 `FORCE ROW LEVEL SECURITY` across all **23 tenant tables** (29 tables total) + append-only audit log |
| **API & Type Safety** | **18 FastAPI router modules** under `/api/v1`, auto-exported to typed TypeScript via `openapi-typescript` |
| **Automated Verification** | **153 automated tests** (`149` backend `pytest` + `4` frontend `Vitest`), Ruff lint, strict TypeScript, Vite PWA build |
| **Verified Digital-Twin Impact** | **21–25% reduction** in unserved food (`1,105–1,304 kg` avoided, ₹1.21–1.43 lakh saved, `3.4–3.9 t` CO₂e avoided over 90 days) |

---

## Table of Contents

- [1. System Architecture](#1-system-architecture)
  - [1.1 High-Level Platform and Deployment Architecture](#11-high-level-platform-and-deployment-architecture)
  - [1.2 Machine Learning, Explainability, and MLOps Pipeline](#12-machine-learning-explainability-and-mlops-pipeline)
  - [1.3 End-to-End Daily Operational and Student Feedback Loop](#13-end-to-end-daily-operational-and-student-feedback-loop)
  - [1.4 Surplus Rescue and Food-Safety State Machine](#14-surplus-rescue-and-food-safety-state-machine)
  - [1.5 Multi-Tenant Security and PostgreSQL 17 FORCE RLS Isolation](#15-multi-tenant-security-and-postgresql-17-force-rls-isolation)
  - [1.6 Relational Data Domains and Async Job Topology](#16-relational-data-domains-and-async-job-topology)
- [2. Core Capabilities](#2-core-capabilities)
- [3. Machine Learning and Forecasting Methodology](#3-machine-learning-and-forecasting-methodology)
- [4. Surplus Food Rescue and Safety Engineering](#4-surplus-food-rescue-and-safety-engineering)
- [5. Live Demo Results and Digital Twin](#5-live-demo-results-and-digital-twin)
- [6. Quick Start and Local Development](#6-quick-start-and-local-development)
- [7. API Architecture and Router Reference](#7-api-architecture-and-router-reference)
- [8. Technology Stack and Architectural Decisions](#8-technology-stack-and-architectural-decisions)
- [9. Testing, Linting, and Quality Verification](#9-testing-linting-and-quality-verification)
- [10. Environment Variables and Configuration](#10-environment-variables-and-configuration)
- [11. Repository Layout](#11-repository-layout)
- [12. Software Engineering CCA: Team, Board, and Deliverables](#12-software-engineering-cca-team-board-and-deliverables)
- [13. Verification Status, Roadmap, and Disclaimers](#13-verification-status-roadmap-and-disclaimers)

---

## 1. System Architecture

### 1.1 High-Level Platform and Deployment Architecture

FoodWise runs as a cohesive **4-container Docker Compose stack** (`web`, `api`, `worker`, `db`) without requiring Redis, RabbitMQ, or a separate ML microservice. PostgreSQL 17 handles relational storage, `FORCE ROW LEVEL SECURITY`, `FOR UPDATE SKIP LOCKED` job queues, geospatial extensions (`cube` / `earthdistance`), and `LISTEN/NOTIFY` Server-Sent Events (SSE).

```mermaid
flowchart TB
    subgraph CLIENTS["Client Interfaces (Browser and Mobile PWA)"]
        direction LR
        ORG["Organisation Web App<br/>Plan, What-If, Impact, Models"]
        KIT["Kitchen Mode PWA<br/>Offline IndexedDB + EN/Hindi"]
        STU["Student QR Web Page<br/>Zero-Login Rate, RSVP, Vote"]
        ADM["Engineering Admin Console<br/>MLOps, Jobs, DB & API Telemetry"]
    end

    subgraph EDGE["Reverse Proxy and Static Edge (Port 8080)"]
        NGX["Nginx 1.27 Alpine<br/>Immutable SPA Assets, /api/ Proxy, Unbuffered SSE"]
    end

    subgraph APP["Application and Background Tier (Python 3.12)"]
        direction LR
        API["FastAPI API Server<br/>18 Routers, HS256 JWT, Argon2id, SSE"]
        WRK["Background Worker & Scheduler<br/>SKIP LOCKED Queue, 10 Job Handlers"]
        DOM["Shared Domain & ML Engine<br/>Newsvendor, Safety Gate, 4-Model Zoo,<br/>Conformal Intervals, Feature Importance"]
        API --- DOM
        WRK --- DOM
    end

    subgraph DATA["Data and Artifact Persistence"]
        direction LR
        PG[("PostgreSQL 17<br/>23 FORCE RLS Tables + 6 Global Tables<br/>Audit Trigger, SKIP LOCKED, LISTEN/NOTIFY")]
        VOL[("Shared Volume /data/storage<br/>Versioned .joblib Models & 480px Dish JPEGs")]
    end

    subgraph EXT["External Keyless Services (Multi-Mirror & Graceful Fallback)"]
        direction LR
        OSM["OpenStreetMap Overpass<br/>3-Mirror Failover: .fr -> .de -> mail.ru"]
        WIKI["Wikipedia / Wikimedia Commons<br/>Free-License Dish Photography"]
        METEO["Open-Meteo API<br/>Daily Temperature & Rain Forecast"]
    end

    ORG --> NGX
    KIT --> NGX
    STU --> NGX
    ADM --> NGX

    NGX -->|"REST /api/v1 + SSE"| API
    API -->|"tenant_session (RLS)"| PG
    PG -.->|"LISTEN/NOTIFY Stream"| API
    WRK -->|"Claim Jobs & Heartbeat"| PG
    DOM -->|"Read/Write Artifacts"| VOL
    API -->|"Cached 1 km Cell Lookup"| OSM
    WRK -->|"Auto-Fetch & Verify Photos"| WIKI
    WRK -->|"Warm Places Cache"| OSM
    WRK -->|"Daily Weather Sync"| METEO

    style CLIENTS fill:#F0F9FF,stroke:#0284C7,stroke-width:1.5px,color:#0C4A6E
    style EDGE fill:#FFFBEB,stroke:#D97706,stroke-width:1.5px,color:#78350F
    style APP fill:#F0FDF4,stroke:#16A34A,stroke-width:1.5px,color:#14532D
    style DATA fill:#EEF2FF,stroke:#4F46E5,stroke-width:1.5px,color:#312E81
    style EXT fill:#FFF1F2,stroke:#E11D48,stroke-width:1.5px,color:#881337

    classDef client fill:#BAE6FD,stroke:#0284C7,stroke-width:2px,color:#0C4A6E
    classDef edge fill:#FDE68A,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef app fill:#BBF7D0,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef core fill:#DDD6FE,stroke:#7C3AED,stroke-width:2px,color:#4C1D95
    classDef data fill:#C7D2FE,stroke:#4338CA,stroke-width:2px,color:#1E1B4B
    classDef ext fill:#FECDD3,stroke:#E11D48,stroke-width:2px,color:#881337

    class ORG,KIT,STU,ADM client
    class NGX edge
    class API,WRK app
    class DOM core
    class PG,VOL data
    class OSM,WIKI,METEO ext
```

---

### 1.2 Machine Learning, Explainability, and MLOps Pipeline

Every canteen trains **exclusively on its own historical data** through a single shared feature builder (`ml/features.py`) that guarantees zero train/serve skew. Models compete across **walk-forward expanding time folds** using **`R²`**, **`RMSE`**, **`MAE`**, and **`MSE`**, produce calibrated 11-quantile distributions via grouped conformal prediction, expose **global feature importance** and **per-dish counterfactual drivers**, and advance through strict promotion gates and a 7-day silent shadow trial.

```mermaid
flowchart LR
    subgraph IN["1. Leakage-Free Feature Engineering"]
        direction TB
        SRC["Service Logs + Weather + Calendar<br/>+ Student RSVPs + Feedback"]
        IMP["Right-Censored Imputation<br/>Sold-Out Rows Imputed & 0.5x Weighted"]
        FEAT["As-Of Feature Matrix (7 Signal Groups)<br/>Lags, Ratios, Meal Interactions, 150d Half-Life"]
        SRC --> IMP --> FEAT
    end

    subgraph CV["2. Walk-Forward 4-Model Zoo"]
        direction TB
        FOLDS["Expanding Time-Ordered Folds<br/>assert_time_ordered Leakage Guard"]
        LR["Linear Regression<br/>OLS on log(demand / level)"]
        RG["Ridge Regression<br/>L2 Regularized (alpha=3.0)"]
        EN["Elastic Net<br/>L1+L2 Sparse (alpha=0.002)"]
        LGB["LightGBM<br/>350 Trees, Level-Weighted"]
        FOLDS --> LR & RG & EN & LGB
    end

    subgraph EVAL["3. Scoring, Calibration & Explainability"]
        direction TB
        MET["Out-of-Fold Regression Metrics<br/>R2 Score | RMSE | MAE | MSE"]
        CONF["Grouped Conformal Calibrator<br/>11 Quantiles P05..P95 + Newsvendor CR"]
        IMPX["Interpretability Layer<br/>Global Feature Importance + Counterfactuals"]
        GATES["Promotion Gates<br/>Beats RMSE, 80% Coverage, Bias <=5%, Lower Cost"]
        MET --> CONF --> IMPX --> GATES
    end

    subgraph REG["4. Champion / Shadow Lifecycle"]
        direction TB
        CHAMP["Champion Model<br/>Serves Tomorrow's Prep Plans"]
        CHALL["Challenger Model<br/>7-Day Silent Shadow Evaluation"]
        MON["Live 28-Day MLOps Monitor<br/>Live R2/RMSE/MAE/MSE, Page-Hinkley, PSI Drift"]
        CHALL -->|"Wins 7d Live RMSE"| CHAMP
        CHAMP --> MON
    end

    FEAT --> FOLDS
    LR & RG & EN & LGB --> MET
    GATES -->|"First Passing Model"| CHAMP
    GATES -->|"Beats Active Champion"| CHALL
    MON -.->|"Drift, Degraded, or Weekly"| FOLDS

    style IN fill:#F0F9FF,stroke:#0284C7,stroke-width:1.5px,color:#0C4A6E
    style CV fill:#FFFBEB,stroke:#D97706,stroke-width:1.5px,color:#78350F
    style EVAL fill:#F5F3FF,stroke:#7C3AED,stroke-width:1.5px,color:#4C1D95
    style REG fill:#F0FDF4,stroke:#16A34A,stroke-width:1.5px,color:#14532D

    classDef ingest fill:#BAE6FD,stroke:#0284C7,stroke-width:2px,color:#0C4A6E
    classDef model fill:#FDE68A,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef eval fill:#DDD6FE,stroke:#7C3AED,stroke-width:2px,color:#4C1D95
    classDef live fill:#BBF7D0,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef shadow fill:#FBCFE8,stroke:#DB2777,stroke-width:2px,color:#831843
    classDef mon fill:#FED7AA,stroke:#EA580C,stroke-width:2px,color:#7C2D12

    class SRC,IMP,FEAT ingest
    class FOLDS,LR,RG,EN,LGB model
    class MET,CONF,IMPX,GATES eval
    class CHAMP live
    class CHALL shadow
    class MON mon
```

---

### 1.3 End-to-End Daily Operational and Student Feedback Loop

```mermaid
sequenceDiagram
    autonumber
    actor Mgr as Mess Manager
    actor Cook as Kitchen Staff (PWA)
    actor Stu as Students (Mobile QR)
    participant API as FastAPI + ML Engine
    participant DB as PostgreSQL 17

    rect rgba(79, 70, 229, 0.12)
        Note over Mgr,DB: Phase 1 — Evening Planning Cutoff (21:30 Local Time)
        API->>DB: Load scheduled menu, Open-Meteo weather, calendar events & student RSVPs
        API->>API: Run Champion Model -> 11 Quantiles + Newsvendor Qty + Counterfactual Drivers
        API->>DB: Store proposed prep plan & shadow challenger forecasts
        Mgr->>API: Review dish demand ranges, explore What-Ifs & approve or override with reason
        API->>DB: Commit decisions, trigger forecast.generated webhook & append audit log
    end

    rect rgba(22, 163, 74, 0.12)
        Note over Cook,DB: Phase 2 — Next-Day Kitchen Service & Live Intraday Depletion
        Cook->>API: Open phone-first Kitchen Sheet (English / Hindi)
        Cook->>API: Start Live Service & log remaining stock checkpoints
        API-->>Cook: Curve projection F(t) = 1 - (1 - t)^k -> batch-cook or early-surplus alert
        Cook->>API: Sync cooked, unserved & plate waste (offline IndexedDB queue -> idempotent upsert)
        API->>DB: Save service logs, attach quality flags & evaluate surplus trigger threshold
    end

    rect rgba(234, 88, 12, 0.12)
        Note over Stu,DB: Phase 3 — Student QR Feedback, RSVP & Menu Voting Loop
        Stu->>API: Scan QR (/s/token) -> rate dishes, leave Hinglish comment, RSVP tomorrow, vote special
        API->>API: Redact PII (phones/emails), run Hinglish sentiment & aspect extraction, score spam
        API->>DB: Store anonymized feedback (k >= 5 floor enforced on reads; 90-day raw text auto-purge)
    end
```

---

### 1.4 Surplus Rescue and Food-Safety State Machine

```mermaid
stateDiagram-v2
    classDef detect fill:#BAE6FD,stroke:#0284C7,stroke-width:2px,color:#0C4A6E
    classDef openPeople fill:#BBF7D0,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef openDivert fill:#FDE68A,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef arranged fill:#DDD6FE,stroke:#7C3AED,stroke-width:2px,color:#4C1D95
    classDef terminal fill:#E2E8F0,stroke:#475569,stroke-width:2px,color:#1E293B
    classDef rejected fill:#FECDD3,stroke:#E11D48,stroke-width:2px,color:#881337

    state "open (People Route)" as open_people
    state "open (Divert Route)" as open_divert

    [*] --> detected : Kitchen log trigger or manual surplus report

    detected --> rejected : Below min portions, kg, or historical P95 threshold
    detected --> open_people : Within food-safety window and >= 45 min remaining
    detected --> open_divert : Past human-safe window or unsafe storage state

    open_people --> open_divert : Holding window expires (surplus_expiry worker job)
    open_people --> arranged : Confirm NGO via OSM + Call/WhatsApp (FOR UPDATE row lock)
    open_divert --> arranged : Confirm Gaushala, Animal Shelter, or Compost site

    arranged --> closed : Weighed handover recorded (kg, meals, INR, CO2e impact)
    open_people --> cancelled : Cancelled by kitchen staff
    open_divert --> cancelled : Cancelled by kitchen staff
    arranged --> cancelled : Agreed pickup fell through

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

### 1.5 Multi-Tenant Security and PostgreSQL 17 FORCE RLS Isolation

Every tenant-owned request fails closed at the database engine itself. Even if an application query omitted a `WHERE tenant_id = ...` filter, PostgreSQL 17 `FORCE ROW LEVEL SECURITY` (connected as the non-superuser `foodwise` role) blocks cross-tenant row visibility.

```mermaid
flowchart LR
    subgraph EDGE_SEC["HTTP Defense Layer"]
        REQ["Incoming Request<br/>Bearer HS256 JWT + X-Foodwise-CSRF"]
        MW["FastAPI Middleware<br/>12 MB Cap, Security Headers,<br/>Request ID, Prometheus Metrics"]
        REQ --> MW
    end

    subgraph AUTH_GATE["Identity & Scope Verification"]
        AUTH{"Verify JWT, Role<br/>& Portal Isolation"}
        LOCK["Argon2id + Rotating Refresh<br/>Token Reuse Detection &<br/>5-Failure Brute-Force Lockout"]
        ORG_CTX["Organisation Principal<br/>role = organization<br/>tenant_id = UUID"]
        ADM_CTX["Admin Principal<br/>role = admin<br/>tenant_id = NULL"]
        AUTH --- LOCK
        AUTH -->|"Org Token"| ORG_CTX
        AUTH -->|"Admin Token"| ADM_CTX
    end

    subgraph DB_SEC["Database Enforcement (Non-Superuser Role)"]
        SESS["tenant_session(tid)<br/>SET LOCAL app.tenant_id = :tid"]
        SYS["system_session()<br/>SET LOCAL app.bypass_rls = 'on'<br/>Fleet Aggregates Only"]
        RLS[("PostgreSQL 17 FORCE RLS<br/>23 Tenant Tables Strictly Isolated<br/>+ Append-Only audit_logs Trigger")]
    end

    MW --> AUTH
    ORG_CTX --> SESS --> RLS
    ADM_CTX --> SYS --> RLS

    style EDGE_SEC fill:#FFFBEB,stroke:#D97706,stroke-width:1.5px,color:#78350F
    style AUTH_GATE fill:#F5F3FF,stroke:#7C3AED,stroke-width:1.5px,color:#4C1D95
    style DB_SEC fill:#EEF2FF,stroke:#4338CA,stroke-width:1.5px,color:#1E1B4B

    classDef req fill:#FDE68A,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef gate fill:#DDD6FE,stroke:#7C3AED,stroke-width:2px,color:#4C1D95
    classDef org fill:#BBF7D0,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef adm fill:#FECDD3,stroke:#E11D48,stroke-width:2px,color:#881337
    classDef db fill:#C7D2FE,stroke:#4338CA,stroke-width:2px,color:#1E1B4B

    class REQ,MW req
    class AUTH,LOCK gate
    class ORG_CTX,SESS org
    class ADM_CTX,SYS adm
    class RLS db
```

---

### 1.6 Relational Data Domains and Async Job Topology

All 29 PostgreSQL tables, scheduled background tasks, and real-time event streams run inside one unified database topology with idempotent deduplication keys and stale-lock recovery.

```mermaid
flowchart LR
    subgraph RLS_DOM["23 Tenant-Isolated Tables (FORCE RLS)"]
        direction TB
        T1["Tenancy & Catalog<br/>users, campuses, canteens, dishes,<br/>menu_entries, calendar_days, weather_days"]
        T2["Operations & Imports<br/>service_logs, live_sessions, import_jobs"]
        T3["ML & Planning<br/>model_versions, forecasts"]
        T4["Student Engagement<br/>feedback, votes, rsvps"]
        T5["Surplus Rescue<br/>surplus_incidents, incident_events, donations"]
        T6["Plumbing & Audit<br/>jobs, audit_logs, outbox_messages,<br/>webhooks, webhook_deliveries"]
    end

    subgraph GLOB["6 Global Platform Tables"]
        direction TB
        G1["tenants & refresh_tokens"]
        G2["place_cache (1 km OSM Cells)"]
        G3["service_checks, worker_heartbeats, web_vitals"]
    end

    subgraph WORKERS["PostgreSQL SKIP LOCKED Worker Pool"]
        direction TB
        SCHED["Scheduler Tick (Every 30s)<br/>Deduplicated per Canteen/Day"]
        J_ML["ML Jobs<br/>train_canteen, generate_forecasts,<br/>monitor_canteen"]
        J_OPS["Rescue & Media Jobs<br/>surplus_expiry, warm_places,<br/>find_dish_image, verify_pictures"]
        J_SYS["Maintenance Jobs<br/>deliver_webhook, purge_feedback_text,<br/>demo_tick"]
        SCHED --> J_ML & J_OPS & J_SYS
    end

    SSE["LISTEN / NOTIFY Broadcaster<br/>Live Incident SSE Stream"]

    T6 -->|"FOR UPDATE SKIP LOCKED"| SCHED
    J_ML <--> T3
    J_ML --> T2
    J_OPS <--> T5
    J_OPS <--> G2
    J_OPS <--> T1
    J_SYS --> T4
    J_SYS --> G3
    T5 -.->|"pg_notify"| SSE

    style RLS_DOM fill:#EEF2FF,stroke:#4338CA,stroke-width:1.5px,color:#1E1B4B
    style GLOB fill:#F0F9FF,stroke:#0284C7,stroke-width:1.5px,color:#0C4A6E
    style WORKERS fill:#F0FDF4,stroke:#16A34A,stroke-width:1.5px,color:#14532D

    classDef tnode fill:#C7D2FE,stroke:#4338CA,stroke-width:2px,color:#1E1B4B
    classDef gnode fill:#BAE6FD,stroke:#0284C7,stroke-width:2px,color:#0C4A6E
    classDef wnode fill:#BBF7D0,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef sse fill:#FDE68A,stroke:#D97706,stroke-width:2px,color:#78350F

    class T1,T2,T3,T4,T5,T6 tnode
    class G1,G2,G3 gnode
    class SCHED,J_ML,J_OPS,J_SYS wnode
    class SSE sse
```

---

## 2. Core Capabilities

| Domain | Implemented Capabilities |
|---|---|
| **Dual Account Separation** | Single shared organisation sign-in (`/login`) for mess managers and cooks; dedicated `/admin/login` console for FoodWise platform engineers. Enforces strict portal isolation, Argon2id password hashing (RFC 9106 defaults), 15-minute HS256 access tokens, 14-day rotating refresh cookies with reuse revocation, CSRF headers, and 5-failure brute-force lockout. |
| **Tomorrow's Prep Plan** | Per dish and meal: 11-quantile demand curve (`P05`–`P95`), Newsvendor cost-optimal prep quantity, plain-language counterfactual drivers (*Rain forecast*, *Exam week*, *RSVPs*, *Recent rating*), one-click bulk approval, or per-dish override with reason tracking and expected waste/shortage preview. |
| **4-Model Forecasting Zoo** | Exclusively trains, cross-validates, and compares **Linear Regression**, **Ridge Regression**, **Elastic Net**, and **LightGBM** per canteen on walk-forward expanding time folds with strict no-leakage guards. |
| **Feature Importance & Explainability** | Extracts model-native global feature importance—signed standardized coefficients (`|beta|`, directional positive/negative impact) for linear models and total split gain (with split-count fallback) for LightGBM—visualized interactively at both individual-feature and 7-signal-group granularity via `FeatureImportanceChart`. |
| **Regression Metrics & Conformal Calibration** | Evaluates every candidate, fold, meal slice, and rolling 28-day live window on **`R²`**, **`RMSE`**, **`MAE`**, and **`MSE`**. Calibrates prediction intervals out-of-sample with grouped conformal prediction across meals and special calendar days. |
| **Champion / Challenger MLOps** | Promotion gates enforce beating champion `RMSE`, 80% interval coverage (`±5 pp`), bias (`±5%`), and lower simulated cost. New winners shadow the champion silently for **7 live days** before promotion; continuous monitoring tracks live error shifts (`Page-Hinkley`), input footfall drift (`PSI`), shortage rates, automated retraining, and one-click rollback. |
| **Censored Demand Handling** | Treats sold-out servings as right-censored lower bounds, imputes uncensored demand for training, excludes sold-out rows from accuracy metrics, and applies `0.5x` training weights alongside a 150-day exponential recency half-life to prevent shortage spirals. |
| **What-If Scenario Simulator** | Interactive pre-lock planning tool allowing managers to adjust expected headcount (`%`), rain probability, and campus calendar events to preview real-time forecast shifts across the menu. |
| **Offline-First Kitchen Mode PWA** | Phone-first kitchen logging in **English and Hindi** with numeric steppers, IndexedDB offline queue (`idb-keyval`), background sync, idempotent natural-key upserts `(tenant, canteen, date, meal, dish)`, and automatic outlier/unit-mismatch quality flags. |
| **Live Intraday Depletion Tracker** | Fits live remaining-stock checkpoints to $F(t) = 1 - (1 - t)^k$ to project end-of-service leftovers, trigger batch-cooking run-out warnings, and raise early surplus-rescue alerts mid-service. |
| **Bring-Your-Own-Data Importer** | CSV and XLSX historical log uploader with fuzzy column and dish matching, automated data-quality scoring report, dry-run validation preview, and atomic transactional commit. |
| **Student QR Feedback Loop** | Lazy-loaded, zero-login mobile page (`/s/<token>`) for one-tap dish ratings, aspect chips, multilingual/Hinglish comments (regex PII scrubbing, spam weighting, and 90-day raw text auto-purge), next-day meal RSVPs, and weekly special votes. Scores stay hidden below a $k = 5$ anonymity floor. |
| **Safety-Gated Surplus Rescue** | Configurable portion/kg/P95 threshold, FSSAI-aligned holding-window check, 3-mirror OpenStreetMap Overpass discovery (ranked by distance, category, phone availability, opening hours, and past handover reliability), one-tap Call/WhatsApp/Directions, `SELECT ... FOR UPDATE` atomic portion locks, weighed handovers, and real-time SSE updates. |
| **Automated Dish Photography** | Fetches lead Wikipedia or Wikimedia Commons photos filtered to free licences (CC0, CC-BY, Public Domain, GFDL, FAL) with attribution credit; re-encodes as `480 x 480` square JPEGs with all EXIF/GPS metadata stripped and a 60M-pixel decompression-bomb guard. Supports custom kitchen uploads and candidate switching. |
| **Impact and Sustainability Reports** | Day-level bootstrap 90% confidence interval comparing FoodWise-guided vs hand-planned waste alongside sell-out rates; quantifies kg avoided, ₹ saved, kg CO₂e avoided, and meals rescued with one-click **PDF report** (`fpdf2`) and **CSV export**. |
| **Engineering Admin Console** | Fleet-wide model health table, daily live `RMSE` chart (`MAE`/`MSE` tooltips), version drill-down modal with `FeatureImportanceChart`, API RPS/latency/5xx telemetry, `SKIP LOCKED` job queue and dead-letter inspector, worker heartbeats, PostgreSQL size/connections/cache-hit metrics, external API health, Core Web Vitals (`LCP`, `INP`, `CLS`, `FCP`, `TTFB`), and auth security events. |

---

## 3. Machine Learning and Forecasting Methodology

### 3.1 Focused 4-Model Zoo

All four models (`backend/foodwise/ml/zoo.py`) predict demand relative to each dish's own recent level (`base_level`: same-weekday mean once observed at least twice, otherwise the rolling 4-serving mean `dish_mean4`). This makes every model scale-free across plates, kilograms, and pieces and lets linear models learn multiplicative percentage effects directly:

| Algorithm | Key | Family | Formulation & Hyperparameters | Importance Method |
|---|---|---|---|---|
| **Linear Regression** | `linear_regression` | Linear | OLS on $\log(1 + y) - \log(1 + \text{base})$ over standardized features | Standardized `\|beta\|` (directional) |
| **Ridge Regression** | `ridge` | Linear ($L_2$) | $L_2$-regularized log-ratio regression (`alpha = 3.0`) for correlated lag/footfall signals | Standardized `\|beta\|` (directional) |
| **Elastic Net** | `elastic_net` | Linear ($L_1 + L_2$) | Sparse regularized log-ratio model (`alpha = 0.002`, `l1_ratio = 0.5`) excelling on structured campus seasonality | Standardized `\|beta\|` (directional) |
| **LightGBM** | `lightgbm` | Gradient Boosting | 350 trees, `lr = 0.04`, `num_leaves = 24`, `subsample = 0.85`, `colsample_bytree = 0.8`, weighted by `recency * base_level` | Total split `gain` (`split` fallback) |

### 3.2 As-Of Feature Groups and Global Feature Importance

The shared `design_matrix` builds 50+ leakage-free as-of features organized into **7 plain-language signal groups**, plus meal-specific context interactions (`rain_prob|meal`, `is_exam|meal`, `is_weekend|meal`, `event_size|meal`, `is_holiday|meal`) because the same weather or event can empty lunch while filling evening snacks:

| Signal Group | Key Features |
|---|---|
| **Calendar and Events** | Day of week, weekend, month, month-end, week of term, exam week, holiday, vacation break, campus fest, event attendance, reported disruptions |
| **Weather** | Daily temperature (°C), rain probability, rainy-day indicator ($\ge 60\%$), meal-specific rain interactions |
| **Footfall** | Expected diners, lag-1 and lag-7 footfall, 7-day / 28-day / same-weekday averages, log footfall, short-vs-long trend ratios |
| **Student RSVPs** | Eating rate, skip rate, known RSVP count, RSVP-to-28-day-footfall ratio |
| **Dish History** | Previous serving demand, lag-7 demand, 4-serving mean, exponentially weighted demand, dish share of footfall, same-weekday mean, days since last served, ratio features |
| **Menu and Dish Attributes** | Number of dishes on meal menu, competing same-course dishes, non-veg/egg indicator, infrequent/special dish flag, categorical meal/course/diet indicators |
| **Student Feedback** | Exponentially decayed Bayesian dish score (21-day half-life, pseudo-count 5), 4-week rating trend, small-portion complaint rate, feedback count |

Both `/api/v1/models/{id}` and `/api/v1/ops/models/{id}` expose ranked `feature_importance` arrays and `feature_importance_method`, rendered interactively in `web/src/ui/FeatureImportanceChart.tsx` with individual-feature bars, aggregated signal-group bars, directional `(+)`/`(-)` coloring for linear champions, and an accessible data table toggle.

### 3.3 Readiness Tiers (Cold-Start Progression)

New colleges receive clearly labelled, usable plans from day one rather than empty screens (`backend/foodwise/domain/readiness.py`):

| Tier | Name | Logged History | Unlocked Capability |
|---:|---|---|---|
| **Tier 0** | Learning | `< 14` days | Rule-based prior on days 1–3; initial 4-model training unlocks once 4+ days are logged |
| **Tier 1** | Initial Models | `14–59` days | Full 4-model zoo trained on recent canteen history |
| **Tier 2** | Full Model Selection | `60–179` days | Multi-fold walk-forward expanding-window backtesting and grouped conformal calibration |
| **Tier 3** | Mature | `180+` days | Full semester seasonality, event cycles, and ablated student feedback features |

### 3.4 Regression Metrics, Conformal Calibration, and Newsvendor Optimization

All walk-forward folds, hold-out splits, meal slices, shadow comparisons, and rolling 28-day live monitors are scored on four standard regression metrics (`backend/foodwise/ml/selection.py`):

$$R^2 = 1 - \frac{\sum_{i=1}^{n} (y_i - \hat{y}_i)^2}{\sum_{i=1}^{n} (y_i - \bar{y})^2}, \qquad \text{MSE} = \frac{1}{n} \sum_{i=1}^{n} (y_i - \hat{y}_i)^2, \qquad \text{RMSE} = \sqrt{\text{MSE}}, \qquad \text{MAE} = \frac{1}{n} \sum_{i=1}^{n} |y_i - \hat{y}_i|$$

- **Model Ranking:** Candidates are ranked by lowest out-of-fold **`RMSE`** while displaying `R²`, `MAE`, and `MSE` side by side. Sold-out (right-censored) servings are excluded from error metrics.
- **Grouped Conformal Intervals:** Out-of-fold residuals calibrate an 11-quantile grid `(P05, P10, P20, P30, P40, P50, P60, P70, P80, P90, P95)` stratified by meal and special calendar days, guaranteeing monotone quantiles with out-of-sample coverage checks.
- **Newsvendor Cost-Optimal Prep Quantity:** Rather than cooking the median (`P50`), FoodWise linearly interpolates the calibrated inverse CDF at the canteen's critical ratio:

$$q^* = F^{-1}(CR), \qquad CR = \frac{c_u}{c_u + c_o} = \frac{r}{r + 1}$$

where $r = c_u / c_o$ is the configurable `shortage_to_waste_ratio` (default $r = 5.0 \Rightarrow CR = 0.833$, ~83rd percentile for a hostel mess; $r = 3.5 \Rightarrow CR = 0.778$, ~78th percentile for a walk-in counter canteen).

### 3.5 Counterfactual Drivers and Live MLOps Monitoring

- **Counterfactual Explanations (`ml/explain.py`):** Perturbs each active signal group (weather, exam/holiday/fest calendar, student RSVPs, menu rivalry, feedback) back to neutral and re-scores the exact champion model to compute model-agnostic percentage deltas.
- **Live Monitoring (`ml/monitoring.py`):** Nightly `monitor_canteen` jobs evaluate rolling 28-day `live_r2`, `live_rmse`, `live_mae`, `live_mse`, `live_bias`, `live_coverage80`, **Page-Hinkley** change-point tests on daily log errors, **Population Stability Index (`PSI`)** footfall drift (excluding campus vacations), and observed vs target shortage rate (`1 - CR`). Detecting `drift` or `degraded` performance automatically enqueues a retrain job.

---

## 4. Surplus Food Rescue and Safety Engineering

1. **Threshold Gate:** Automatically triggered from kitchen service logs or manual reports when leftover quantity meets the tenant's configured minimum (defaults: `>= 20` portions or `>= 5.0 kg`, and optionally above the canteen's historical `P95` waste).
2. **Food-Safety Holding-Window Gate (`domain/safety.py`):** Computes per-item `safe_until` timestamps from food category and storage state (`hot_held`, `chilled`, `ambient`). Any batch past its window—or with fewer than **`45 minutes`** remaining (`min_useful_window_min`)—is automatically routed to `divert` (gaushalas, animal shelters, composting/biogas) rather than human consumption. A scheduled `surplus_expiry` job automatically flips open `people` incidents to `divert` if their window elapses before pickup.
3. **Privacy-Preserving OpenStreetMap Overpass Discovery (`services/places.py`):** Rounds lookup coordinates to `~1 km` cells (`0.01°`) before caching or querying Overpass so exact canteen or device GPS is never stored in `place_cache`. Queries fail over automatically across three mirrors (`overpass.openstreetmap.fr` -> `overpass-api.de` -> `maps.mail.ru/osm/tools/overpass`) with a 5-second connect / 15-second total timeout, 3-day cache TTL (6 hours for empty areas), wider-radius reuse, and stale-cache fallback if upstream is down.
4. **Concurrency-Safe Allocation:** Recording a donation acquires a PostgreSQL `SELECT ... FOR UPDATE` row lock on `surplus_incidents`, preventing two staff members from over-allocating the same leftover portions (`409 Conflict` on race) while pushing instant updates over `LISTEN/NOTIFY` SSE.

<details>
<summary><strong>Default Configurable Food-Safety Holding Windows (Hours from Cooking)</strong></summary>

<br/>

These defaults in [`backend/foodwise/domain/settings.py`](backend/foodwise/domain/settings.py) are conservative starting placeholders (`handling_buffer_min = 20`, `min_useful_window_min = 45`) and must be reviewed and signed off by each college's food-safety officer (`safety.reviewed = true`) prior to live human donations:

| Food Category | Hot Held (`hot_held`) | Chilled (`chilled`) | Ambient (`ambient`) |
|---|---:|---:|---:|
| `cooked_rice` | 4 h | 24 h | 2 h |
| `curry_gravy` | 4 h | 24 h | 2 h |
| `dal` | 4 h | 24 h | 2 h |
| `bread` | 6 h | 24 h | 6 h |
| `fried_snack` | 4 h | 12 h | 4 h |
| `dessert_dairy` | 2 h | 12 h | 2 h |
| `salad_raw` | 0 h (disallowed) | 6 h | 2 h |
| `beverage` | 3 h | 12 h | 2 h |

</details>

---

## 5. Live Demo Results and Digital Twin

`foodwise seed` constructs **Sahyadri Institute of Technology** as a live **digital twin** alongside **Riverside College of Commerce** (a 10-day cold-start onboarding college). True demand is synthesized from a Pune academic calendar (semesters, mid/end-semester exams, vacations, public holidays, cultural fest, placement drives), weather, dish quality, and menu competition. Eight months are cooked with manual kitchen buffers; FoodWise then trains its champion model and simulates three weeks of FoodWise-guided cooking against true demand so every accuracy and sustainability figure comes genuinely from the running system.

### Verified Seeded Demo Metrics (4-Model Pipeline)

| College / Canteen | Champion Model | Backtest `R²` | Backtest `RMSE` | Backtest `MAE` | Backtest `MSE` | Live 28d `R²` | Live 28d `RMSE` |
|---|---|---:|---:|---:|---:|---:|---:|
| **Sahyadri — North Mess** | `Elastic Net v2` (won 7d shadow) | **0.984** | 89.05 | 49.42 | 7,930.51 | **0.986** | 84.85 |
| **Sahyadri — Central Canteen** | `Elastic Net v1` (`v3` in shadow) | **0.957** | 17.22 | 12.04 | 296.37 | **0.974** | 14.20 |
| **Riverside — Riverside Canteen** | `LightGBM v1` (10-day cold start) | **0.290** | 37.67 | 28.25 | 1,418.75 | -- | -- |

- **Sahyadri 90-Day Verified Impact:** **21–25% reduction** in unserved food (`1,105–1,304 kg` avoided before cooking), **₹1.21–1.43 lakh** ingredient cost saved, **3.4–3.9 tonnes CO₂e** avoided, and **268 kg / 669 meals** rescued across 9 historical incidents.
- **Continuous Daily Progression:** A scheduled `demo_tick` worker job advances the digital twin daily so menus, weather, student RSVPs, logs, and tomorrow's prep plans remain live.

---

## 6. Quick Start and Local Development

### Prerequisites

- **Docker Desktop** (for PostgreSQL 17 or the full 4-container stack)
- **Python 3.12+** with [uv](https://docs.astral.sh/uv/) (for local host development)
- **Node.js 20+** and `npm` (for local frontend development)

### Option A: Full Stack via Docker Compose (Recommended)

```bash
docker compose up -d --build
```

Wait ~15 seconds for database initialization, Alembic migrations, and initial demo seeding, then open:

| Service | URL |
|---|---|
| **Organisation Web App** | http://localhost:8080 |
| **Engineering Admin Console** | http://localhost:8080/admin/login |
| **Interactive Swagger API Docs** | http://localhost:8080/api/docs |
| **OpenAPI 3 Schema JSON** | http://localhost:8080/api/v1/openapi.json |
| **Readiness Probe** | http://localhost:8080/health/ready |

### Option B: Local Host Development (Hot Reload)

```bash
# 1. Start PostgreSQL 17 container (mapped to host port 5433)
docker compose up -d db

# 2. Install backend dependencies, run migrations, and seed demo colleges
cd backend
uv sync
uv run foodwise migrate
uv run foodwise seed

# 3. Start FastAPI server with reload (Terminal 1)
uv run foodwise api --port 8000 --reload

# 4. Start background worker and scheduler (Terminal 2)
uv run foodwise worker

# 5. Start React 19 + Vite 7 dev server (Terminal 3)
cd ../web
npm install
npm run dev
```

Open http://localhost:5173 (organisation portal) or http://localhost:5173/admin/login (admin console).

### Development Demo Accounts (Password: `foodwise-demo`)

| Portal | Email | Profile |
|---|---|---|
| Organisation (`/login`) | `team@sahyadri.example` | **Sahyadri Institute of Technology** — 8 months history, 2 canteens, 32 dish photos, 46k+ ratings, 9 past rescues |
| Organisation (`/login`) | `team@riverside.example` | **Riverside College of Commerce** — 10-day cold-start onboarding tier, 6 dish photos |
| Admin Console (`/admin/login`) | `admin@foodwise.example` | **FoodWise Engineering** — fleet-wide MLOps, job queue, workers, PostgreSQL & API telemetry |

> [!IMPORTANT]
> Demo accounts and development secrets are strictly blocked in production. `foodwise seed` refuses to execute when `FOODWISE_ENV=production`, `Settings` rejects default or short (`< 32` char) secrets at startup, and the API lifespan refuses to boot if any `is_seed = true` user exists in PostgreSQL.

<details>
<summary><strong>CLI Reference (<code>foodwise</code> Entrypoint)</strong></summary>

<br/>

Run via `uv run foodwise <command>` from `backend/` (or directly inside the `api`/`worker` container):

| Command | Description |
|---|---|
| `foodwise api [--host 127.0.0.1] [--port 8000] [--reload]` | Launch the Uvicorn / FastAPI HTTP server |
| `foodwise worker` | Start the PostgreSQL `SKIP LOCKED` worker loop and 30-second scheduler |
| `foodwise migrate` | Apply all Alembic schema, RLS policy, and audit-trigger migrations (`upgrade head`) |
| `foodwise seed [--reset \| --if-empty]` | Seed the Sahyadri & Riverside demo colleges (development only) |
| `foodwise demo-tick` | Advance seeded digital-twin colleges forward to the current date |
| `foodwise train [--tenant SLUG]` | Train all 4 candidate models immediately across every canteen (or one tenant) |
| `foodwise openapi [PATH]` | Export the FastAPI OpenAPI 3 JSON schema to stdout or a target file |

</details>

---

## 7. API Architecture and Router Reference

All application endpoints live under `/api/v1` (except `/health/*`, `/metrics`, and `/api/docs`) and generate fully typed TypeScript schemas via `openapi-typescript` ([`web/openapi.json`](web/openapi.json) -> [`web/src/api/schema.d.ts`](web/src/api/schema.d.ts)).

| Router Module | Key Endpoints | Responsibility |
|---|---|---|
| `auth.py` | `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me`, `/auth/password`, `/auth/demo` | Argon2id authentication, rotating refresh cookies, CSRF verification, portal isolation, demo sign-in |
| `tenant.py` | `/tenant`, `/tenant/settings`, `/tenant/canteens`, `/tenant/audit` | Organisation profile, cost/safety/threshold configuration, canteen management, append-only audit log |
| `catalog.py` | `/dishes`, `/menu`, `/calendar` | Dish catalogue, weekly meal menu scheduling, campus exams/holidays/fests/disruptions |
| `forecasts.py` | `/forecasts/plan`, `/forecasts/{id}/decide`, `/forecasts/approve-all`, `/forecasts/whatif`, `/forecasts/accuracy`, `/forecasts/disruption` | Tomorrow's prep plans, manager overrides, What-If simulator, `R²`/`RMSE`/`MAE`/`MSE` accuracy & override FVA |
| `models.py` | `/models`, `/models/{id}`, `/models/train`, `/models/{id}/promote`, `/models/rollback`, `/jobs/{id}` | Model registry, 4-model leaderboards, global feature importance, training jobs, manual promotion & rollback |
| `logs.py` | `/logs/sheet`, `/logs/bulk`, `/logs/summary` | Kitchen service sheet, offline-friendly idempotent bulk sync, outlier & unit-mismatch quality flags |
| `live.py` | `/live`, `/live/start`, `/live/{id}/checkpoint` | Intraday remaining-stock tracking, depletion curve projection, early run-out and surplus warnings |
| `imports.py` | `/imports`, `/imports/{id}/preview`, `/imports/{id}/commit` | CSV/XLSX upload, fuzzy column and dish mapping, quality report, dry-run validation & commit |
| `dataset.py` | `/dataset/summary`, `/dataset/rows` | Historical training dataset explorer and feature readiness inspection |
| `feedback.py` & `public.py` | `/feedback/summary`, `/feedback/qr`, `/public/s/{token}` | Aggregated feedback analytics ($k \ge 5$), signed QR tokens, zero-login mobile rating, RSVP & menu voting |
| `incidents.py` & `places.py` | `/incidents`, `/incidents/{id}/donations`, `/incidents/{id}/handover`, `/incidents/stream`, `/places/nearby` | Surplus rescue workflow, 3-mirror OSM Overpass discovery, atomic `FOR UPDATE` claims, live SSE stream |
| `media.py` | `/media/dishes/{id}`, `/dishes/{id}/image/*` | Cached 480px Wikimedia/uploaded dish JPEGs, candidate picker, EXIF-stripped kitchen uploads |
| `impact.py` | `/impact/summary`, `/reports/impact.pdf`, `/reports/logs.csv` | Bootstrap waste reduction intervals, CO₂e/₹/meals impact metrics, downloadable PDF & CSV reports |
| `webhooks.py` | `/webhooks`, `/webhooks/{id}/test` | HMAC-SHA256 signed event webhooks (`forecast.generated`, `model.promoted`, etc.) |
| `ops.py` & `health.py` | `/ops/overview`, `/ops/models`, `/ops/jobs`, `/ops/system`, `/ops/people`, `/health/live`, `/health/ready`, `/metrics` | Engineering admin fleet console, Real User Monitoring (Web Vitals), Prometheus exposition, container probes |

---

## 8. Technology Stack and Architectural Decisions

| Layer | Technologies |
|---|---|
| **Frontend (SPA + PWA)** | React 19, Vite 7, TypeScript 5.9, Tailwind CSS 4, TanStack Query 5, React Router 7, Recharts 3, Leaflet / React-Leaflet, `vite-plugin-pwa`, `idb-keyval`, `openapi-fetch`, `web-vitals`, `qrcode.react`, `lucide-react` |
| **Backend and Worker** | Python 3.12+, FastAPI, Uvicorn, SQLAlchemy 2, Alembic, Pydantic 2, `pydantic-settings`, `argon2-cffi`, PyJWT, `httpx`, `fpdf2`, Pillow, `openpyxl`, `prometheus-client` |
| **Machine Learning** | `scikit-learn` (Linear Regression, Ridge, Elastic Net), `LightGBM`, `pandas`, `numpy`, `scipy`, `joblib` |
| **Database and Messaging** | PostgreSQL 17 (`FORCE ROW LEVEL SECURITY`, `FOR UPDATE SKIP LOCKED` job queue, `LISTEN/NOTIFY` SSE, `cube`/`earthdistance` geospatial extensions, append-only `audit_logs` trigger) |
| **Edge and Containers** | Multi-stage Dockerfiles ([`infra/backend.Dockerfile`](infra/backend.Dockerfile), [`infra/web.Dockerfile`](infra/web.Dockerfile)), Nginx 1.27 Alpine reverse proxy ([`infra/nginx.conf`](infra/nginx.conf)), Docker Compose |

### Key Architectural Evolutions

| Original Concept | As Built | Engineering Rationale |
|---|---|---|
| Node API + separate Python ML service | Unified Python FastAPI + Worker runtime | Sharing one `ml/features.py` builder between training and online serving eliminates train/serve feature skew |
| Document DB (MongoDB) | PostgreSQL 17 | Relational integrity, database-enforced `FORCE RLS`, transactional `FOR UPDATE` donation claims, and geospatial extensions |
| Redis + BullMQ | PostgreSQL `FOR UPDATE SKIP LOCKED` queue | Eliminates an extra stateful service while providing retries, backoff, deduplication, heartbeats, and dead-letter inspection |
| Post-hoc SHAP | Global feature importance + counterfactual perturbations | Model-native importance (`\|beta\|` / split gain) plus counterfactuals yield both global transparency and kitchen-readable per-dish `%` deltas |
| External MAPIE library | Custom grouped conformal calibration | Calibrates intervals across meals and special calendar days with zero extra dependency overhead |
| 3 quantiles (`P10`/`P50`/`P90`) | Full 11-quantile grid (`P05`–`P95`) | Enables accurate Newsvendor inverse-CDF lookup at any custom service level |
| Separate student mobile app | Lazy-loaded public route (`/s/<token>`) | Single deployment; students download only a lightweight mobile bundle with zero app install or login |
| Pre-registered NGO partner portal | Live 3-mirror OpenStreetMap Overpass discovery | Zero onboarding friction for local shelters and langars; historical handovers automatically boost local ranking |
| 7-model zoo + WAPE + baselines | Focused 4-model zoo + `R²`, `RMSE`, `MAE`, `MSE` | Cleaner, faster regression evaluation grounded in standard academic and production error metrics |

---

## 9. Testing, Linting, and Quality Verification

```bash
# 1. Backend linter (Ruff)
cd backend && uv run ruff check .

# 2. Full backend test suite (149 tests — uses foodwise_test in Docker Postgres)
docker compose up -d db
cd backend && uv run pytest

# 3. Frontend unit tests (Vitest — 4 tests)
cd web && npm test

# 4. Regenerate OpenAPI schema and TypeScript API client types (after backend schema edits)
cd backend && uv run foodwise openapi ../web/openapi.json
cd ../web && npm run api:types

# 5. Frontend TypeScript strict check and production PWA build
cd web && npm run typecheck && npm run build
```

### Automated Test Suite Breakdown (153 Tests Total)

- **Backend Domain Rules (`test_domain.py`):** Newsvendor critical ratio and quantile interpolation, FSSAI-aligned safety holding windows, OSM place classification, opening-hours parsing, multi-factor ranking, dish-photo matching, CSV data-quality flags, and Hinglish NLP / PII redaction.
- **Machine Learning Guarantees (`test_ml.py`):** Exact `R²`/`MSE`/`MAE`/`RMSE` verification, future-row leakage perturbation guard, strictly ordered expanding folds, conformal coverage calibration, 4-model zoo integrity, global feature importance extraction across all 4 models, feature metadata completeness, and golden-dataset accuracy tests.
- **Multi-Tenant Security, Concurrency, and Flows (`test_isolation_and_auth.py`, `test_flows.py`, `test_dataset.py`, [`test_bug_regressions.py`](backend/tests/test_bug_regressions.py)):** Cross-tenant `404` and PostgreSQL `FORCE RLS` isolation on every endpoint, org/admin portal separation, refresh-token reuse revocation, brute-force lockout, concurrent `FOR UPDATE` rescue allocation race safety, EXIF stripping on uploads, offline idempotent bulk sync, HMAC webhook signing, and historical bug regressions.
- **Frontend UI Tests (`FeatureImportanceChart.test.tsx`):** Directional linear model legends, signal-group aggregation mode, LightGBM split-gain views, and accessible table toggling.

---

## 10. Environment Variables and Configuration

Configuration is managed via Pydantic Settings (`FOODWISE_*` prefix in [`backend/foodwise/config.py`](backend/foodwise/config.py) and [`.env.example`](.env.example)):

| Variable | Default (Dev / Compose) | Purpose |
|---|---|---|
| `FOODWISE_ENV` | `development` | `development`, `test`, or `production` (blocks demo seeding and dev secrets in production) |
| `FOODWISE_DATABASE_URL` | `postgresql+psycopg://foodwise:foodwise@db:5432/foodwise` | PostgreSQL 17 connection URI (non-superuser role required for RLS enforcement) |
| `FOODWISE_DB_PORT` | `5433` | Host port mapped to PostgreSQL in Docker Compose |
| `FOODWISE_JWT_SECRET` | Dev placeholder | Secret for signing HS256 access/refresh JWTs (must be `>= 32` chars in production) |
| `FOODWISE_LINK_SECRET` | Dev placeholder | Secret for signing Student QR session links (must be `>= 32` chars in production) |
| `FOODWISE_PUBLIC_BASE_URL` | `http://localhost:8080` | Public base URL embedded in QR codes and notifications |
| `FOODWISE_CORS_ORIGINS` | `["http://localhost:8080"]` | JSON array of permitted browser origins |
| `FOODWISE_STORAGE_DIR` | `/data/storage` | Persistent directory for `.joblib` model artifacts and 480px dish JPEGs |
| `FOODWISE_INLINE_WORKER` | `false` | Run the worker thread inside the API process (useful for single-process demos) |
| `FOODWISE_PLACES_PROVIDER` | `overpass` | `overpass` (3-mirror OSM failover) or `none` (air-gapped / offline testing) |
| `FOODWISE_IMAGES_PROVIDER` | `wikimedia` | `wikimedia` (free-license dish photo lookup) or `none` |
| `FOODWISE_WEATHER_PROVIDER` | `open-meteo` | `open-meteo` or `none` |
| `FOODWISE_CONTACT` | `https://github.com/foodwise` | Contact identifier sent in `User-Agent` headers to OpenStreetMap and Wikimedia |
| `FOODWISE_TRAINING_TIME_BUDGET_S` | `240` | Per-run wall-clock budget (seconds) across candidate models during backtesting |
| `FOODWISE_SMTP_HOST` / `_PORT` / `_USER` / `_PASSWORD` | `None` / `587` | Optional SMTP relay for evening prep-plan email digests (stored in `outbox_messages` when unset) |

---

## 11. Repository Layout

```text
FoodWise/
├── backend/
│   ├── foodwise/
│   │   ├── api/            # 18 FastAPI routers (auth, forecasts, models, logs, live, feedback, incidents, places, ops, ...)
│   │   ├── core/           # RLS sessions, Argon2id/JWT security, SKIP LOCKED jobs, LISTEN/NOTIFY SSE, audit, telemetry
│   │   ├── db/             # SQLAlchemy 2 ORM (23 RLS tenant tables + 6 global tables) and session helpers
│   │   ├── domain/         # Pure rules: newsvendor, safety windows, OSM place ranking, readiness, data quality, Hinglish NLP
│   │   ├── ml/             # 4-model zoo, feature engineering, feature importance, conformal calibration, selection, monitoring
│   │   ├── services/       # Surplus rescue engine, 3-mirror Overpass places, Wikimedia dish photos, Open-Meteo, webhooks
│   │   ├── sim/            # Digital twin campus generator, demo seeder, daily demo_tick
│   │   └── cli.py, config.py, main.py, tasks.py, worker.py
│   ├── migrations/         # Alembic schema, PostgreSQL FORCE RLS policies, append-only audit trigger
│   └── tests/              # 149 pytest unit, ML-leakage, security, RLS & integration regression tests
├── web/
│   ├── openapi.json        # Exported FastAPI OpenAPI 3 specification
│   └── src/
│       ├── api/            # Generated TypeScript types (schema.d.ts), fetch client, TanStack Query hooks
│       ├── app/            # Router shell, auth context, navigation layout
│       ├── pages/          # Staff pages + admin/ engineering console + public/StudentSession.tsx
│       ├── ui/             # Design system, DemandShape, FeatureImportanceChart (+ Vitest), DishPhoto, PlaceFinder, MapView
│       └── lib/            # Offline IndexedDB queue, SSE client, formatters, i18n (EN/HI), Core Web Vitals
├── infra/                  # backend.Dockerfile, web.Dockerfile, nginx.conf, postgres/init.sql
├── requirements/           # Stage 1 SRS, stakeholders, functional/non-functional requirements, scope & non-goals
├── planning/               # Stage 3/5 WBS (198 hrs), 9-week Gantt schedule, Kanban CSV & GitHub Projects board evidence
├── diagrams/               # Stage 4 editable diagrams.net (.drawio) models (Process, DFD L0–L2, UML, Architecture)
├── report/                 # Stage 7 modular LaTeX CCA report + compiled FoodWise_CCA_Report.pdf
├── presentation/           # Stage 7 CCA & EVS Review 2 slide decks (.pptx/.pdf) + oral demo script
├── .env.example            # Example environment configuration
└── docker-compose.yml      # Full 4-service deployment stack
```

---

## 12. Software Engineering CCA: Team, Board, and Deliverables

- **Institution & Department:** BMS Institute of Technology and Management — Department of Artificial Intelligence and Machine Learning
- **Course & Assessment:** `BCS501` — Software Engineering and Project Management (CCA Team Activity | **CO1, CO3, CO5** | **UN SDG 9 & SDG 12.3**)
- **Methodology & Timeline:** Agile / Scrum (Sprint 0 + 4 Two-Week Sprints | **9 Weeks**: Oct 5 – Dec 6, 2026 | **198 Planned Person-Hours**)
- **Faculty Mentor:** Prof. Pavan Mulgund, Assistant Professor, Dept. of AI & ML
- **Project Board (GitHub Projects):** [FoodWise SE CCA Board](https://github.com/users/hrdk6/projects/1) — Views: [Kanban Board](https://github.com/users/hrdk6/projects/1/views/1) | [WBS and Schedule Table](https://github.com/users/hrdk6/projects/1/views/2) | [Project Roadmap](https://github.com/users/hrdk6/projects/1/views/3)
- **Repository & Tracking:** [GitHub Repository](https://github.com/hrdk6/FoodWise_hrdk) | [Issues](https://github.com/hrdk6/FoodWise_hrdk/issues) | [Milestones (`M1`–`M5`)](https://github.com/hrdk6/FoodWise_hrdk/milestones)

### Team Members and Assigned Roles

| Team Member | USN | Assigned Role | Primary Engineering & CCA Contributions |
|---|---|---|---|
| **Hardik Santosh Gaonkar** | `1BY24AI050` | Backend/RLS & ML Architecture | Initial SRS/design doc, PostgreSQL 17 `FORCE RLS` & audit trigger, Argon2id/JWT auth, 4-model ML pipeline (`R²`/`RMSE`/`MAE`/`MSE`), feature importance, conformal calibration, surplus rescue engine, Docker stack |
| **Deepak Kumar** | `1TD24AI058` | Frontend Engineering (React PWA) & System Design | React 19 + Vite 7 PWA, offline IndexedDB kitchen queue, balanced DFD Levels 0/1/2, 7 editable `.drawio` models, architecture & deployment design |
| **Aman Km** | `1BY24AI013` | Student QR Loop, QA Testing & Ethical Review | Zero-login Student QR feedback/RSVP loop, Hinglish NLP & PII scrubbing, $k = 5$ anonymity enforcement, automated test verification audit, 10-area ACM/IEEE & OWASP ethical risk register |
| **Prathweesh Vidyadhar Dixit** | `1BY24AI113` | Data Ingestion, Impact Analytics & Documentation | CSV/XLSX ingestion & impact reporting support, 198-hour WBS & 9-week Gantt schedule, GitHub Projects Kanban board & CSV export, Data Dictionary, compiled LaTeX CCA report, presentation decks & oral walkthrough script |

### CCA Deliverables Map

| Directory | CCA Stage | Key Deliverables |
|---|---|---|
| [`requirements/`](requirements/) | Stage 1 | [`SRS_and_Stakeholders.md`](requirements/SRS_and_Stakeholders.md) — Problem statement, 6 stakeholders, scope, non-goals, `FR-01`..`FR-18`, `NFR-01`..`NFR-08` |
| [`planning/`](planning/) | Stages 3 & 5 | [`WBS_and_Schedule.md`](planning/WBS_and_Schedule.md), [`kanban_board.csv`](planning/kanban_board.csv), [`github_project_board_screenshot.png`](planning/github_project_board_screenshot.png), [`BOARD_SETUP.md`](planning/BOARD_SETUP.md) |
| [`diagrams/`](diagrams/) | Stage 4 | 7 editable [diagrams.net](https://app.diagrams.net/) (`.drawio`) models: Agile Process Model, DFD L0/L1/L2, UML Sequence, Rescue State Machine, Layered Architecture |
| [`report/`](report/) | Stages 1–7 | [`FoodWise_CCA_Report.pdf`](report/FoodWise_CCA_Report.pdf) & modular LaTeX source (`FoodWise_CCA_Report.tex`, `sections/`, `figures/`) |
| [`presentation/`](presentation/) | Stage 7 | [`FoodWise_CCA_Presentation.pptx`](presentation/FoodWise_CCA_Presentation.pptx), [`FoodWise_CCA_Presentation.pdf`](presentation/FoodWise_CCA_Presentation.pdf), [`FoodWise_BAIP508_EVS_Review2.pptx`](presentation/FoodWise_BAIP508_EVS_Review2.pptx), [`FoodWise_BAIP508_EVS_Review2.pdf`](presentation/FoodWise_BAIP508_EVS_Review2.pdf), [`oral_demo_script.md`](presentation/oral_demo_script.md) |

---

## 13. Verification Status, Roadmap, and Disclaimers

### Verified in Current Build

- Full 4-container Docker Compose stack (`db`, `api`, `worker`, `web`) built and verified live on `http://localhost:8080`.
- **149** backend `pytest` tests, **4** frontend `Vitest` tests, `ruff check .`, `tsc -b`, and `vite build` verified cleanly, with end-to-end browser verification across Sahyadri, Riverside, Student QR, and the Engineering Admin Console.

### Planned Future Work

- Automated Playwright end-to-end suite and dedicated mobile-viewport visual regression checks.
- GitHub Actions CI/CD pipeline, institutional SSO (OIDC), S3-compatible object storage adapter, and self-service organisation onboarding.
- Upstream inventory and procurement planning module tied directly to multi-day demand quantiles.

> [!CAUTION]
> **Demo Data and Food-Safety Disclaimer**
> - Historical rescue recipients in the seeded demo dataset are fictional and explicitly labelled `(demo)`.
> - Live recipient suggestions are sourced from **OpenStreetMap**; coverage and telephone numbers vary by locality, so kitchen staff must always call and confirm a recipient prior to dispatching food.
> - Default food-safety holding windows are conservative starting placeholders. Every college's food-safety officer and legal counsel must review and approve holding windows and surplus donation policies (including applicable FSSAI surplus food recovery regulations) before initiating live human donations.
