"""Real server-side manufacturing KPI computation engine using Pandas & NumPy.

All metrics are computed strictly from database records using standard formulas:
- Availability = Operating Time / Planned Production Time
- Performance  = (Ideal Cycle Time [sec] * Total Count) / (Operating Time [sec])
- Quality      = Good Count / Total Count
- OEE          = Availability * Performance * Quality
- FPY          = (Total Count - Reject - Rework) / Total Count
- MTTR         = Sum(Breakdown Downtime Min) / Count(Breakdown Events)
- MTBF         = Sum(Operating Time Min) / Count(Breakdown Events)
- SEC          = Total Energy (kWh) / Good Units Produced

NOTE: We intentionally do NOT silently clamp Performance > 100% — instead we emit a
data_quality_warnings entry so engineers notice miscalibrated ideal cycle times.
"""

from datetime import date
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    Anomaly,
    DefectLog,
    DowntimeEvent,
    EnergyReading,
    Line,
    Machine,
    ProductionRun,
    WorkOrder,
)


def _safe_pct(numerator: float, denominator: float) -> float:
    if denominator <= 0:
        return 0.0
    return round((float(numerator) / float(denominator)) * 100.0, 2)


def compute_run_oee(
    planned_time_min: float,
    operating_time_min: float,
    ideal_cycle_time_sec: float,
    total_count: int,
    good_count: int,
) -> dict[str, float]:
    availability = (operating_time_min / planned_time_min) if planned_time_min > 0 else 0.0
    op_sec = operating_time_min * 60.0
    performance = ((ideal_cycle_time_sec * total_count) / op_sec) if op_sec > 0 else 0.0
    quality = (good_count / total_count) if total_count > 0 else 0.0
    oee = availability * performance * quality
    return {
        "availability_pct": round(availability * 100.0, 2),
        "performance_pct": round(performance * 100.0, 2),
        "quality_pct": round(quality * 100.0, 2),
        "oee_pct": round(oee * 100.0, 2),
    }


def _load_runs_df(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    machine_id: int | None = None,
    line_id: int | None = None,
    shift: str | None = None,
) -> pd.DataFrame:
    q = db.query(ProductionRun, Machine, Line).join(Machine, ProductionRun.machine_id == Machine.id).join(
        Line, Machine.line_id == Line.id
    )
    if start_date:
        q = q.filter(ProductionRun.run_date >= start_date)
    if end_date:
        q = q.filter(ProductionRun.run_date <= end_date)
    if machine_id:
        q = q.filter(ProductionRun.machine_id == machine_id)
    if line_id:
        q = q.filter(Machine.line_id == line_id)
    if shift:
        q = q.filter(ProductionRun.shift == shift)

    rows = q.all()
    if not rows:
        return pd.DataFrame()
    records = [
        {
            "run_id": r.id,
            "machine_id": m.id,
            "machine_code": m.code,
            "machine_name": m.name,
            "line_id": ln.id,
            "line_code": ln.code,
            "run_date": r.run_date.isoformat(),
            "shift": r.shift,
            "part_code": r.part_code,
            "planned_time_min": float(r.planned_time_min),
            "operating_time_min": float(r.operating_time_min),
            "ideal_cycle_time_sec": float(r.ideal_cycle_time_sec),
            "total_count": int(r.total_count),
            "good_count": int(r.good_count),
            "reject_count": int(r.reject_count),
            "rework_count": int(r.rework_count),
            "target_count": int(r.target_count),
            "is_simulated": bool(r.is_simulated),
            "oee_target_pct": float(m.oee_target_pct),
        }
        for r, m, ln in rows
    ]
    df = pd.DataFrame(records)
    df["ideal_sec_total"] = df["ideal_cycle_time_sec"] * df["total_count"]
    df["op_sec"] = df["operating_time_min"] * 60.0
    return df


def _load_downtime_df(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    machine_id: int | None = None,
    line_id: int | None = None,
) -> pd.DataFrame:
    q = db.query(DowntimeEvent, Machine).join(Machine, DowntimeEvent.machine_id == Machine.id)
    if start_date:
        q = q.filter(DowntimeEvent.started_at >= f"{start_date.isoformat()} 00:00:00")
    if end_date:
        q = q.filter(DowntimeEvent.started_at <= f"{end_date.isoformat()} 23:59:59")
    if machine_id:
        q = q.filter(DowntimeEvent.machine_id == machine_id)
    if line_id:
        q = q.filter(Machine.line_id == line_id)
    rows = q.all()
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(
        [
            {
                "id": d.id,
                "machine_id": m.id,
                "machine_code": m.code,
                "machine_name": m.name,
                "dt_date": d.started_at.date().isoformat(),
                "duration_min": float(d.duration_min),
                "category": d.category,
                "reason_code": d.reason_code,
                "is_planned": bool(d.is_planned),
                "is_simulated": bool(d.is_simulated),
            }
            for d, m in rows
        ]
    )


def _load_defects_df(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    machine_id: int | None = None,
    line_id: int | None = None,
    shift: str | None = None,
) -> pd.DataFrame:
    q = db.query(DefectLog, Machine).join(Machine, DefectLog.machine_id == Machine.id)
    if start_date:
        q = q.filter(DefectLog.logged_at >= f"{start_date.isoformat()} 00:00:00")
    if end_date:
        q = q.filter(DefectLog.logged_at <= f"{end_date.isoformat()} 23:59:59")
    if machine_id:
        q = q.filter(DefectLog.machine_id == machine_id)
    if line_id:
        q = q.filter(Machine.line_id == line_id)
    if shift:
        q = q.filter(DefectLog.shift == shift)
    rows = q.all()
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(
        [
            {
                "id": d.id,
                "machine_id": m.id,
                "machine_code": m.code,
                "dt_date": d.logged_at.date().isoformat(),
                "shift": d.shift,
                "defect_code": d.defect_code,
                "defect_category": d.defect_category,
                "quantity": int(d.quantity),
                "disposition": d.disposition,
                "is_simulated": bool(d.is_simulated),
            }
            for d, m in rows
        ]
    )


def _load_energy_df(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    machine_id: int | None = None,
    line_id: int | None = None,
    shift: str | None = None,
) -> pd.DataFrame:
    q = db.query(EnergyReading, Machine).join(Machine, EnergyReading.machine_id == Machine.id)
    if start_date:
        q = q.filter(EnergyReading.recorded_at >= f"{start_date.isoformat()} 00:00:00")
    if end_date:
        q = q.filter(EnergyReading.recorded_at <= f"{end_date.isoformat()} 23:59:59")
    if machine_id:
        q = q.filter(EnergyReading.machine_id == machine_id)
    if line_id:
        q = q.filter(Machine.line_id == line_id)
    if shift:
        q = q.filter(EnergyReading.shift == shift)
    rows = q.all()
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(
        [
            {
                "id": e.id,
                "machine_id": m.id,
                "machine_code": m.code,
                "machine_name": m.name,
                "dt_date": e.recorded_at.date().isoformat(),
                "shift": e.shift,
                "run_state": e.run_state,
                "energy_kwh": float(e.energy_kwh),
                "avg_power_kw": float(e.avg_power_kw),
                "peak_power_kw": float(e.peak_power_kw),
                "power_factor": float(e.power_factor),
                "is_simulated": bool(e.is_simulated),
            }
            for e, m in rows
        ]
    )


def _aggregate_oee_group(df: pd.DataFrame) -> dict[str, Any]:
    planned = float(df["planned_time_min"].sum())
    operating = float(df["operating_time_min"].sum())
    ideal_sec_total = float(df["ideal_sec_total"].sum())
    op_sec = float(df["op_sec"].sum())
    total = int(df["total_count"].sum())
    good = int(df["good_count"].sum())
    reject = int(df["reject_count"].sum())
    rework = int(df["rework_count"].sum())
    target = int(df["target_count"].sum())

    availability = (operating / planned) if planned > 0 else 0.0
    performance = (ideal_sec_total / op_sec) if op_sec > 0 else 0.0
    quality = (good / total) if total > 0 else 0.0
    oee = availability * performance * quality
    fpy = ((total - reject - rework) / total) if total > 0 else 0.0

    return {
        "planned_time_min": round(planned, 1),
        "operating_time_min": round(operating, 1),
        "downtime_min": round(max(0.0, planned - operating), 1),
        "total_count": total,
        "good_count": good,
        "reject_count": reject,
        "rework_count": rework,
        "target_count": target,
        "attainment_pct": _safe_pct(good, target),
        "availability_pct": round(availability * 100.0, 2),
        "performance_pct": round(performance * 100.0, 2),
        "quality_pct": round(quality * 100.0, 2),
        "oee_pct": round(oee * 100.0, 2),
        "defect_rate_pct": _safe_pct(reject + rework, total),
        "fpy_pct": round(max(0.0, fpy) * 100.0, 2),
    }


def _pareto(series_labels: pd.Series, series_values: pd.Series, top_n: int = 8) -> list[dict[str, Any]]:
    tmp = pd.DataFrame({"label": series_labels, "value": series_values})
    grouped = tmp.groupby("label", as_index=False)["value"].sum().sort_values("value", ascending=False)
    total = float(grouped["value"].sum())
    if total <= 0:
        return []
    grouped = grouped.head(top_n)
    cum = 0.0
    result = []
    for _, row in grouped.iterrows():
        val = float(row["value"])
        share = (val / total) * 100.0
        cum += share
        result.append(
            {
                "label": str(row["label"]),
                "value": round(val, 2),
                "share_pct": round(share, 2),
                "cumulative_pct": round(min(100.0, cum), 2),
            }
        )
    return result


def get_overview_kpis(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    line_id: int | None = None,
    shift: str | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    runs_df = _load_runs_df(db, start_date, end_date, line_id=line_id, shift=shift)
    dt_df = _load_downtime_df(db, start_date, end_date, line_id=line_id)
    energy_df = _load_energy_df(db, start_date, end_date, line_id=line_id, shift=shift)

    machines_q = db.query(Machine, Line).join(Line, Machine.line_id == Line.id)
    if line_id:
        machines_q = machines_q.filter(Machine.line_id == line_id)
    machines = machines_q.all()

    open_anomalies = db.query(Anomaly).filter(Anomaly.status.in_(["open", "acknowledged"])).count()
    open_wos = db.query(WorkOrder).filter(WorkOrder.status.in_(["open", "assigned", "in_progress"])).count()
    overdue_wos = (
        db.query(WorkOrder)
        .filter(
            WorkOrder.status.in_(["open", "assigned", "in_progress"]),
            WorkOrder.due_date.isnot(None),
            WorkOrder.due_date < date.today(),
        )
        .count()
    )

    warnings: list[str] = []
    if runs_df.empty:
        return {
            "has_data": False,
            "is_simulated": any(m.is_simulated for m, _ in machines),
            "summary": {
                "oee_pct": 0.0,
                "availability_pct": 0.0,
                "performance_pct": 0.0,
                "quality_pct": 0.0,
                "good_count": 0,
                "target_count": 0,
                "attainment_pct": 0.0,
                "defect_rate_pct": 0.0,
                "total_energy_kwh": 0.0,
                "kwh_per_good_unit": 0.0,
                "idle_energy_share_pct": 0.0,
                "estimated_energy_cost_inr": 0.0,
                "mttr_min": 0.0,
                "mtbf_min": 0.0,
                "open_anomalies": open_anomalies,
                "open_work_orders": open_wos,
                "overdue_work_orders": overdue_wos,
                "machine_count": len(machines),
            },
            "machine_grid": [],
            "daily_oee_trend": [],
            "top_downtime_causes": [],
            "data_quality_warnings": ["No production run records found for the selected filter window."],
            "tariff_inr_per_kwh": settings.energy_tariff_inr_per_kwh,
        }

    summary = _aggregate_oee_group(runs_df)
    if summary["performance_pct"] > 100.0:
        warnings.append(
            f"Aggregate Performance is {summary['performance_pct']}% (>100%). Check ideal_cycle_time_sec calibration."
        )

    total_kwh = float(energy_df["energy_kwh"].sum()) if not energy_df.empty else 0.0
    idle_kwh = (
        float(energy_df.loc[energy_df["run_state"] == "idle", "energy_kwh"].sum())
        if not energy_df.empty
        else 0.0
    )
    good_units = summary["good_count"]
    kwh_per_good = round(total_kwh / good_units, 3) if good_units > 0 else 0.0
    idle_share = _safe_pct(idle_kwh, total_kwh)

    # MTTR & MTBF computed strictly from unplanned breakdown events
    mttr_min = 0.0
    mtbf_min = 0.0
    if not dt_df.empty:
        breakdowns = dt_df[dt_df["category"] == "breakdown"]
        bd_count = len(breakdowns)
        if bd_count > 0:
            mttr_min = round(float(breakdowns["duration_min"].sum()) / bd_count, 1)
            mtbf_min = round(summary["operating_time_min"] / bd_count, 1)

    has_simulated = bool(runs_df["is_simulated"].any()) or any(m.is_simulated for m, _ in machines)
    if has_simulated:
        warnings.append(
            "Dataset contains SIMULATED records generated for demonstration — not live factory telemetry."
        )

    # Per-machine overview grid
    machine_grid = []
    for m, ln in machines:
        mdf = runs_df[runs_df["machine_id"] == m.id]
        m_energy = energy_df[energy_df["machine_id"] == m.id] if not energy_df.empty else pd.DataFrame()
        m_oee = _aggregate_oee_group(mdf) if not mdf.empty else None
        m_kwh = float(m_energy["energy_kwh"].sum()) if not m_energy.empty else 0.0
        m_good = m_oee["good_count"] if m_oee else 0
        m_open_anoms = (
            db.query(Anomaly)
            .filter(Anomaly.machine_id == m.id, Anomaly.status.in_(["open", "acknowledged"]))
            .count()
        )
        m_open_wos = (
            db.query(WorkOrder)
            .filter(
                WorkOrder.machine_id == m.id,
                WorkOrder.status.in_(["open", "assigned", "in_progress"]),
            )
            .count()
        )
        machine_grid.append(
            {
                "id": m.id,
                "code": m.code,
                "name": m.name,
                "line_code": ln.code,
                "machine_type": m.machine_type,
                "status": m.status,
                "data_source_type": m.data_source_type,
                "is_simulated": m.is_simulated,
                "oee_pct": m_oee["oee_pct"] if m_oee else 0.0,
                "oee_target_pct": m.oee_target_pct,
                "defect_rate_pct": m_oee["defect_rate_pct"] if m_oee else 0.0,
                "kwh_per_good_unit": round(m_kwh / m_good, 3) if m_good > 0 else 0.0,
                "open_anomalies": m_open_anoms,
                "open_work_orders": m_open_wos,
            }
        )

    daily_trend = []
    for dt_key, grp in runs_df.groupby("run_date", sort=True):
        agg = _aggregate_oee_group(grp)
        daily_trend.append(
            {
                "date": dt_key,
                "oee_pct": agg["oee_pct"],
                "availability_pct": agg["availability_pct"],
                "performance_pct": agg["performance_pct"],
                "quality_pct": agg["quality_pct"],
                "good_count": agg["good_count"],
                "target_count": agg["target_count"],
            }
        )

    top_downtime = (
        _pareto(dt_df["reason_code"], dt_df["duration_min"], top_n=6) if not dt_df.empty else []
    )

    summary.update(
        {
            "total_energy_kwh": round(total_kwh, 1),
            "idle_energy_kwh": round(idle_kwh, 1),
            "kwh_per_good_unit": kwh_per_good,
            "idle_energy_share_pct": idle_share,
            "estimated_energy_cost_inr": round(total_kwh * settings.energy_tariff_inr_per_kwh, 0),
            "mttr_min": mttr_min,
            "mtbf_min": mtbf_min,
            "open_anomalies": open_anomalies,
            "open_work_orders": open_wos,
            "overdue_work_orders": overdue_wos,
            "machine_count": len(machines),
        }
    )

    return {
        "has_data": True,
        "is_simulated": has_simulated,
        "summary": summary,
        "machine_grid": machine_grid,
        "daily_oee_trend": daily_trend,
        "top_downtime_causes": top_downtime,
        "data_quality_warnings": warnings,
        "tariff_inr_per_kwh": settings.energy_tariff_inr_per_kwh,
    }


def get_production_analytics(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    machine_id: int | None = None,
    line_id: int | None = None,
    shift: str | None = None,
) -> dict[str, Any]:
    runs_df = _load_runs_df(db, start_date, end_date, machine_id, line_id, shift)
    dt_df = _load_downtime_df(db, start_date, end_date, machine_id, line_id)
    if runs_df.empty:
        return {
            "has_data": False,
            "is_simulated": False,
            "totals": {},
            "by_machine": [],
            "by_shift": [],
            "daily_trend": [],
            "downtime_by_category": [],
            "downtime_pareto": [],
        }

    by_machine = []
    for (_, mcode, mname), grp in runs_df.groupby(["machine_id", "machine_code", "machine_name"], sort=True):
        agg = _aggregate_oee_group(grp)
        by_machine.append({"machine_code": mcode, "machine_name": mname, **agg})

    by_shift = []
    for sh, grp in runs_df.groupby("shift", sort=True):
        agg = _aggregate_oee_group(grp)
        by_shift.append({"shift": sh, **agg})

    daily = []
    for dt_key, grp in runs_df.groupby("run_date", sort=True):
        agg = _aggregate_oee_group(grp)
        daily.append({"date": dt_key, **agg})

    dt_by_cat = (
        _pareto(dt_df["category"], dt_df["duration_min"], top_n=8) if not dt_df.empty else []
    )
    dt_pareto = (
        _pareto(dt_df["reason_code"], dt_df["duration_min"], top_n=10) if not dt_df.empty else []
    )

    return {
        "has_data": True,
        "is_simulated": bool(runs_df["is_simulated"].any()),
        "totals": _aggregate_oee_group(runs_df),
        "by_machine": sorted(by_machine, key=lambda x: x["oee_pct"]),
        "by_shift": by_shift,
        "daily_trend": daily,
        "downtime_by_category": dt_by_cat,
        "downtime_pareto": dt_pareto,
    }


def get_quality_analytics(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    machine_id: int | None = None,
    line_id: int | None = None,
    shift: str | None = None,
) -> dict[str, Any]:
    runs_df = _load_runs_df(db, start_date, end_date, machine_id, line_id, shift)
    def_df = _load_defects_df(db, start_date, end_date, machine_id, line_id, shift)

    if runs_df.empty and def_df.empty:
        return {
            "has_data": False,
            "is_simulated": False,
            "summary": {},
            "defect_pareto": [],
            "by_category": [],
            "by_machine": [],
            "daily_trend": [],
            "shift_comparison": [],
        }

    total_produced = int(runs_df["total_count"].sum()) if not runs_df.empty else 0
    total_reject = int(runs_df["reject_count"].sum()) if not runs_df.empty else 0
    total_rework = int(runs_df["rework_count"].sum()) if not runs_df.empty else 0
    logged_defects = int(def_df["quantity"].sum()) if not def_df.empty else 0
    scrap_logged = (
        int(def_df.loc[def_df["disposition"] == "scrap", "quantity"].sum()) if not def_df.empty else 0
    )
    rework_logged = (
        int(def_df.loc[def_df["disposition"] == "rework", "quantity"].sum()) if not def_df.empty else 0
    )

    by_machine = []
    if not runs_df.empty:
        for (mid, mcode, mname), grp in runs_df.groupby(["machine_id", "machine_code", "machine_name"]):
            t = int(grp["total_count"].sum())
            rj = int(grp["reject_count"].sum())
            rw = int(grp["rework_count"].sum())
            by_machine.append(
                {
                    "machine_id": int(mid),
                    "machine_code": mcode,
                    "machine_name": mname,
                    "total_count": t,
                    "reject_count": rj,
                    "rework_count": rw,
                    "defect_rate_pct": _safe_pct(rj + rw, t),
                    "fpy_pct": _safe_pct(max(0, t - rj - rw), t),
                }
            )

    daily = []
    if not runs_df.empty:
        for dt_key, grp in runs_df.groupby("run_date", sort=True):
            t = int(grp["total_count"].sum())
            rj = int(grp["reject_count"].sum())
            rw = int(grp["rework_count"].sum())
            daily.append(
                {
                    "date": dt_key,
                    "reject_count": rj,
                    "rework_count": rw,
                    "defect_rate_pct": _safe_pct(rj + rw, t),
                    "fpy_pct": _safe_pct(max(0, t - rj - rw), t),
                }
            )

    shift_cmp = []
    if not runs_df.empty:
        for sh, grp in runs_df.groupby("shift", sort=True):
            t = int(grp["total_count"].sum())
            rj = int(grp["reject_count"].sum())
            rw = int(grp["rework_count"].sum())
            shift_cmp.append(
                {
                    "shift": sh,
                    "total_count": t,
                    "reject_count": rj,
                    "rework_count": rw,
                    "defect_rate_pct": _safe_pct(rj + rw, t),
                }
            )

    is_sim = bool(
        (not runs_df.empty and runs_df["is_simulated"].any())
        or (not def_df.empty and def_df["is_simulated"].any())
    )

    return {
        "has_data": True,
        "is_simulated": is_sim,
        "summary": {
            "total_produced": total_produced,
            "total_reject": total_reject,
            "total_rework": total_rework,
            "logged_defect_events_qty": logged_defects,
            "scrap_logged_qty": scrap_logged,
            "rework_logged_qty": rework_logged,
            "defect_rate_pct": _safe_pct(total_reject + total_rework, total_produced),
            "fpy_pct": _safe_pct(max(0, total_produced - total_reject - total_rework), total_produced),
        },
        "defect_pareto": (
            _pareto(def_df["defect_code"], def_df["quantity"], top_n=10) if not def_df.empty else []
        ),
        "by_category": (
            _pareto(def_df["defect_category"], def_df["quantity"], top_n=8) if not def_df.empty else []
        ),
        "by_machine": sorted(by_machine, key=lambda x: x["defect_rate_pct"], reverse=True),
        "daily_trend": daily,
        "shift_comparison": shift_cmp,
    }


def get_energy_analytics(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    machine_id: int | None = None,
    line_id: int | None = None,
    shift: str | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    tariff = settings.energy_tariff_inr_per_kwh
    runs_df = _load_runs_df(db, start_date, end_date, machine_id, line_id, shift)
    energy_df = _load_energy_df(db, start_date, end_date, machine_id, line_id, shift)

    if energy_df.empty:
        return {
            "has_data": False,
            "is_simulated": False,
            "summary": {},
            "by_machine": [],
            "daily_trend": [],
            "by_shift": [],
            "tariff_inr_per_kwh": tariff,
        }

    total_kwh = float(energy_df["energy_kwh"].sum())
    running_kwh = float(energy_df.loc[energy_df["run_state"] == "running", "energy_kwh"].sum())
    idle_kwh = float(energy_df.loc[energy_df["run_state"] == "idle", "energy_kwh"].sum())
    avg_pf = float(np.nanmean(energy_df["power_factor"].to_numpy(dtype=float)))
    peak_kw = float(energy_df["peak_power_kw"].max())
    good_units = int(runs_df["good_count"].sum()) if not runs_df.empty else 0

    good_by_machine = (
        runs_df.groupby("machine_id")["good_count"].sum().to_dict() if not runs_df.empty else {}
    )
    by_machine = []
    for (mid, mcode, mname), grp in energy_df.groupby(["machine_id", "machine_code", "machine_name"]):
        tot = float(grp["energy_kwh"].sum())
        run_e = float(grp.loc[grp["run_state"] == "running", "energy_kwh"].sum())
        idl_e = float(grp.loc[grp["run_state"] == "idle", "energy_kwh"].sum())
        g_units = int(good_by_machine.get(mid, 0))
        by_machine.append(
            {
                "machine_id": int(mid),
                "machine_code": mcode,
                "machine_name": mname,
                "total_kwh": round(tot, 1),
                "running_kwh": round(run_e, 1),
                "idle_kwh": round(idl_e, 1),
                "idle_share_pct": _safe_pct(idl_e, tot),
                "good_units": g_units,
                "kwh_per_good_unit": round(tot / g_units, 3) if g_units > 0 else 0.0,
                "avg_power_factor": round(float(grp["power_factor"].mean()), 3),
                "estimated_cost_inr": round(tot * tariff, 0),
            }
        )

    good_by_date = (
        runs_df.groupby("run_date")["good_count"].sum().to_dict() if not runs_df.empty else {}
    )
    daily = []
    for dt_key, grp in energy_df.groupby("dt_date", sort=True):
        tot = float(grp["energy_kwh"].sum())
        run_e = float(grp.loc[grp["run_state"] == "running", "energy_kwh"].sum())
        idl_e = float(grp.loc[grp["run_state"] == "idle", "energy_kwh"].sum())
        g_units = int(good_by_date.get(dt_key, 0))
        daily.append(
            {
                "date": dt_key,
                "total_kwh": round(tot, 1),
                "running_kwh": round(run_e, 1),
                "idle_kwh": round(idl_e, 1),
                "kwh_per_good_unit": round(tot / g_units, 3) if g_units > 0 else 0.0,
            }
        )

    by_shift = []
    for sh, grp in energy_df.groupby("shift", sort=True):
        tot = float(grp["energy_kwh"].sum())
        idl_e = float(grp.loc[grp["run_state"] == "idle", "energy_kwh"].sum())
        by_shift.append(
            {
                "shift": sh,
                "total_kwh": round(tot, 1),
                "idle_kwh": round(idl_e, 1),
                "idle_share_pct": _safe_pct(idl_e, tot),
            }
        )

    return {
        "has_data": True,
        "is_simulated": bool(energy_df["is_simulated"].any()),
        "tariff_inr_per_kwh": tariff,
        "summary": {
            "total_kwh": round(total_kwh, 1),
            "running_kwh": round(running_kwh, 1),
            "idle_kwh": round(idle_kwh, 1),
            "idle_share_pct": _safe_pct(idle_kwh, total_kwh),
            "kwh_per_good_unit": round(total_kwh / good_units, 3) if good_units > 0 else 0.0,
            "avg_power_factor": round(avg_pf, 3),
            "peak_power_kw": round(peak_kw, 1),
            "estimated_cost_inr": round(total_kwh * tariff, 0),
            "estimated_idle_waste_inr": round(idle_kwh * tariff, 0),
        },
        "by_machine": sorted(by_machine, key=lambda x: x["total_kwh"], reverse=True),
        "daily_trend": daily,
        "by_shift": by_shift,
    }
