from app.models import ProductionRun
from app.services.import_service import process_csv_upload


def test_csv_preview_validates_rows_without_committing(db_session):
    csv_bytes = (
        "machine_code,run_date,shift,part_code,planned_time_min,operating_time_min,"
        "ideal_cycle_time_sec,total_count,good_count,reject_count,rework_count,"
        "target_count,operator_code,notes\n"
        "CNC-01,2026-12-30,A,BRK-410,450,400,45,500,490,6,4,520,OP-99,Valid row\n"
        "UNKNOWN-99,2026-12-30,A,BRK-410,450,400,45,500,490,6,4,520,OP-99,Bad machine\n"
        "CNC-01,2026-12-30,Z,BRK-410,450,400,45,500,490,6,4,520,OP-99,Bad shift\n"
        "CNC-01,2026-12-30,B,BRK-410,450,500,45,500,490,6,4,520,OP-99,Op > planned\n"
        "CNC-01,2026-12-30,C,BRK-410,450,400,45,100,90,10,5,120,OP-99,Sum > total\n"
    ).encode("utf-8")

    before = db_session.query(ProductionRun).count()
    preview = process_csv_upload(
        db=db_session,
        filename="test.csv",
        dataset_type="production_runs",
        raw_bytes=csv_bytes,
        uploaded_by_id=None,
        commit=False,
        is_simulated=False,
    )
    after = db_session.query(ProductionRun).count()
    assert after == before  # preview must NOT write to DB
    assert preview["total_rows"] == 5
    assert preview["valid_rows"] == 1
    assert preview["error_rows"] == 4


def test_csv_commit_persists_valid_rows_and_tracks_partial_status(db_session):
    csv_bytes = (
        "machine_code,run_date,shift,part_code,planned_time_min,operating_time_min,"
        "ideal_cycle_time_sec,total_count,good_count,reject_count,rework_count,"
        "target_count,operator_code,notes\n"
        "LAT-01,2026-12-31,A,SHF-105,450,420,60,390,380,6,4,400,OP-CSV,Imported manual log\n"
        "BAD-01,2026-12-31,A,SHF-105,450,420,60,390,380,6,4,400,OP-CSV,Should error\n"
    ).encode("utf-8")

    res = process_csv_upload(
        db=db_session,
        filename="shift_log.csv",
        dataset_type="production_runs",
        raw_bytes=csv_bytes,
        uploaded_by_id=None,
        commit=True,
        is_simulated=False,
    )
    assert res["committed"] is True
    assert res["status"] == "partial"
    assert res["valid_rows"] == 1
    assert res["error_rows"] == 1
    row = db_session.query(ProductionRun).filter(ProductionRun.part_code == "SHF-105", ProductionRun.operator_code == "OP-CSV").first()
    assert row is not None
    assert row.is_simulated is False
    assert row.source_type == "manual_csv"
