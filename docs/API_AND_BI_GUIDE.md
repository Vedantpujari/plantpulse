# PlantPulse — API & Power BI Integration Guide

## 1. Interactive API Docs
When the backend is running, open:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## 2. Core Endpoints

| Area | Method & Path | Purpose | Roles |
| --- | --- | --- | --- |
| Health | `GET /api/health` | Service status & active DB dialect | Public |
| Auth | `POST /api/auth/login` | Exchange credentials for JWT | Public |
| Auth | `POST /api/auth/register` | Create user account | Public |
| Auth | `GET /api/auth/me` | Current user profile | Authenticated |
| Assets | `GET /api/machines` | Registry with thresholds & source mode | Authenticated |
| Assets | `GET /api/machines/{id}/detail` | Full cross-domain machine view | Authenticated |
| Assets | `PATCH /api/machines/{id}` | Update status / rule thresholds | Owner, Prod, Maint |
| Overview | `GET /api/overview` | Plant OEE, output, kWh/unit, alerts, MTTR | Authenticated |
| Analytics | `GET /api/analytics/production` | A/P/Q, shifts, downtime Pareto | Authenticated |
| Analytics | `GET /api/analytics/quality` | FPY, scrap/rework, defect Pareto | Authenticated |
| Analytics | `GET /api/analytics/energy` | Running vs idle kWh, kWh/unit, PF | Authenticated |
| Anomalies | `GET /api/anomalies` | List explainable alerts + math + evidence | Authenticated |
| Anomalies | `POST /api/anomalies/detect` | Idempotent scan over recent window | Authenticated |
| Anomalies | `POST /api/anomalies/{id}/create-work-order` | One-click alert-to-WO conversion | Owner, Prod, Maint |
| CMMS | `GET /api/work-orders` | List & filter work orders | Authenticated |
| CMMS | `POST /api/work-orders` | Create manual work order | Owner, Prod, Maint |
| CMMS | `PATCH /api/work-orders/{id}` | Start / Resolve (root cause req.) / Verify | Owner, Prod, Maint |
| Import | `GET /api/imports/templates/{type}/download` | Download CSV template | Public |
| Import | `POST /api/imports/upload` | Preview (`commit=false`) or commit (`commit=true`) | Authenticated |
| Import | `POST /api/imports/seed-simulated` | Reset & reseed 21d demo dataset | Owner only |
| Export | `GET /api/analytics/reports/export?dataset=...` | Authenticated CSV export | Authenticated |

## 3. Optional Power BI / Power Query / DAX Integration

1. Start PostgreSQL via `docker compose up -d db` (which automatically creates views from `db/postgres_views.sql`).
2. In **Power BI Desktop**, choose **Get Data → PostgreSQL database**, connect to `localhost:5432 / plantpulse`.
3. Import `vw_shift_oee_summary`, `vw_machine_energy_daily`, and `vw_maintenance_effectiveness`.
4. Recommended DAX measures (avoid averaging shift OEE percentages directly — always weight by sums!):

```dax
Availability % =
DIVIDE(
    SUM(vw_shift_oee_summary[operating_time_min]),
    SUM(vw_shift_oee_summary[planned_time_min]),
    0
) * 100

Performance % =
DIVIDE(
    SUMX(vw_shift_oee_summary, vw_shift_oee_summary[ideal_cycle_time_sec] * vw_shift_oee_summary[total_count]),
    SUM(vw_shift_oee_summary[operating_time_min]) * 60,
    0
) * 100

Quality % =
DIVIDE(
    SUM(vw_shift_oee_summary[good_count]),
    SUM(vw_shift_oee_summary[total_count]),
    0
) * 100

Weighted OEE % =
DIVIDE([Availability %] * [Performance %] * [Quality %], 10000, 0)

kWh per Good Unit =
DIVIDE(
    SUM(vw_machine_energy_daily[total_kwh]),
    SUM(vw_shift_oee_summary[good_count]),
    0
)
```
