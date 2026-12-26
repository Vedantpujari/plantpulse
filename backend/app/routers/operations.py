from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    DefectLog,
    DowntimeEvent,
    EnergyReading,
    Machine,
    ProductionRun,
    User,
)
from app.schemas import (
    DefectLogCreate,
    DefectLogOut,
    DowntimeEventCreate,
    DowntimeEventOut,
    EnergyReadingCreate,
    EnergyReadingOut,
    ProductionRunCreate,
    ProductionRunOut,
)
from app.security import get_current_user, require_roles
from app.services.kpi_service import compute_run_oee, get_overview_kpis

router = APIRouter(prefix="/api", tags=["Operations"])


@router.get("/overview")
def overview(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    line_id: int | None = Query(default=None),
    shift: str | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_overview_kpis(db, start_date=start_date, end_date=end_date, line_id=line_id, shift=shift)


@router.get("/production-runs", response_model=list[ProductionRunOut])
def list_production_runs(
    machine_id: int | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    shift: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProductionRunOut]:
    q = db.query(ProductionRun, Machine).join(Machine, ProductionRun.machine_id == Machine.id)
    if machine_id:
        q = q.filter(ProductionRun.machine_id == machine_id)
    if start_date:
        q = q.filter(ProductionRun.run_date >= start_date)
    if end_date:
        q = q.filter(ProductionRun.run_date <= end_date)
    if shift:
        q = q.filter(ProductionRun.shift == shift)
    rows = q.order_by(ProductionRun.run_date.desc(), ProductionRun.shift.desc()).limit(limit).all()
    results = []
    for r, m in rows:
        out = ProductionRunOut.model_validate(r)
        out.machine_code = m.code
        oee = compute_run_oee(
            r.planned_time_min,
            r.operating_time_min,
            r.ideal_cycle_time_sec,
            r.total_count,
            r.good_count,
        )
        out.availability_pct = oee["availability_pct"]
        out.performance_pct = oee["performance_pct"]
        out.quality_pct = oee["quality_pct"]
        out.oee_pct = oee["oee_pct"]
        results.append(out)
    return results


@router.post("/production-runs", response_model=ProductionRunOut, status_code=status.HTTP_201_CREATED)
def create_production_run(
    payload: ProductionRunCreate,
    _user: User = Depends(require_roles("owner", "production_manager")),
    db: Session = Depends(get_db),
) -> ProductionRunOut:
    machine = db.get(Machine, payload.machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found.")
    if payload.operating_time_min > payload.planned_time_min:
        raise HTTPException(status_code=422, detail="operating_time_min cannot exceed planned_time_min.")
    if payload.good_count + payload.reject_count + payload.rework_count > payload.total_count:
        raise HTTPException(
            status_code=422,
            detail="good_count + reject_count + rework_count cannot exceed total_count.",
        )
    existing = (
        db.query(ProductionRun)
        .filter(
            ProductionRun.machine_id == payload.machine_id,
            ProductionRun.run_date == payload.run_date,
            ProductionRun.shift == payload.shift,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="A production run already exists for this machine, date, and shift.",
        )
    run = ProductionRun(**payload.model_dump())
    db.add(run)
    db.commit()
    db.refresh(run)
    out = ProductionRunOut.model_validate(run)
    out.machine_code = machine.code
    oee = compute_run_oee(
        run.planned_time_min,
        run.operating_time_min,
        run.ideal_cycle_time_sec,
        run.total_count,
        run.good_count,
    )
    out.availability_pct = oee["availability_pct"]
    out.performance_pct = oee["performance_pct"]
    out.quality_pct = oee["quality_pct"]
    out.oee_pct = oee["oee_pct"]
    return out


@router.get("/downtime", response_model=list[DowntimeEventOut])
def list_downtime(
    machine_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DowntimeEventOut]:
    q = db.query(DowntimeEvent, Machine).join(Machine, DowntimeEvent.machine_id == Machine.id)
    if machine_id:
        q = q.filter(DowntimeEvent.machine_id == machine_id)
    rows = q.order_by(DowntimeEvent.started_at.desc()).limit(limit).all()
    results = []
    for d, m in rows:
        out = DowntimeEventOut.model_validate(d)
        out.machine_code = m.code
        results.append(out)
    return results


@router.post("/downtime", response_model=DowntimeEventOut, status_code=status.HTTP_201_CREATED)
def create_downtime(
    payload: DowntimeEventCreate,
    _user: User = Depends(require_roles("owner", "production_manager", "maintenance_engineer")),
    db: Session = Depends(get_db),
) -> DowntimeEventOut:
    machine = db.get(Machine, payload.machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found.")
    duration_min = round((payload.ended_at - payload.started_at).total_seconds() / 60.0, 2)
    if duration_min <= 0:
        raise HTTPException(status_code=422, detail="ended_at must be strictly after started_at.")
    ev = DowntimeEvent(
        **payload.model_dump(),
        duration_min=duration_min,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    out = DowntimeEventOut.model_validate(ev)
    out.machine_code = machine.code
    return out


@router.get("/defects", response_model=list[DefectLogOut])
def list_defects(
    machine_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DefectLogOut]:
    q = db.query(DefectLog, Machine).join(Machine, DefectLog.machine_id == Machine.id)
    if machine_id:
        q = q.filter(DefectLog.machine_id == machine_id)
    rows = q.order_by(DefectLog.logged_at.desc()).limit(limit).all()
    results = []
    for d, m in rows:
        out = DefectLogOut.model_validate(d)
        out.machine_code = m.code
        results.append(out)
    return results


@router.post("/defects", response_model=DefectLogOut, status_code=status.HTTP_201_CREATED)
def create_defect(
    payload: DefectLogCreate,
    _user: User = Depends(require_roles("owner", "production_manager", "quality_inspector")),
    db: Session = Depends(get_db),
) -> DefectLogOut:
    machine = db.get(Machine, payload.machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found.")
    ev = DefectLog(**payload.model_dump())
    db.add(ev)
    db.commit()
    db.refresh(ev)
    out = DefectLogOut.model_validate(ev)
    out.machine_code = machine.code
    return out


@router.get("/energy", response_model=list[EnergyReadingOut])
def list_energy(
    machine_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EnergyReadingOut]:
    q = db.query(EnergyReading, Machine).join(Machine, EnergyReading.machine_id == Machine.id)
    if machine_id:
        q = q.filter(EnergyReading.machine_id == machine_id)
    rows = q.order_by(EnergyReading.recorded_at.desc()).limit(limit).all()
    results = []
    for e, m in rows:
        out = EnergyReadingOut.model_validate(e)
        out.machine_code = m.code
        results.append(out)
    return results


@router.post("/energy", response_model=EnergyReadingOut, status_code=status.HTTP_201_CREATED)
def create_energy(
    payload: EnergyReadingCreate,
    _user: User = Depends(require_roles("owner", "production_manager", "maintenance_engineer")),
    db: Session = Depends(get_db),
) -> EnergyReadingOut:
    machine = db.get(Machine, payload.machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found.")
    ev = EnergyReading(**payload.model_dump())
    db.add(ev)
    db.commit()
    db.refresh(ev)
    out = EnergyReadingOut.model_validate(ev)
    out.machine_code = machine.code
    return out
