from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    """Return naive UTC timestamp for consistent cross-DB behavior (SQLite & PostgreSQL)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(40), nullable=False, default="production_manager")
    # Roles: owner | production_manager | maintenance_engineer | quality_inspector
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Plant(Base):
    __tablename__ = "plants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    location: Mapped[str] = mapped_column(String(140), nullable=False)
    industry_type: Mapped[str] = mapped_column(String(100), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    lines: Mapped[list["Line"]] = relationship(back_populates="plant", cascade="all, delete-orphan")


class Line(Base):
    __tablename__ = "lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    product_family: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    plant: Mapped["Plant"] = relationship(back_populates="lines")
    machines: Mapped[list["Machine"]] = relationship(back_populates="line", cascade="all, delete-orphan")


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    line_id: Mapped[int] = mapped_column(ForeignKey("lines.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    machine_type: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="running", nullable=False)
    # running | idle | breakdown | maintenance | offline
    ideal_cycle_time_sec: Mapped[float] = mapped_column(Float, nullable=False)
    rated_power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    data_source_type: Mapped[str] = mapped_column(String(32), default="simulated_stream", nullable=False)
    # manual_csv | simulated_stream | api_gateway
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    install_year: Mapped[int] = mapped_column(Integer, default=2016, nullable=False)
    criticality: Mapped[str] = mapped_column(String(20), default="high", nullable=False)
    # Configurable transparent rule thresholds per machine
    oee_target_pct: Mapped[float] = mapped_column(Float, default=75.0, nullable=False)
    defect_rate_threshold_pct: Mapped[float] = mapped_column(Float, default=3.5, nullable=False)
    energy_kwh_unit_threshold: Mapped[float] = mapped_column(Float, default=1.2, nullable=False)
    minor_stop_threshold_count: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    line: Mapped["Line"] = relationship(back_populates="machines")
    production_runs: Mapped[list["ProductionRun"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    downtime_events: Mapped[list["DowntimeEvent"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    defect_logs: Mapped[list["DefectLog"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    energy_readings: Mapped[list["EnergyReading"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    anomalies: Mapped[list["Anomaly"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    work_orders: Mapped[list["WorkOrder"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )


class ImportJob(Base):
    __tablename__ = "import_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    dataset_type: Mapped[str] = mapped_column(String(40), nullable=False)
    uploaded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False)  # completed | partial | failed
    total_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    errors_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class ProductionRun(Base):
    __tablename__ = "production_runs"
    __table_args__ = (
        UniqueConstraint("machine_id", "run_date", "shift", name="uq_machine_date_shift"),
        Index("ix_production_runs_date_machine", "run_date", "machine_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    run_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    shift: Mapped[str] = mapped_column(String(10), nullable=False)  # A | B | C
    part_code: Mapped[str] = mapped_column(String(64), nullable=False)
    planned_time_min: Mapped[float] = mapped_column(Float, nullable=False)
    operating_time_min: Mapped[float] = mapped_column(Float, nullable=False)
    ideal_cycle_time_sec: Mapped[float] = mapped_column(Float, nullable=False)
    total_count: Mapped[int] = mapped_column(Integer, nullable=False)
    good_count: Mapped[int] = mapped_column(Integer, nullable=False)
    reject_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rework_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    target_count: Mapped[int] = mapped_column(Integer, nullable=False)
    operator_code: Mapped[str] = mapped_column(String(40), default="OP-01", nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), default="manual_csv", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    import_job_id: Mapped[int | None] = mapped_column(ForeignKey("import_jobs.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    machine: Mapped["Machine"] = relationship(back_populates="production_runs")


class DowntimeEvent(Base):
    __tablename__ = "downtime_events"
    __table_args__ = (Index("ix_downtime_events_started_machine", "started_at", "machine_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    production_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("production_runs.id", ondelete="SET NULL"), nullable=True
    )
    started_at: Mapped[datetime] = mapped_column(DateTime, index=True, nullable=False)
    ended_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    duration_min: Mapped[float] = mapped_column(Float, nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    # breakdown | changeover | material_shortage | minor_stop | planned_pm | quality_hold
    reason_code: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_planned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), default="manual_csv", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    import_job_id: Mapped[int | None] = mapped_column(ForeignKey("import_jobs.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    machine: Mapped["Machine"] = relationship(back_populates="downtime_events")


class DefectLog(Base):
    __tablename__ = "defect_logs"
    __table_args__ = (Index("ix_defect_logs_logged_machine", "logged_at", "machine_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    production_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("production_runs.id", ondelete="SET NULL"), nullable=True
    )
    logged_at: Mapped[datetime] = mapped_column(DateTime, index=True, nullable=False)
    shift: Mapped[str] = mapped_column(String(10), nullable=False)
    lot_code: Mapped[str] = mapped_column(String(48), nullable=False)
    defect_code: Mapped[str] = mapped_column(String(48), nullable=False)
    defect_category: Mapped[str] = mapped_column(String(40), nullable=False)
    # dimensional | surface_finish | burr_flash | hardness | assembly | other
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    disposition: Mapped[str] = mapped_column(String(20), default="scrap", nullable=False)  # scrap | rework
    inspector_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[str] = mapped_column(String(32), default="manual_csv", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    import_job_id: Mapped[int | None] = mapped_column(ForeignKey("import_jobs.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    machine: Mapped["Machine"] = relationship(back_populates="defect_logs")


class EnergyReading(Base):
    __tablename__ = "energy_readings"
    __table_args__ = (Index("ix_energy_readings_recorded_machine", "recorded_at", "machine_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    production_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("production_runs.id", ondelete="SET NULL"), nullable=True
    )
    recorded_at: Mapped[datetime] = mapped_column(DateTime, index=True, nullable=False)
    shift: Mapped[str] = mapped_column(String(10), nullable=False)
    run_state: Mapped[str] = mapped_column(String(20), default="running", nullable=False)  # running | idle | off
    energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    avg_power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    peak_power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    power_factor: Mapped[float] = mapped_column(Float, default=0.92, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), default="manual_csv", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    import_job_id: Mapped[int | None] = mapped_column(ForeignKey("import_jobs.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    machine: Mapped["Machine"] = relationship(back_populates="energy_readings")


class Anomaly(Base):
    __tablename__ = "anomalies"
    __table_args__ = (Index("ix_anomalies_status_machine", "status", "machine_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True, nullable=False)
    window_start: Mapped[date] = mapped_column(Date, nullable=False)
    window_end: Mapped[date] = mapped_column(Date, nullable=False)
    shift: Mapped[str | None] = mapped_column(String(10), nullable=True)
    anomaly_type: Mapped[str] = mapped_column(String(48), nullable=False)
    # oee_drop | defect_spike | energy_per_unit_spike | idle_energy_waste | repeated_minor_stops | cycle_time_drift
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # low | medium | high | critical
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False)
    # open | acknowledged | work_order_created | resolved | dismissed
    metric_name: Mapped[str] = mapped_column(String(80), nullable=False)
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    expected_baseline: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False)
    deviation_pct: Mapped[float] = mapped_column(Float, nullable=False)
    z_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    formula_used: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    data_quality_note: Mapped[str] = mapped_column(String(255), nullable=False)
    suggested_action: Mapped[str] = mapped_column(Text, nullable=False)
    fingerprint: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    machine: Mapped["Machine"] = relationship(back_populates="anomalies")
    work_orders: Mapped[list["WorkOrder"]] = relationship(back_populates="anomaly")


class WorkOrder(Base):
    __tablename__ = "work_orders"
    __table_args__ = (Index("ix_work_orders_status_machine", "status", "machine_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    wo_number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    anomaly_id: Mapped[int | None] = mapped_column(ForeignKey("anomalies.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    wo_type: Mapped[str] = mapped_column(String(32), default="corrective", nullable=False)
    # corrective | preventive | condition_based | inspection
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    # low | medium | high | critical
    status: Mapped[str] = mapped_column(String(24), default="open", nullable=False)
    # open | assigned | in_progress | resolved | verified
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    assigned_to_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    root_cause_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolution_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    spare_parts_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    downtime_min: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_cost_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    pre_fix_oee_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    post_fix_oee_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    verification_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    machine: Mapped["Machine"] = relationship(back_populates="work_orders")
    anomaly: Mapped["Anomaly | None"] = relationship(back_populates="work_orders")
    assignee: Mapped["User | None"] = relationship(foreign_keys=[assigned_to_id])
    creator: Mapped["User | None"] = relationship(foreign_keys=[created_by_id])
