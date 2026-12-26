# PlantPulse — Architecture & Database ER Diagram

## 1. High-Level System Architecture

```mermaid
flowchart LR
    subgraph Sources["Shop-Floor Data Sources (Brownfield Ready)"]
        CSV["Manual CSV / Excel Shift Logs\n(Non-connected legacy machines)"]
        SIM["Simulated Plant Generator\n(Explicitly is_simulated = true)"]
        GW["Future Edge Adapter\n(MQTT / OPC UA / Node-RED)"]
    end

    subgraph Backend["FastAPI Backend (Python)"]
        API["REST Routers + JWT / RBAC"]
        IMP["CSV Validation & Import Service\n(Pandas schema + row errors)"]
        KPI["KPI Calculation Engine\n(OEE, FPY, MTTR, MTBF, kWh/unit)"]
        ANOM["Explainable Anomaly Engine\n(Rules + rolling z-score baseline)"]
        CMMS["Closed-Loop CMMS Service\n(Alert -> WO -> Resolve -> Verify)"]
    end

    subgraph Storage["Relational Database"]
        DB[("PostgreSQL 16 (Prod / Docker)\nSQLite (Local zero-config)")]
        VW["SQL Reporting Views\n(db/postgres_views.sql)"]
    end

    subgraph Consumers["Interfaces"]
        UI["React + TypeScript + Tailwind\nIndustrial Dark Console"]
        BI["Power BI Desktop\n(Optional Power Query + DAX)"]
    end

    CSV --> IMP
    SIM --> API
    GW -. Future .-> API
    IMP --> DB
    API --> DB
    DB --> KPI
    DB --> ANOM
    ANOM --> CMMS
    CMMS --> DB
    KPI --> UI
    CMMS --> UI
    DB --> VW
    VW -. Optional .-> BI
```

## 2. Database Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    PLANTS ||--o{ LINES : contains
    LINES ||--o{ MACHINES : contains
    MACHINES ||--o{ PRODUCTION_RUNS : logs
    MACHINES ||--o{ DOWNTIME_EVENTS : records
    MACHINES ||--o{ DEFECT_LOGS : records
    MACHINES ||--o{ ENERGY_READINGS : meters
    MACHINES ||--o{ ANOMALIES : triggers
    MACHINES ||--o{ WORK_ORDERS : receives
    ANOMALIES ||--o{ WORK_ORDERS : spawns
    PRODUCTION_RUNS ||--o{ DOWNTIME_EVENTS : contextualizes
    PRODUCTION_RUNS ||--o{ DEFECT_LOGS : contextualizes
    PRODUCTION_RUNS ||--o{ ENERGY_READINGS : contextualizes
    IMPORT_JOBS ||--o{ PRODUCTION_RUNS : ingests
    USERS ||--o{ WORK_ORDERS : creates_or_assigned
    USERS ||--o{ IMPORT_JOBS : uploads
```

## 3. Why Key Architectural Choices Were Made

- **Single relational schema (not 4 separate OSS tools):** Directly addresses data fragmentation between production, quality, energy, and maintenance without requiring an MSME to wire ThingsBoard + Grafana + Atlas CMMS + ERPNext together.
- **SQLAlchemy 2.0 + `DATABASE_URL` abstraction:** Targets **PostgreSQL 16** in Docker/production while allowing zero-config local execution on SQLite.
- **Transparent rule + statistical diagnostics instead of unvalidated ML:** No real run-to-failure factory dataset exists yet, so deterministic rules + rolling z-scores (with exact formulas & sample-size guards) maintain engineering honesty and engineer trust (Pietsch et al., 2024).
- **Argon2id + RFC 7519 HS256 JWT (stdlib):** Strong password hashing via `argon2-cffi` and minimal auditable JWT signing without bloated crypto dependencies.
- **Immutable `is_simulated` tracking:** Every synthetic record carries `is_simulated = true` in DB, API payloads, CSV exports, SQL views, and UI badges.
