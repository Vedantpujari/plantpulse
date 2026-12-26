"""Validated CSV ingestion pipeline for brownfield (non-connected) MSME shift logs.

Supports preview/validation without modifying the DB, plus atomic/partial commit with
row-level error reporting saved into ImportJob.
"""

import io
import json
from datetime import date, datetime
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.models import (
    DefectLog,
    DowntimeEvent,
    EnergyReading,
    ImportJob,
    Machine,
    ProductionRun,
)

TEMPLATES: dict[str, dict[str, Any]] = {
    "production_runs": {
        "columns": [
            "machine_code",
            "run_date",
            "shift",
            "part_code",
            "planned_time_min",
            "operating_time_min",
            "ideal_cycle_time_sec",
            "total_count",
            "good_count",
            "reject_count",
            "rework_count",
            "target_count",
            "operator_code",
            "notes",
        ],
        "sample_csv": (
            "machine_code,run_date,shift,part_code,planned_time_min,operating_time_min,"
            "ideal_cycle_time_sec,total_count,good_count,reject_count,rework_count,"
            "target_count,operator_code,notes\n"
            "CNC-01,2026-12-26,A,BRK-410,450,410,45,515,500,10,5,540,OP-11,Normal batch\n"
        ),
    },
    "downtime_events": {
        "columns": [
            "machine_code",
            "started_at",
            "ended_at",
            "category",
            "reason_code",
            "description",
            "is_planned",
        ],
        "sample_csv": (
            "machine_code,started_at,ended_at,category,reason_code,description,is_planned\n"
            "CNC-02,2026-12-26 10:15:00,2026-12-26 10:42:00,breakdown,TOOL_BREAK,Carbide insert snapped,false\n"
        ),
    },
    "defect_logs": {
        "columns": [
            "machine_code",
            "logged_at",
            "shift",
            "lot_code",
            "defect_code",
            "defect_category",
            "quantity",
            "disposition",
            "inspector_note",
        ],
        "sample_csv": (
            "machine_code,logged_at,shift,lot_code,defect_code,defect_category,quantity,disposition,inspector_note\n"
            "CNC-02,2026-12-26 11:30:00,A,LOT-26A,OD_OVERSIZE,dimensional,7,scrap,Bore +0.06mm out of spec\n"
        ),
    },
    "energy_readings": {
        "columns": [
            "machine_code",
            "recorded_at",
            "shift",
            "run_state",
            "energy_kwh",
            "avg_power_kw",
            "peak_power_kw",
            "power_factor",
        ],
        "sample_csv": (
            "machine_code,recorded_at,shift,run_state,energy_kwh,avg_power_kw,peak_power_kw,power_factor\n"
            "FURN-01,2026-12-26 14:00:00,A,idle,42.5,21.2,26.0,0.88\n"
        ),
    },
}

VALID_SHIFTS = {"A", "B", "C"}
VALID_DT_CATEGORIES = {
    "breakdown",
    "changeover",
    "material_shortage",
    "minor_stop",
    "planned_pm",
    "quality_hold",
}
VALID_DEFECT_CATEGORIES = {
    "dimensional",
    "surface_finish",
    "burr_flash",
    "hardness",
    "assembly",
    "other",
}
VALID_RUN_STATES = {"running", "idle", "off"}


def _parse_bool(raw: Any) -> bool:
    return str(raw).strip().lower() in {"1", "true", "yes", "y"}


def _parse_dt(raw: Any) -> datetime:
    ts = pd.to_datetime(raw, errors="raise")
    return ts.to_pydatetime().replace(tzinfo=None)


def _validate_dataframe(
    db: Session,
    dataset_type: str,
    df: pd.DataFrame,
    is_simulated: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    machines = {m.code.upper(): m for m in db.query(Machine).all()}
    required = [
        c
        for c in TEMPLATES[dataset_type]["columns"]
        if c not in {"notes", "description", "inspector_note", "operator_code", "is_planned"}
    ]
    missing_cols = [c for c in required if c not in df.columns]
    if missing_cols:
        return [], [{"row": 0, "error": f"Missing required CSV columns: {', '.join(missing_cols)}"}]

    valid_records: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # +1 header, +1 for 1-indexing
        try:
            mcode = str(row["machine_code"]).strip().upper()
            machine = machines.get(mcode)
            if not machine:
                raise ValueError(f"Unknown machine_code '{mcode}'.")

            if dataset_type == "production_runs":
                rdate = date.fromisoformat(str(row["run_date"]).strip()[:10])
                shift = str(row["shift"]).strip().upper()
                if shift not in VALID_SHIFTS:
                    raise ValueError(f"Invalid shift '{shift}'. Use A, B, or C.")
                planned = float(row["planned_time_min"])
                operating = float(row["operating_time_min"])
                if planned <= 0 or operating < 0 or operating > planned:
                    raise ValueError("Require planned_time_min > 0 and 0 <= operating_time_min <= planned_time_min.")
                cycle = float(row["ideal_cycle_time_sec"])
                if cycle <= 0:
                    raise ValueError("ideal_cycle_time_sec must be > 0.")
                total = int(float(row["total_count"]))
                good = int(float(row["good_count"]))
                reject = int(float(row["reject_count"]))
                rework = int(float(row["rework_count"]))
                target = int(float(row["target_count"]))
                if min(total, good, reject, rework, target) < 0:
                    raise ValueError("Counts must be non-negative.")
                if good + reject + rework > total:
                    raise ValueError("good_count + reject_count + rework_count cannot exceed total_count.")
                valid_records.append(
                    {
                        "machine_id": machine.id,
                        "machine_code": machine.code,
                        "run_date": rdate,
                        "shift": shift,
                        "part_code": str(row["part_code"]).strip(),
                        "planned_time_min": planned,
                        "operating_time_min": operating,
                        "ideal_cycle_time_sec": cycle,
                        "total_count": total,
                        "good_count": good,
                        "reject_count": reject,
                        "rework_count": rework,
                        "target_count": target,
                        "operator_code": str(row.get("operator_code", "OP-01")).strip() or "OP-01",
                        "source_type": "simulated_stream" if is_simulated else "manual_csv",
                        "is_simulated": is_simulated,
                        "notes": None if pd.isna(row.get("notes")) else str(row.get("notes")).strip(),
                    }
                )

            elif dataset_type == "downtime_events":
                started = _parse_dt(row["started_at"])
                ended = _parse_dt(row["ended_at"])
                dur = round((ended - started).total_seconds() / 60.0, 2)
                if dur <= 0:
                    raise ValueError("ended_at must be after started_at.")
                cat = str(row["category"]).strip().lower()
                if cat not in VALID_DT_CATEGORIES:
                    raise ValueError(f"Invalid category '{cat}'.")
                valid_records.append(
                    {
                        "machine_id": machine.id,
                        "machine_code": machine.code,
                        "started_at": started,
                        "ended_at": ended,
                        "duration_min": dur,
                        "category": cat,
                        "reason_code": str(row["reason_code"]).strip().upper(),
                        "description": None if pd.isna(row.get("description")) else str(row.get("description")).strip(),
                        "is_planned": _parse_bool(row.get("is_planned", False)) or cat == "planned_pm",
                        "source_type": "simulated_stream" if is_simulated else "manual_csv",
                        "is_simulated": is_simulated,
                    }
                )

            elif dataset_type == "defect_logs":
                logged = _parse_dt(row["logged_at"])
                shift = str(row["shift"]).strip().upper()
                if shift not in VALID_SHIFTS:
                    raise ValueError(f"Invalid shift '{shift}'.")
                dcat = str(row["defect_category"]).strip().lower()
                if dcat not in VALID_DEFECT_CATEGORIES:
                    raise ValueError(f"Invalid defect_category '{dcat}'.")
                qty = int(float(row["quantity"]))
                if qty <= 0:
                    raise ValueError("quantity must be > 0.")
                disp = str(row["disposition"]).strip().lower()
                if disp not in {"scrap", "rework"}:
                    raise ValueError("disposition must be 'scrap' or 'rework'.")
                valid_records.append(
                    {
                        "machine_id": machine.id,
                        "machine_code": machine.code,
                        "logged_at": logged,
                        "shift": shift,
                        "lot_code": str(row["lot_code"]).strip(),
                        "defect_code": str(row["defect_code"]).strip().upper(),
                        "defect_category": dcat,
                        "quantity": qty,
                        "disposition": disp,
                        "inspector_note": None
                        if pd.isna(row.get("inspector_note"))
                        else str(row.get("inspector_note")).strip(),
                        "source_type": "simulated_stream" if is_simulated else "manual_csv",
                        "is_simulated": is_simulated,
                    }
                )

            elif dataset_type == "energy_readings":
                rec_at = _parse_dt(row["recorded_at"])
                shift = str(row["shift"]).strip().upper()
                if shift not in VALID_SHIFTS:
                    raise ValueError(f"Invalid shift '{shift}'.")
                rstate = str(row["run_state"]).strip().lower()
                if rstate not in VALID_RUN_STATES:
                    raise ValueError("run_state must be 'running', 'idle', or 'off'.")
                ekwh = float(row["energy_kwh"])
                avg_kw = float(row["avg_power_kw"])
                peak_kw = float(row["peak_power_kw"])
                pf = float(row["power_factor"])
                if ekwh < 0 or avg_kw < 0 or peak_kw < 0:
                    raise ValueError("Energy/power readings must be non-negative.")
                if not (0.0 < pf <= 1.0):
                    raise ValueError("power_factor must be in (0, 1].")
                valid_records.append(
                    {
                        "machine_id": machine.id,
                        "machine_code": machine.code,
                        "recorded_at": rec_at,
                        "shift": shift,
                        "run_state": rstate,
                        "energy_kwh": ekwh,
                        "avg_power_kw": avg_kw,
                        "peak_power_kw": peak_kw,
                        "power_factor": pf,
                        "source_type": "simulated_stream" if is_simulated else "manual_csv",
                        "is_simulated": is_simulated,
                    }
                )
        except Exception as exc:
            errors.append({"row": row_num, "error": str(exc)})

    return valid_records, errors


def _serialize_preview(rec: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for k, v in rec.items():
        if isinstance(v, (date, datetime)):
            out[k] = v.isoformat()
        else:
            out[k] = v
    return out


def process_csv_upload(
    db: Session,
    filename: str,
    dataset_type: str,
    raw_bytes: bytes,
    uploaded_by_id: int | None,
    commit: bool = False,
    is_simulated: bool = False,
) -> dict[str, Any]:
    if dataset_type not in TEMPLATES:
        raise ValueError(f"Unsupported dataset_type '{dataset_type}'.")

    try:
        df = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise ValueError(f"Could not parse CSV file: {exc}")

    df.columns = [str(c).strip() for c in df.columns]
    valid_records, errors = _validate_dataframe(db, dataset_type, df, is_simulated=is_simulated)

    if not commit:
        return {
            "filename": filename,
            "dataset_type": dataset_type,
            "committed": False,
            "total_rows": len(df),
            "valid_rows": len(valid_records),
            "error_rows": len(errors),
            "errors": errors[:50],
            "preview": [_serialize_preview(r) for r in valid_records[:10]],
        }

    job_status = (
        "completed"
        if valid_records and not errors
        else ("partial" if valid_records and errors else "failed")
    )
    job = ImportJob(
        filename=filename,
        dataset_type=dataset_type,
        uploaded_by_id=uploaded_by_id,
        status=job_status,
        total_rows=len(df),
        valid_rows=len(valid_records),
        error_rows=len(errors),
        errors_json=json.dumps(errors[:50]),
        is_simulated=is_simulated,
    )
    db.add(job)
    db.flush()

    inserted = 0
    for rec in valid_records:
        data = {k: v for k, v in rec.items() if k != "machine_code"}
        data["import_job_id"] = job.id
        if dataset_type == "production_runs":
            # Upsert-like idempotency on (machine_id, run_date, shift)
            existing = (
                db.query(ProductionRun)
                .filter(
                    ProductionRun.machine_id == data["machine_id"],
                    ProductionRun.run_date == data["run_date"],
                    ProductionRun.shift == data["shift"],
                )
                .first()
            )
            if existing:
                for key, val in data.items():
                    setattr(existing, key, val)
            else:
                db.add(ProductionRun(**data))
            inserted += 1
        elif dataset_type == "downtime_events":
            db.add(DowntimeEvent(**data))
            inserted += 1
        elif dataset_type == "defect_logs":
            db.add(DefectLog(**data))
            inserted += 1
        elif dataset_type == "energy_readings":
            db.add(EnergyReading(**data))
            inserted += 1

    db.commit()
    return {
        "import_job_id": job.id,
        "filename": filename,
        "dataset_type": dataset_type,
        "committed": True,
        "status": job_status,
        "total_rows": len(df),
        "valid_rows": inserted,
        "error_rows": len(errors),
        "errors": errors[:50],
    }
