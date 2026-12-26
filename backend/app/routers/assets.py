import json
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Anomaly,
    DefectLog,
    DowntimeEvent,
    EnergyReading,
    Line,
    Machine,
    Plant,
    ProductionRun,
    User,
    WorkOrder,
)
from app.schemas import LineOut, MachineOut, MachineThresholdUpdate, PlantOut
from app.security import get_current_user, require_roles
from app.services.kpi_service import (
    compute_run_oee,
    get_energy_analytics,
    get_production_analytics,
    get_quality_analytics,
)

router = APIRouter(prefix="/api", tags=["Plants & Assets"])


@router.get("/plants", response_model=list[PlantOut])
def list_plants(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PlantOut]:
    return [PlantOut.model_validate(p) for p in db.query(Plant).all()]


@router.get("/lines", response_model=list[LineOut])
def list_lines(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LineOut]:
    return [LineOut.model_validate(ln) for ln in db.query(Line).order_by(Line.code).all()]


@router.get("/machines", response_model=list[MachineOut])
def list_machines(
    line_id: int | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MachineOut]:
    q = db.query(Machine, Line).join(Line, Machine.line_id == Line.id)
    if line_id:
        q = q.filter(Machine.line_id == line_id)
    rows = q.order_by(Machine.code).all()
    result = []
    for m, ln in rows:
        item = MachineOut.model_validate(m)
        item.line_code = ln.code
        item.line_name = ln.name
        result.append(item)
    return result


@router.patch("/machines/{machine_id}", response_model=MachineOut)
def update_machine_thresholds(
    machine_id: int,
    payload: MachineThresholdUpdate,
    _user: User = Depends(require_roles("owner", "production_manager", "maintenance_engineer")),
    db: Session = Depends(get_db),
) -> MachineOut:
    machine = db.get(Machine, machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(machine, field, value)
    db.commit()
    db.refresh(machine)
    ln = db.get(Line, machine.line_id)
    out = MachineOut.model_validate(machine)
    out.line_code = ln.code if ln else None
    out.line_name = ln.name if ln else None
    return out


@router.get("/machines/{machine_id}/detail")
def get_machine_detail(
    machine_id: int,
    days: int = Query(default=21, ge=1, le=90),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    machine = db.get(Machine, machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found.")
    ln = db.get(Line, machine.line_id)
    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)

    m_out = MachineOut.model_validate(machine)
    m_out.line_code = ln.code if ln else None
    m_out.line_name = ln.name if ln else None

    prod = get_production_analytics(db, start_date=start_date, end_date=end_date, machine_id=machine_id)
    qual = get_quality_analytics(db, start_date=start_date, end_date=end_date, machine_id=machine_id)
    energy = get_energy_analytics(db, start_date=start_date, end_date=end_date, machine_id=machine_id)

    recent_runs = (
        db.query(ProductionRun)
        .filter(ProductionRun.machine_id == machine_id)
        .order_by(ProductionRun.run_date.desc(), ProductionRun.shift.desc())
        .limit(15)
        .all()
    )
    runs_list = []
    for r in recent_runs:
        oee = compute_run_oee(
            r.planned_time_min,
            r.operating_time_min,
            r.ideal_cycle_time_sec,
            r.total_count,
            r.good_count,
        )
        runs_list.append(
            {
                "id": r.id,
                "run_date": r.run_date.isoformat(),
                "shift": r.shift,
                "part_code": r.part_code,
                "total_count": r.total_count,
                "good_count": r.good_count,
                "reject_count": r.reject_count,
                "rework_count": r.rework_count,
                "operating_time_min": r.operating_time_min,
                "planned_time_min": r.planned_time_min,
                "is_simulated": r.is_simulated,
                **oee,
            }
        )

    anomalies = (
        db.query(Anomaly)
        .filter(Anomaly.machine_id == machine_id)
        .order_by(Anomaly.detected_at.desc())
        .limit(10)
        .all()
    )
    wos = (
        db.query(WorkOrder)
        .filter(WorkOrder.machine_id == machine_id)
        .order_by(WorkOrder.created_at.desc())
        .limit(10)
        .all()
    )
    dts = (
        db.query(DowntimeEvent)
        .filter(DowntimeEvent.machine_id == machine_id)
        .order_by(DowntimeEvent.started_at.desc())
        .limit(12)
        .all()
    )
    defs = (
        db.query(DefectLog)
        .filter(DefectLog.machine_id == machine_id)
        .order_by(DefectLog.logged_at.desc())
        .limit(12)
        .all()
    )
    en_logs = (
        db.query(EnergyReading)
        .filter(EnergyReading.machine_id == machine_id)
        .order_by(EnergyReading.recorded_at.desc())
        .limit(12)
        .all()
    )

    return {
        "machine": m_out.model_dump(),
        "production": prod,
        "quality": qual,
        "energy": energy,
        "recent_runs": runs_list,
        "recent_downtime": [
            {
                "id": d.id,
                "started_at": d.started_at.isoformat(),
                "duration_min": d.duration_min,
                "category": d.category,
                "reason_code": d.reason_code,
                "description": d.description,
                "is_simulated": d.is_simulated,
            }
            for d in dts
        ],
        "recent_defects": [
            {
                "id": df.id,
                "logged_at": df.logged_at.isoformat(),
                "shift": df.shift,
                "defect_code": df.defect_code,
                "defect_category": df.defect_category,
                "quantity": df.quantity,
                "disposition": df.disposition,
                "is_simulated": df.is_simulated,
            }
            for df in defs
        ],
        "recent_energy": [
            {
                "id": e.id,
                "recorded_at": e.recorded_at.isoformat(),
                "shift": e.shift,
                "run_state": e.run_state,
                "energy_kwh": e.energy_kwh,
                "avg_power_kw": e.avg_power_kw,
                "power_factor": e.power_factor,
                "is_simulated": e.is_simulated,
            }
            for e in en_logs
        ],
        "anomalies": [
            {
                "id": a.id,
                "anomaly_type": a.anomaly_type,
                "severity": a.severity,
                "status": a.status,
                "metric_name": a.metric_name,
                "observed_value": a.observed_value,
                "threshold_value": a.threshold_value,
                "explanation": a.explanation,
                "evidence": json.loads(a.evidence_json or "{}"),
                "is_simulated": a.is_simulated,
            }
            for a in anomalies
        ],
        "work_orders": [
            {
                "id": w.id,
                "wo_number": w.wo_number,
                "title": w.title,
                "status": w.status,
                "priority": w.priority,
                "wo_type": w.wo_type,
                "root_cause_code": w.root_cause_code,
                "downtime_min": w.downtime_min,
                "created_at": w.created_at.isoformat(),
            }
            for w in wos
        ],
    }
