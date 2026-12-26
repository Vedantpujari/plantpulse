"""Explainable deterministic + statistical anomaly detection engine.

HONESTY DESIGN:
- We intentionally do NOT use an unvalidated black-box ML model here.
- Every anomaly is produced by an auditable rule and/or robust statistical baseline
  (rolling median / mean + z-score over prior shifts) with minimum sample-size guards.
- Each record stores: exact formula used, observed vs baseline vs threshold, deviation %,
  optional z-score, correlated cross-domain evidence snapshot, data quality note, and
  concrete inspection suggestion.
"""

import json
from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models import (
    Anomaly,
    DefectLog,
    DowntimeEvent,
    EnergyReading,
    Machine,
    ProductionRun,
)
from app.services.kpi_service import compute_run_oee

MIN_BASELINE_SAMPLES = 5


def _severity_from_deviation(abs_dev_pct: float) -> str:
    if abs_dev_pct >= 45.0:
        return "critical"
    if abs_dev_pct >= 25.0:
        return "high"
    if abs_dev_pct >= 12.0:
        return "medium"
    return "low"


def _z_score(value: float, baseline_values: np.ndarray) -> float | None:
    if len(baseline_values) < MIN_BASELINE_SAMPLES:
        return None
    std = float(np.std(baseline_values, ddof=1))
    if std <= 1e-6:
        return None
    return round((value - float(np.mean(baseline_values))) / std, 2)


def _upsert_anomaly(db: Session, payload: dict[str, Any]) -> bool:
    existing = db.query(Anomaly).filter(Anomaly.fingerprint == payload["fingerprint"]).first()
    if existing:
        return False
    db.add(Anomaly(**payload))
    return True


def run_anomaly_detection(
    db: Session,
    lookback_days: int = 3,
    machine_id: int | None = None,
) -> dict[str, Any]:
    """Scan recent production window against each machine's baseline & configured thresholds.

    Returns counts of newly created anomalies and machines evaluated.
    """
    latest_run = db.query(ProductionRun).order_by(ProductionRun.run_date.desc()).first()
    if not latest_run:
        return {"created": 0, "machines_evaluated": 0, "window_start": None, "window_end": None}

    window_end: date = latest_run.run_date
    window_start: date = window_end - timedelta(days=max(0, lookback_days - 1))

    machines_q = db.query(Machine)
    if machine_id:
        machines_q = machines_q.filter(Machine.id == machine_id)
    machines = machines_q.all()

    created = 0

    for m in machines:
        all_runs = (
            db.query(ProductionRun)
            .filter(ProductionRun.machine_id == m.id)
            .order_by(ProductionRun.run_date.asc(), ProductionRun.shift.asc())
            .all()
        )
        if not all_runs:
            continue

        run_rows = []
        for r in all_runs:
            oee = compute_run_oee(
                r.planned_time_min,
                r.operating_time_min,
                r.ideal_cycle_time_sec,
                r.total_count,
                r.good_count,
            )
            defect_rate = (
                ((r.reject_count + r.rework_count) / r.total_count) * 100.0
                if r.total_count > 0
                else 0.0
            )
            actual_cycle_sec = (
                (r.operating_time_min * 60.0) / r.total_count if r.total_count > 0 else 0.0
            )
            run_rows.append(
                {
                    "run_id": r.id,
                    "run_date": r.run_date,
                    "shift": r.shift,
                    "part_code": r.part_code,
                    "good_count": r.good_count,
                    "total_count": r.total_count,
                    "reject_count": r.reject_count,
                    "rework_count": r.rework_count,
                    "oee_pct": oee["oee_pct"],
                    "availability_pct": oee["availability_pct"],
                    "performance_pct": oee["performance_pct"],
                    "quality_pct": oee["quality_pct"],
                    "defect_rate_pct": round(defect_rate, 2),
                    "actual_cycle_sec": round(actual_cycle_sec, 2),
                    "ideal_cycle_time_sec": r.ideal_cycle_time_sec,
                    "is_simulated": r.is_simulated,
                }
            )
        rdf = pd.DataFrame(run_rows)
        baseline_df = rdf[rdf["run_date"] < window_start]
        recent_df = rdf[(rdf["run_date"] >= window_start) & (rdf["run_date"] <= window_end)]
        if recent_df.empty:
            continue

        sample_count = len(baseline_df)
        dq_note = (
            f"Baseline uses {sample_count} prior shift runs (sufficient sample)."
            if sample_count >= MIN_BASELINE_SAMPLES
            else f"Limited baseline ({sample_count} prior shifts < {MIN_BASELINE_SAMPLES}); rule threshold only."
        )
        is_sim = bool(recent_df["is_simulated"].any()) or m.is_simulated

        # Correlated downtime & defect evidence for the window
        dt_window = (
            db.query(DowntimeEvent)
            .filter(
                DowntimeEvent.machine_id == m.id,
                DowntimeEvent.started_at >= f"{window_start.isoformat()} 00:00:00",
                DowntimeEvent.started_at <= f"{window_end.isoformat()} 23:59:59",
            )
            .all()
        )
        def_window = (
            db.query(DefectLog)
            .filter(
                DefectLog.machine_id == m.id,
                DefectLog.logged_at >= f"{window_start.isoformat()} 00:00:00",
                DefectLog.logged_at <= f"{window_end.isoformat()} 23:59:59",
            )
            .all()
        )
        en_window = (
            db.query(EnergyReading)
            .filter(
                EnergyReading.machine_id == m.id,
                EnergyReading.recorded_at >= f"{window_start.isoformat()} 00:00:00",
                EnergyReading.recorded_at <= f"{window_end.isoformat()} 23:59:59",
            )
            .all()
        )
        en_baseline = (
            db.query(EnergyReading)
            .filter(
                EnergyReading.machine_id == m.id,
                EnergyReading.recorded_at < f"{window_start.isoformat()} 00:00:00",
            )
            .all()
        )

        # Summarize top downtime reasons & top defects for evidence context
        dt_summary: dict[str, float] = {}
        minor_stop_count = 0
        for d in dt_window:
            dt_summary[d.reason_code] = round(dt_summary.get(d.reason_code, 0.0) + d.duration_min, 1)
            if d.category == "minor_stop":
                minor_stop_count += 1
        top_dt = sorted(dt_summary.items(), key=lambda x: x[1], reverse=True)[:3]

        def_summary: dict[str, int] = {}
        for df_ev in def_window:
            def_summary[df_ev.defect_code] = def_summary.get(df_ev.defect_code, 0) + df_ev.quantity
        top_defs = sorted(def_summary.items(), key=lambda x: x[1], reverse=True)[:3]

        # 1) OEE Drop vs Machine Target & Baseline
        obs_oee = round(float(recent_df["oee_pct"].mean()), 2)
        base_oee = (
            round(float(baseline_df["oee_pct"].mean()), 2) if not baseline_df.empty else m.oee_target_pct
        )
        z_oee = (
            _z_score(obs_oee, baseline_df["oee_pct"].to_numpy(dtype=float))
            if not baseline_df.empty
            else None
        )
        oee_trigger = (obs_oee < m.oee_target_pct - 8.0) or (z_oee is not None and z_oee <= -1.8)
        if oee_trigger:
            dev_pct = round(((obs_oee - m.oee_target_pct) / m.oee_target_pct) * 100.0, 1)
            driver = (
                "Availability"
                if recent_df["availability_pct"].mean()
                <= min(recent_df["performance_pct"].mean(), recent_df["quality_pct"].mean())
                else (
                    "Performance"
                    if recent_df["performance_pct"].mean() <= recent_df["quality_pct"].mean()
                    else "Quality"
                )
            )
            created += _upsert_anomaly(
                db,
                {
                    "machine_id": m.id,
                    "window_start": window_start,
                    "window_end": window_end,
                    "anomaly_type": "oee_drop",
                    "severity": _severity_from_deviation(abs(dev_pct)),
                    "status": "open",
                    "metric_name": "Mean OEE (%)",
                    "observed_value": obs_oee,
                    "expected_baseline": base_oee,
                    "threshold_value": m.oee_target_pct,
                    "deviation_pct": dev_pct,
                    "z_score": z_oee,
                    "formula_used": "OEE = Availability × Performance × Quality (mean across recent shift runs)",
                    "explanation": (
                        f"{m.code} averaged {obs_oee}% OEE over {window_start}..{window_end}, "
                        f"which is {abs(dev_pct):.1f}% below target ({m.oee_target_pct}%) "
                        f"and baseline ({base_oee}%). Largest drag factor: {driver}."
                    ),
                    "evidence_json": json.dumps(
                        {
                            "availability_avg_pct": round(float(recent_df["availability_pct"].mean()), 1),
                            "performance_avg_pct": round(float(recent_df["performance_pct"].mean()), 1),
                            "quality_avg_pct": round(float(recent_df["quality_pct"].mean()), 1),
                            "top_downtime_reasons_min": top_dt,
                            "top_defect_codes_qty": top_defs,
                            "shifts_evaluated": len(recent_df),
                        }
                    ),
                    "data_quality_note": dq_note,
                    "suggested_action": (
                        f"Inspect primary {driver} loss drivers for {m.code}"
                        + (f" — especially '{top_dt[0][0]}' ({top_dt[0][1]} min)." if top_dt else ".")
                    ),
                    "fingerprint": f"oee_drop:{m.id}:{window_start}:{window_end}",
                    "is_simulated": is_sim,
                },
            )

        # 2) Defect Rate Spike
        tot_recent = int(recent_df["total_count"].sum())
        bad_recent = int((recent_df["reject_count"] + recent_df["rework_count"]).sum())
        obs_def = round((bad_recent / tot_recent) * 100.0, 2) if tot_recent > 0 else 0.0
        base_def = (
            round(float(baseline_df["defect_rate_pct"].mean()), 2)
            if not baseline_df.empty
            else m.defect_rate_threshold_pct
        )
        z_def = (
            _z_score(obs_def, baseline_df["defect_rate_pct"].to_numpy(dtype=float))
            if not baseline_df.empty
            else None
        )
        if obs_def > m.defect_rate_threshold_pct or (z_def is not None and z_def >= 2.0):
            dev_pct = round(
                ((obs_def - m.defect_rate_threshold_pct) / m.defect_rate_threshold_pct) * 100.0, 1
            )
            created += _upsert_anomaly(
                db,
                {
                    "machine_id": m.id,
                    "window_start": window_start,
                    "window_end": window_end,
                    "anomaly_type": "defect_spike",
                    "severity": _severity_from_deviation(abs(dev_pct)),
                    "status": "open",
                    "metric_name": "Defect Rate (%)",
                    "observed_value": obs_def,
                    "expected_baseline": base_def,
                    "threshold_value": m.defect_rate_threshold_pct,
                    "deviation_pct": dev_pct,
                    "z_score": z_def,
                    "formula_used": "Defect Rate = (Reject + Rework) / Total Produced × 100",
                    "explanation": (
                        f"{m.code} recorded {bad_recent} defective parts out of {tot_recent} ({obs_def}%), "
                        f"exceeding the {m.defect_rate_threshold_pct}% threshold (baseline: {base_def}%)."
                    ),
                    "evidence_json": json.dumps(
                        {
                            "total_produced": tot_recent,
                            "defective_qty": bad_recent,
                            "top_defect_codes_qty": top_defs,
                            "top_downtime_reasons_min": top_dt,
                        }
                    ),
                    "data_quality_note": dq_note,
                    "suggested_action": (
                        f"Check tooling wear, offsets, and fixture alignment on {m.code}"
                        + (f" focusing on defect code '{top_defs[0][0]}' ({top_defs[0][1]} pcs)." if top_defs else ".")
                    ),
                    "fingerprint": f"defect_spike:{m.id}:{window_start}:{window_end}",
                    "is_simulated": is_sim,
                },
            )

        # 3) Cycle Time Drift (Performance degradation)
        obs_cycle = round(float(recent_df["actual_cycle_sec"].mean()), 2)
        base_cycle = (
            round(float(baseline_df["actual_cycle_sec"].mean()), 2)
            if not baseline_df.empty
            else m.ideal_cycle_time_sec
        )
        cycle_threshold = round(m.ideal_cycle_time_sec * 1.25, 2)
        z_cyc = (
            _z_score(obs_cycle, baseline_df["actual_cycle_sec"].to_numpy(dtype=float))
            if not baseline_df.empty
            else None
        )
        if obs_cycle > cycle_threshold or (z_cyc is not None and z_cyc >= 2.2):
            dev_pct = round(((obs_cycle - base_cycle) / base_cycle) * 100.0, 1) if base_cycle > 0 else 0.0
            created += _upsert_anomaly(
                db,
                {
                    "machine_id": m.id,
                    "window_start": window_start,
                    "window_end": window_end,
                    "anomaly_type": "cycle_time_drift",
                    "severity": _severity_from_deviation(abs(dev_pct)),
                    "status": "open",
                    "metric_name": "Avg Actual Cycle Time (s)",
                    "observed_value": obs_cycle,
                    "expected_baseline": base_cycle,
                    "threshold_value": cycle_threshold,
                    "deviation_pct": dev_pct,
                    "z_score": z_cyc,
                    "formula_used": "Actual Cycle Time = (Operating Time × 60) / Total Count vs 1.25 × Ideal Cycle Time",
                    "explanation": (
                        f"{m.code} cycle time slowed to {obs_cycle}s vs ideal {m.ideal_cycle_time_sec}s "
                        f"(threshold {cycle_threshold}s, baseline {base_cycle}s)."
                    ),
                    "evidence_json": json.dumps(
                        {
                            "ideal_cycle_time_sec": m.ideal_cycle_time_sec,
                            "observed_cycle_time_sec": obs_cycle,
                            "shifts_evaluated": len(recent_df),
                        }
                    ),
                    "data_quality_note": dq_note,
                    "suggested_action": (
                        f"Verify spindle/feed-rate overrides, cutting tool condition, or pneumatic cycle speed on {m.code}."
                    ),
                    "fingerprint": f"cycle_time_drift:{m.id}:{window_start}:{window_end}",
                    "is_simulated": is_sim,
                },
            )

        # 4) Repeated Minor Stops
        if minor_stop_count >= m.minor_stop_threshold_count:
            dev_pct = round(
                ((minor_stop_count - m.minor_stop_threshold_count) / m.minor_stop_threshold_count) * 100.0,
                1,
            )
            created += _upsert_anomaly(
                db,
                {
                    "machine_id": m.id,
                    "window_start": window_start,
                    "window_end": window_end,
                    "anomaly_type": "repeated_minor_stops",
                    "severity": "high" if minor_stop_count >= m.minor_stop_threshold_count + 3 else "medium",
                    "status": "open",
                    "metric_name": "Minor Stop Count",
                    "observed_value": float(minor_stop_count),
                    "expected_baseline": float(max(1, m.minor_stop_threshold_count - 2)),
                    "threshold_value": float(m.minor_stop_threshold_count),
                    "deviation_pct": max(12.0, dev_pct),
                    "z_score": None,
                    "formula_used": f"Count(category='minor_stop') in {lookback_days}-day window ≥ threshold ({m.minor_stop_threshold_count})",
                    "explanation": (
                        f"{m.code} logged {minor_stop_count} minor stops in {lookback_days} days "
                        f"(threshold: {m.minor_stop_threshold_count}). Repeated micro-stops erode throughput "
                        f"and often precede a major breakdown."
                    ),
                    "evidence_json": json.dumps(
                        {
                            "minor_stop_count": minor_stop_count,
                            "top_downtime_reasons_min": top_dt,
                        }
                    ),
                    "data_quality_note": "Counted directly from logged downtime_events (manual or simulated).",
                    "suggested_action": (
                        f"Perform sensor/feeder/jam-point inspection on {m.code}; standardize quick-reset SOP."
                    ),
                    "fingerprint": f"repeated_minor_stops:{m.id}:{window_start}:{window_end}",
                    "is_simulated": is_sim,
                },
            )

        # 5) Energy per Good Unit Spike & Idle Energy Waste
        if en_window:
            tot_kwh = sum(e.energy_kwh for e in en_window)
            idle_kwh = sum(e.energy_kwh for e in en_window if e.run_state == "idle")
            good_recent = int(recent_df["good_count"].sum())
            obs_sec = round(tot_kwh / good_recent, 3) if good_recent > 0 else 0.0
            base_sec = m.energy_kwh_unit_threshold
            if en_baseline:
                b_kwh = sum(e.energy_kwh for e in en_baseline)
                b_good = int(baseline_df["good_count"].sum()) if not baseline_df.empty else 0
                if b_good > 0:
                    base_sec = round(b_kwh / b_good, 3)

            if good_recent > 0 and obs_sec > m.energy_kwh_unit_threshold:
                dev_pct = round(
                    ((obs_sec - m.energy_kwh_unit_threshold) / m.energy_kwh_unit_threshold) * 100.0, 1
                )
                created += _upsert_anomaly(
                    db,
                    {
                        "machine_id": m.id,
                        "window_start": window_start,
                        "window_end": window_end,
                        "anomaly_type": "energy_per_unit_spike",
                        "severity": _severity_from_deviation(abs(dev_pct)),
                        "status": "open",
                        "metric_name": "Specific Energy (kWh/good unit)",
                        "observed_value": obs_sec,
                        "expected_baseline": base_sec,
                        "threshold_value": m.energy_kwh_unit_threshold,
                        "deviation_pct": dev_pct,
                        "z_score": None,
                        "formula_used": "SEC = Total Energy (kWh) / Good Units Produced",
                        "explanation": (
                            f"{m.code} consumed {obs_sec} kWh per good unit vs threshold "
                            f"{m.energy_kwh_unit_threshold} kWh/unit (prior baseline: {base_sec}). "
                            f"Often driven by scrap rework, dragging bearings, or idle power draw."
                        ),
                        "evidence_json": json.dumps(
                            {
                                "total_kwh": round(tot_kwh, 1),
                                "idle_kwh": round(idle_kwh, 1),
                                "good_units": good_recent,
                                "defect_rate_pct": obs_def,
                            }
                        ),
                        "data_quality_note": f"Computed across {len(en_window)} energy meter readings.",
                        "suggested_action": (
                            f"Audit {m.code} idle power timers, compressed air leaks, motor load, and scrap losses."
                        ),
                        "fingerprint": f"energy_per_unit_spike:{m.id}:{window_start}:{window_end}",
                        "is_simulated": is_sim,
                    },
                )

            idle_share = (idle_kwh / tot_kwh) * 100.0 if tot_kwh > 0 else 0.0
            if tot_kwh > 0 and idle_share >= 20.0:
                created += _upsert_anomaly(
                    db,
                    {
                        "machine_id": m.id,
                        "window_start": window_start,
                        "window_end": window_end,
                        "anomaly_type": "idle_energy_waste",
                        "severity": "high" if idle_share >= 30.0 else "medium",
                        "status": "open",
                        "metric_name": "Idle Energy Share (%)",
                        "observed_value": round(idle_share, 1),
                        "expected_baseline": 10.0,
                        "threshold_value": 20.0,
                        "deviation_pct": round(((idle_share - 20.0) / 20.0) * 100.0, 1),
                        "z_score": None,
                        "formula_used": "Idle Share = Idle Energy (kWh) / Total Energy (kWh) × 100",
                        "explanation": (
                            f"{m.code} drew {idle_share:.1f}% of its energy ({idle_kwh:.1f} / {tot_kwh:.1f} kWh) "
                            f"while in IDLE state, exceeding the 20% benchmark."
                        ),
                        "evidence_json": json.dumps(
                            {
                                "idle_kwh": round(idle_kwh, 1),
                                "total_kwh": round(tot_kwh, 1),
                                "idle_readings": sum(1 for e in en_window if e.run_state == "idle"),
                            }
                        ),
                        "data_quality_note": f"Based on {len(en_window)} energy state readings.",
                        "suggested_action": (
                            f"Enable standby/auto-shutoff scheduling and align shift warm-up times on {m.code}."
                        ),
                        "fingerprint": f"idle_energy_waste:{m.id}:{window_start}:{window_end}",
                        "is_simulated": is_sim,
                    },
                )

    db.commit()
    return {
        "created": created,
        "machines_evaluated": len(machines),
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
    }
