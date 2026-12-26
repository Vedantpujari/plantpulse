-- PlantPulse — PostgreSQL 16 Reporting Views (Power BI / Power Query Ready)
-- Run automatically via docker-compose initdb OR manually against PostgreSQL:
--   psql "$DATABASE_URL" -f db/postgres_views.sql
--
-- NOTE: Views expose `is_simulated` so BI reports always distinguish demo data
-- from real CSV/gateway logs.

CREATE OR REPLACE VIEW vw_shift_oee_summary AS
SELECT
    r.id AS production_run_id,
    r.run_date,
    r.shift,
    p.code AS plant_code,
    l.code AS line_code,
    m.code AS machine_code,
    m.name AS machine_name,
    m.machine_type,
    r.part_code,
    r.planned_time_min,
    r.operating_time_min,
    (r.planned_time_min - r.operating_time_min) AS downtime_min,
    r.ideal_cycle_time_sec,
    r.total_count,
    r.good_count,
    r.reject_count,
    r.rework_count,
    r.target_count,
    CASE WHEN r.planned_time_min > 0
         THEN ROUND(((r.operating_time_min / r.planned_time_min) * 100)::numeric, 2)
         ELSE 0 END AS availability_pct,
    CASE WHEN r.operating_time_min > 0
         THEN ROUND((((r.ideal_cycle_time_sec * r.total_count) / (r.operating_time_min * 60.0)) * 100)::numeric, 2)
         ELSE 0 END AS performance_pct,
    CASE WHEN r.total_count > 0
         THEN ROUND(((r.good_count::numeric / r.total_count) * 100), 2)
         ELSE 0 END AS quality_pct,
    CASE WHEN r.planned_time_min > 0 AND r.operating_time_min > 0 AND r.total_count > 0
         THEN ROUND((
             (r.operating_time_min / r.planned_time_min) *
             ((r.ideal_cycle_time_sec * r.total_count) / (r.operating_time_min * 60.0)) *
             (r.good_count::numeric / r.total_count) * 100
         )::numeric, 2)
         ELSE 0 END AS oee_pct,
    r.source_type,
    r.is_simulated
FROM production_runs r
JOIN machines m ON r.machine_id = m.id
JOIN lines l ON m.line_id = l.id
JOIN plants p ON l.plant_id = p.id;

CREATE OR REPLACE VIEW vw_machine_energy_daily AS
SELECT
    DATE(e.recorded_at) AS reading_date,
    e.shift,
    m.code AS machine_code,
    m.name AS machine_name,
    SUM(e.energy_kwh) AS total_kwh,
    SUM(CASE WHEN e.run_state = 'running' THEN e.energy_kwh ELSE 0 END) AS running_kwh,
    SUM(CASE WHEN e.run_state = 'idle' THEN e.energy_kwh ELSE 0 END) AS idle_kwh,
    ROUND(AVG(e.power_factor)::numeric, 3) AS avg_power_factor,
    BOOL_OR(e.is_simulated) AS contains_simulated
FROM energy_readings e
JOIN machines m ON e.machine_id = m.id
GROUP BY DATE(e.recorded_at), e.shift, m.code, m.name;

CREATE OR REPLACE VIEW vw_maintenance_effectiveness AS
SELECT
    w.wo_number,
    m.code AS machine_code,
    w.wo_type,
    w.priority,
    w.status,
    w.root_cause_code,
    w.downtime_min,
    w.estimated_cost_inr,
    w.pre_fix_oee_pct,
    w.post_fix_oee_pct,
    CASE WHEN w.pre_fix_oee_pct IS NOT NULL AND w.post_fix_oee_pct IS NOT NULL
         THEN ROUND((w.post_fix_oee_pct - w.pre_fix_oee_pct)::numeric, 2)
         ELSE NULL END AS oee_delta_pct,
    w.created_at,
    w.resolved_at,
    w.verified_at,
    w.anomaly_id
FROM work_orders w
JOIN machines m ON w.machine_id = m.id;
