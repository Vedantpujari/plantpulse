import csv
import io
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    DefectLog,
    DowntimeEvent,
    EnergyReading,
    Machine,
    ProductionRun,
    User,
    WorkOrder,
)
from app.security import get_current_user
from app.services.kpi_service import (
    compute_run_oee,
    get_energy_analytics,
    get_production_analytics,
    get_quality_analytics,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Reports"])


@router.get("/production")
def production_analytics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    machine_id: int | None = Query(default=None),
    line_id: int | None = Query(default=None),
    shift: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_production_analytics(db, start_date, end_date, machine_id, line_id, shift)


@router.get("/quality")
def quality_analytics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    machine_id: int | None = Query(default=None),
    line_id: int | None = Query(default=None),
    shift: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_quality_analytics(db, start_date, end_date, machine_id, line_id, shift)


@router.get("/energy")
def energy_analytics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    machine_id: int | None = Query(default=None),
    line_id: int | None = Query(default=None),
    shift: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_energy_analytics(db, start_date, end_date, machine_id, line_id, shift)


@router.get("/reports/export")
def export_report_csv(
    dataset: str = Query(..., pattern="^(production_runs|downtime_events|defect_logs|energy_readings|work_orders)$"),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    buf = io.StringIO()
    writer = csv.writer(buf)

    if dataset == "production_runs":
        writer.writerow([
            "run_date", "shift", "machine_code", "part_code", "planned_time_min",
            "operating_time_min", "total_count", "good_count", "reject_count",
            "rework_count", "availability_pct", "performance_pct", "quality_pct",
            "oee_pct", "source_type", "is_simulated",
        ])
        q = db.query(ProductionRun, Machine).join(Machine, ProductionRun.machine_id == Machine.id)
        if start_date:
            q = q.filter(ProductionRun.run_date >= start_date)
        if end_date:
            q = q.filter(ProductionRun.run_date <= end_date)
        for r, m in q.order_by(ProductionRun.run_date.desc()).all():
            oee = compute_run_oee(
                r.planned_time_min, r.operating_time_min, r.ideal_cycle_time_sec, r.total_count, r.good_count
            )
            writer.writerow([
                r.run_date.isoformat(), r.shift, m.code, r.part_code, r.planned_time_min,
                r.operating_time_min, r.total_count, r.good_count, r.reject_count,
                r.rework_count, oee["availability_pct"], oee["performance_pct"],
                oee["quality_pct"], oee["oee_pct"], r.source_type, r.is_simulated,
            ])

    elif dataset == "downtime_events":
        writer.writerow([
            "started_at", "ended_at", "duration_min", "machine_code", "category",
            "reason_code", "is_planned", "description", "is_simulated",
        ])
        for d, m in db.query(DowntimeEvent, Machine).join(Machine, DowntimeEvent.machine_id == Machine.id).order_by(DowntimeEvent.started_at.desc()).all():
            writer.writerow([
                d.started_at.isoformat(), d.ended_at.isoformat(), d.duration_min,
                m.code, d.category, d.reason_code, d.is_planned, d.description or "", d.is_simulated,
            ])

    elif dataset == "defect_logs":
        writer.writerow([
            "logged_at", "shift", "machine_code", "lot_code", "defect_code",
            "defect_category", "quantity", "disposition", "inspector_note", "is_simulated",
        ])
        for d, m in db.query(DefectLog, Machine).join(Machine, DefectLog.machine_id == Machine.id).order_by(DefectLog.logged_at.desc()).all():
            writer.writerow([
                d.logged_at.isoformat(), d.shift, m.code, d.lot_code, d.defect_code,
                d.defect_category, d.quantity, d.disposition, d.inspector_note or "", d.is_simulated,
            ])

    elif dataset == "energy_readings":
        writer.writerow([
            "recorded_at", "shift", "machine_code", "run_state", "energy_kwh",
            "avg_power_kw", "peak_power_kw", "power_factor", "is_simulated",
        ])
        for e, m in db.query(EnergyReading, Machine).join(Machine, EnergyReading.machine_id == Machine.id).order_by(EnergyReading.recorded_at.desc()).all():
            writer.writerow([
                e.recorded_at.isoformat(), e.shift, m.code, e.run_state, e.energy_kwh,
                e.avg_power_kw, e.peak_power_kw, e.power_factor, e.is_simulated,
            ])

    elif dataset == "work_orders":
        writer.writerow([
            "wo_number", "machine_code", "title", "wo_type", "priority", "status",
            "root_cause_code", "downtime_min", "estimated_cost_inr", "pre_fix_oee_pct",
            "post_fix_oee_pct", "created_at", "resolved_at", "verified_at",
        ])
        for w, m in db.query(WorkOrder, Machine).join(Machine, WorkOrder.machine_id == Machine.id).order_by(WorkOrder.created_at.desc()).all():
            writer.writerow([
                w.wo_number, m.code, w.title, w.wo_type, w.priority, w.status,
                w.root_cause_code or "", w.downtime_min, w.estimated_cost_inr,
                w.pre_fix_oee_pct or "", w.post_fix_oee_pct or "",
                w.created_at.isoformat(),
                w.resolved_at.isoformat() if w.resolved_at else "",
                w.verified_at.isoformat() if w.verified_at else "",
            ])
    else:
        raise HTTPException(status_code=400, detail="Unsupported export dataset.")

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="plantpulse_{dataset}.csv"'},
    )
