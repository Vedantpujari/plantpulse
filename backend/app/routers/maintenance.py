from datetime import date, datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Anomaly, Machine, User, WorkOrder
from app.schemas import WorkOrderCreate, WorkOrderOut, WorkOrderUpdate
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/work-orders", tags=["Maintenance CMMS"])


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _serialize_wo(db: Session, wo: WorkOrder, m: Machine) -> WorkOrderOut:
    assignee = db.get(User, wo.assigned_to_id) if wo.assigned_to_id else None
    out = WorkOrderOut.model_validate(wo)
    out.machine_code = m.code
    out.machine_name = m.name
    out.assignee_name = assignee.full_name if assignee else None
    return out


def _next_wo_number(db: Session) -> str:
    idx = db.query(WorkOrder).count() + 1
    candidate = f"WO-{date.today().year}-{idx:04d}"
    while db.query(WorkOrder).filter(WorkOrder.wo_number == candidate).first():
        idx += 1
        candidate = f"WO-{date.today().year}-{idx:04d}"
    return candidate


@router.get("", response_model=list[WorkOrderOut])
def list_work_orders(
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    machine_id: int | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WorkOrderOut]:
    q = db.query(WorkOrder, Machine).join(Machine, WorkOrder.machine_id == Machine.id)
    if status_filter:
        q = q.filter(WorkOrder.status == status_filter)
    if priority:
        q = q.filter(WorkOrder.priority == priority)
    if machine_id:
        q = q.filter(WorkOrder.machine_id == machine_id)
    rows = q.order_by(WorkOrder.created_at.desc(), WorkOrder.id.desc()).all()
    return [_serialize_wo(db, wo, m) for wo, m in rows]


@router.get("/summary")
def work_order_summary(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    wos = db.query(WorkOrder).all()
    counts = {"open": 0, "assigned": 0, "in_progress": 0, "resolved": 0, "verified": 0}
    total_cost = 0.0
    overdue = 0
    mttr_samples: list[float] = []
    for wo in wos:
        counts[wo.status] = counts.get(wo.status, 0) + 1
        total_cost += wo.estimated_cost_inr
        if wo.status in {"open", "assigned", "in_progress"} and wo.due_date and wo.due_date < date.today():
            overdue += 1
        if wo.status in {"resolved", "verified"} and wo.downtime_min > 0:
            mttr_samples.append(wo.downtime_min)
    avg_resolution_dt = round(sum(mttr_samples) / len(mttr_samples), 1) if mttr_samples else 0.0
    return {
        "total": len(wos),
        "by_status": counts,
        "overdue_count": overdue,
        "avg_downtime_per_wo_min": avg_resolution_dt,
        "total_estimated_cost_inr": round(total_cost, 0),
    }


@router.post("", response_model=WorkOrderOut, status_code=status.HTTP_201_CREATED)
def create_work_order(
    payload: WorkOrderCreate,
    current_user: User = Depends(require_roles("owner", "production_manager", "maintenance_engineer")),
    db: Session = Depends(get_db),
) -> WorkOrderOut:
    machine = db.get(Machine, payload.machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found.")
    wo = WorkOrder(
        wo_number=_next_wo_number(db),
        machine_id=payload.machine_id,
        anomaly_id=payload.anomaly_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        wo_type=payload.wo_type,
        priority=payload.priority,
        status="assigned" if payload.assigned_to_id else "open",
        created_by_id=current_user.id,
        assigned_to_id=payload.assigned_to_id,
        due_date=payload.due_date,
        downtime_min=payload.downtime_min,
        estimated_cost_inr=payload.estimated_cost_inr,
    )
    if payload.anomaly_id:
        anom = db.get(Anomaly, payload.anomaly_id)
        if anom:
            anom.status = "work_order_created"
    db.add(wo)
    db.commit()
    db.refresh(wo)
    return _serialize_wo(db, wo, machine)


@router.patch("/{wo_id}", response_model=WorkOrderOut)
def update_work_order(
    wo_id: int,
    payload: WorkOrderUpdate,
    _user: User = Depends(require_roles("owner", "production_manager", "maintenance_engineer")),
    db: Session = Depends(get_db),
) -> WorkOrderOut:
    wo = db.get(WorkOrder, wo_id)
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found.")
    updates = payload.model_dump(exclude_unset=True)
    new_status = updates.get("status")

    # Enforce meaningful root-cause capture on resolution
    if new_status == "resolved":
        rc = updates.get("root_cause_code", wo.root_cause_code)
        res = updates.get("resolution_summary", wo.resolution_summary)
        if not rc or not res:
            raise HTTPException(
                status_code=422,
                detail="Resolving a work order requires both root_cause_code and resolution_summary.",
            )
        if wo.resolved_at is None:
            wo.resolved_at = _utcnow()
        # Close linked anomaly when WO resolves
        if wo.anomaly_id:
            anom = db.get(Anomaly, wo.anomaly_id)
            if anom and anom.status != "resolved":
                anom.status = "resolved"

    if new_status == "in_progress" and wo.started_at is None:
        wo.started_at = _utcnow()

    if new_status == "verified":
        if wo.status not in {"resolved", "verified"}:
            raise HTTPException(
                status_code=422,
                detail="Work order must be resolved before it can be verified.",
            )
        if wo.verified_at is None:
            wo.verified_at = _utcnow()

    for field, val in updates.items():
        setattr(wo, field, val)

    db.commit()
    db.refresh(wo)
    machine = db.get(Machine, wo.machine_id)
    return _serialize_wo(db, wo, machine)
