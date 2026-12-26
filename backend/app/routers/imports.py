import json
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import ImportJob, User
from app.schemas import ImportJobOut
from app.security import get_current_user, require_roles
from app.seed import seed_simulated_plant
from app.services.import_service import TEMPLATES, process_csv_upload

router = APIRouter(prefix="/api/imports", tags=["CSV Import & Simulation"])


@router.get("/templates")
def list_templates(_user: User = Depends(get_current_user)) -> dict[str, Any]:
    return {k: {"columns": v["columns"]} for k, v in TEMPLATES.items()}


@router.get("/templates/{dataset_type}/download", response_class=PlainTextResponse)
def download_template(dataset_type: str) -> PlainTextResponse:
    if dataset_type not in TEMPLATES:
        raise HTTPException(status_code=404, detail="Unknown template dataset_type.")
    return PlainTextResponse(
        content=TEMPLATES[dataset_type]["sample_csv"],
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="template_{dataset_type}.csv"'},
    )


@router.post("/upload")
async def upload_csv(
    dataset_type: str = Form(...),
    commit: bool = Form(default=False),
    is_simulated: bool = Form(default=False),
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("owner", "production_manager", "quality_inspector", "maintenance_engineer")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV file exceeds 5 MB limit.")
    try:
        return process_csv_upload(
            db=db,
            filename=file.filename or "upload.csv",
            dataset_type=dataset_type,
            raw_bytes=raw,
            uploaded_by_id=current_user.id,
            commit=commit,
            is_simulated=is_simulated,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/history", response_model=list[ImportJobOut])
def import_history(
    limit: int = Query(default=25, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ImportJobOut]:
    jobs = db.query(ImportJob).order_by(ImportJob.created_at.desc()).limit(limit).all()
    return [
        ImportJobOut(
            id=j.id,
            filename=j.filename,
            dataset_type=j.dataset_type,
            status=j.status,
            total_rows=j.total_rows,
            valid_rows=j.valid_rows,
            error_rows=j.error_rows,
            errors=json.loads(j.errors_json or "[]"),
            is_simulated=j.is_simulated,
            created_at=j.created_at,
        )
        for j in jobs
    ]


@router.post("/seed-simulated")
def reset_simulated_demo(
    days: int = Query(default=21, ge=7, le=60),
    _user: User = Depends(require_roles("owner")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Reset and regenerate clearly labeled SIMULATED demo data (Owner role only)."""
    if get_settings().disable_demo_reset:
        raise HTTPException(
            status_code=403,
            detail="Demo database reset is disabled in public hosted mode.",
        )
    stats = seed_simulated_plant(db, days=days, force=True)
    return {
        "message": f"Regenerated {days} days of SIMULATED demo data (not real factory telemetry).",
        "is_simulated": True,
        "stats": stats,
    }
