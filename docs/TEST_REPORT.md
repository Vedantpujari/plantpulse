# PlantPulse — Verification & Test Report

**Verified on:** Windows (Python 3.14.2, Node v25.2.1, npm 11.6.2)  
**Database tested locally:** SQLite (via SQLAlchemy 2.0 `DATABASE_URL` abstraction). *Note: Docker/PostgreSQL were not installed on the local machine; `docker-compose.yml` and `db/postgres_views.sql` are provided for PostgreSQL 16 deployment.*

## 1. Automated Backend Tests (`pytest -v`)

Command: `Set-Location backend; python -m pytest -v -s --tb=short tests`  
Result: **14 passed, 2 third-party deprecation warnings, 0 failed**

| Test Suite | Test Case | Status | What It Proves |
| --- | --- | --- | --- |
| `test_kpi_calculations.py` | `test_compute_run_oee_exact_formula` | PASS | Exact `A × P × Q` formula (90.0% × 83.33% × 95.0% = 71.25%) |
| `test_kpi_calculations.py` | `test_compute_run_oee_zero_division_guards` | PASS | Zero planned/operating/total counts safely return 0.0% |
| `test_kpi_calculations.py` | `test_overview_kpis_real_aggregation` | PASS | DB aggregation returns 6 machines, valid OEE, `kWh/good unit`, and `SIMULATED` warning |
| `test_kpi_calculations.py` | `test_production_quality_energy_analytics` | PASS | Machine/shift groupings, Pareto rankings, `running_kwh + idle_kwh = total_kwh` |
| `test_anomaly_engine.py` | `test_seeded_anomalies_are_explainable_and_detect_expected_faults` | PASS | Every alert has formula/explanation/DQ note/action; detects `CNC-02 defect_spike`, `PRESS-01 repeated_minor_stops`, `FURN-01 idle_energy_waste` |
| `test_anomaly_engine.py` | `test_anomaly_detection_is_idempotent` | PASS | Re-running detection produces 0 duplicate anomalies |
| `test_csv_import.py` | `test_csv_preview_validates_rows_without_committing` | PASS | Preview rejects unknown machine, bad shift, `op > planned`, `sum > total` with 0 DB writes |
| `test_csv_import.py` | `test_csv_commit_persists_valid_rows_and_tracks_partial_status` | PASS | Valid rows commit as `manual_csv` / `is_simulated=false`; job status recorded as `partial` |
| `test_api_workflow.py` | `test_health_endpoint_unauthenticated` | PASS | `GET /api/health` returns `status=ok` |
| `test_api_workflow.py` | `test_protected_endpoint_requires_jwt` | PASS | Unauthenticated `GET /api/overview` returns `401` |
| `test_api_workflow.py` | `test_rbac_prevents_quality_inspector_from_resetting_demo_data` | PASS | Non-owner receives `403` on demo reset |
| `test_api_workflow.py` | `test_rbac_prevents_quality_inspector_from_creating_work_order` | PASS | Quality inspector receives `403` on WO creation |
| `test_api_workflow.py` | `test_closed_loop_anomaly_to_verified_work_order` | PASS | Alert → WO creation → 422 without root cause → resolve auto-closes alert → verify post-fix OEE |
| `test_api_workflow.py` | `test_csv_export_endpoint` | PASS | Authenticated CSV export returns `text/csv` with `oee_pct` column |

## 2. Frontend Typecheck & Production Build

- `npm run typecheck` (`tsc --noEmit`): **0 errors**
- `npm run build` (`tsc -b && vite build`): **Succeeded** (2,021 modules transformed)

## 3. Items Not Executed Locally (Disclosed Honestly)
- Live PostgreSQL 16 execution of `docker-compose.yml` and `db/postgres_views.sql` (Docker & `psql` are not installed on this machine).
- Live browser visual inspection / responsive screenshot capture (not run here; run `uvicorn app.main:app --reload` and `npm run dev` to inspect at `http://localhost:5173`).
- Real factory PLC/sensor data validation (only synthetic `SIMULATED` data and CSV fixtures were tested).
