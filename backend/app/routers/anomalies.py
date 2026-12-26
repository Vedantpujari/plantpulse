import json
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Anomaly, Machine, WorkOrder, User
from app.schemas import AnomalyOut, AnomalyStatusUpdate, CreateWOFromAnomalyRequest, WorkOrderOut
from app.security import get_current_user, require_roles
from app.services.anomaly_service import run_anomaly_detection

router = APIRouter(prefix="/api/anomalies", tags=["Explainable Anomalies"])


def _serialize_anomaly(db: Session, a: Anomaly, m: Machine) -> AnomalyOut:
    linked = (
        db.query(WorkOrder)
        .filter(WorkOrder.anomaly_id == a.id)
        .order_by(WorkOrder.created_at.desc())
        .first()
    )
    return AnomalyOut(
        id=a.id,
        machine_id=a.machine_id,
        machine_code=m.code,
        machine_name=m.name,
        detected_at=a.detected_at,
        window_start=a.window_start,
        window_end=a.window_end,
        shift=a.shift,
        anomaly_type=a.anomaly_type,
        severity=a.severity,
        status=a.status,
        metric_name=a.metric_name,
        observed_value=a.observed_value,
        expected_baseline=a.expected_baseline,
        threshold_value=a.threshold_value,
        deviation_pct=a.deviation_pct,
        z_score=a.z_score,
        formula_used=a.formula_used,
        explanation=a.explanation,
        evidence=json.loads(a.evidence_json or "{}"),
        data_quality_note=a.data_quality_note,
        suggested_action=a.suggested_action,
        is_simulated=a.is_simulated,
        linked_work_order_id=linked.id if linked else None,
        linked_wo_number=linked.wo_number if linked else None,
    )


@router.get("", response_model=list[AnomalyOut])
def list_anomalies(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    machine_id: int | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AnomalyOut]:
    q = db.query(Anomaly, Machine).join(Machine, Anomaly.machine_id == Machine.id)
    if status_filter:
        q = q.filter(Anomaly.status == status_filter)
    if severity:
        q = q.filter(Anomaly.severity == severity)
    if machine_id:
        q = q.filter(Anomaly.machine_id == machine_id)
    rows = q.order_by(Anomaly.detected_at.desc(), Anomaly.id.desc()).all()
    return [_serialize_anomaly(db, a, m) for a, m in rows]


@router.post("/detect")
def trigger_detection(
    lookback_days: int = Query(default=3, ge=1, le=30),
    machine_id: int | None = Query(default=None),
    _user: User = Depends(require_roles("owner", "production_manager", "maintenance_engineer", "quality_inspector")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return run_anomaly_detection(db, lookback_days=lookback_days, machine_id=machine_id)


@router.patch("/{anomaly_id}/status", response_model=AnomalyOut)
def update_anomaly_status(
    anomaly_id: int,
    payload: AnomalyStatusUpdate,
    _user: User = Depends(require_roles("owner", "production_manager", "maintenance_engineer", "quality_inspector")),
    db: Session = Depends(get_db),
) -> AnomalyOut:
    anom = db.get(Anomaly, anomaly_id)
    if not anom:
        raise HTTPException(status_code=404, detail="Anomaly not found.")
    anom.status = payload.status
    db.commit()
    db.refresh(anom)
    machine = db.get(Machine, anom.machine_id)
    return _serialize_anomaly(db, anom, machine)


@router.post("/{anomaly_id}/create-work-order", response_model=WorkOrderOut, status_code=status.HTTP_201_CREATED)
def create_work_order_from_anomaly(
    anomaly_id: int,
    payload: CreateWOFromAnomalyRequest,
    current_user: User = Depends(require_roles("owner", "production_manager", "maintenance_engineer")),
    db: Session = Depends(get_db),
) -> WorkOrderOut:
    anom = db.get(Anomaly, anomaly_id)
    if not anom:
        raise HTTPException(status_code=404, detail="Anomaly not found.")
    machine = db.get(Machine, anom.machine_id)
    count = db.query(WorkOrder).count() + 1
    wo_num = f"WO-{date.today().year}-{count:04d}"
    while db.query(WorkOrder).filter(WorkOrder.wo_number == wo_num).first():
        count += 1
        wo_num = f"WO-{date.today().year}-{count:04d}"

    priority = payload.priority or (anom.severity if anom.severity in {"low", "medium", "high", "critical"} else "high")
    title = payload.title or f"Investigate {anom.anomaly_type.replace('_', ' ')} on {machine.code}"
    desc = (
        f"{anom.explanation}\n\n"
        f"Formula: {anom.formula_used}\n"
        f"Suggested action: {anom.suggested_action}\n"
        f"Data note: {anom.data_quality_note}"
    )
    if payload.notes:
        desc += f"\n\nTriage notes: {payload.notes}"

    wo = WorkOrder(
        wo_number=wo_num,
        machine_id=machine.id,
        anomaly_id=anom.id,
        title=title[:160],
        description=desc,
        wo_type=payload.wo_type,
        priority=priority,
        status="assigned" if payload.assigned_to_id else "open",
        created_by_id=current_user.id,
        assigned_to_id=payload.assigned_to_id,
        due_date=payload.due_date or (date.today() + timedelta(days=1 if priority in {"high", "critical"} else 3)),
        pre_fix_oee_pct=anom.observed_value if anom.anomaly_type == "oee_drop" else None,
    )
    anom.status = "work_order_created"
    db.add(wo)
    db.commit()
    db.refresh(wo)
    assignee = db.get(User, wo.assigned_to_id) if wo.assigned_to_id else None
    out = WorkOrderOut.model_validate(wo)
    out.machine_code = machine.code
    out.machine_name = machine.name
    out.assignee_name = assignee.full_name if assignee else None
    return out
