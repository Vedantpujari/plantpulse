from datetime import date, datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


RoleType = Literal["owner", "production_manager", "maintenance_engineer", "quality_inspector"]
ShiftType = Literal["A", "B", "C"]
MachineStatusType = Literal["running", "idle", "breakdown", "maintenance", "offline"]
DataSourceType = Literal["manual_csv", "simulated_stream", "api_gateway"]
WorkOrderStatusType = Literal["open", "assigned", "in_progress", "resolved", "verified"]
PriorityType = Literal["low", "medium", "high", "critical"]
WorkOrderType = Literal["corrective", "preventive", "condition_based", "inspection"]


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=4, max_length=128)


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: RoleType = "production_manager"

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        clean = v.strip().lower()
        if "@" not in clean or "." not in clean.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return clean


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PlantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    location: str
    industry_type: str
    currency: str


class LineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    plant_id: int
    code: str
    name: str
    product_family: str


class MachineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    line_id: int
    line_code: str | None = None
    line_name: str | None = None
    code: str
    name: str
    machine_type: str
    status: str
    ideal_cycle_time_sec: float
    rated_power_kw: float
    data_source_type: str
    is_simulated: bool
    install_year: int
    criticality: str
    oee_target_pct: float
    defect_rate_threshold_pct: float
    energy_kwh_unit_threshold: float
    minor_stop_threshold_count: int


class MachineThresholdUpdate(BaseModel):
    status: MachineStatusType | None = None
    oee_target_pct: float | None = Field(default=None, ge=10.0, le=100.0)
    defect_rate_threshold_pct: float | None = Field(default=None, ge=0.1, le=50.0)
    energy_kwh_unit_threshold: float | None = Field(default=None, ge=0.01, le=100.0)
    minor_stop_threshold_count: int | None = Field(default=None, ge=1, le=50)


class ProductionRunCreate(BaseModel):
    machine_id: int
    run_date: date
    shift: ShiftType
    part_code: str = Field(..., min_length=1, max_length=64)
    planned_time_min: float = Field(..., gt=0, le=720)
    operating_time_min: float = Field(..., ge=0, le=720)
    ideal_cycle_time_sec: float = Field(..., gt=0, le=3600)
    total_count: int = Field(..., ge=0)
    good_count: int = Field(..., ge=0)
    reject_count: int = Field(default=0, ge=0)
    rework_count: int = Field(default=0, ge=0)
    target_count: int = Field(..., ge=0)
    operator_code: str = Field(default="OP-01", max_length=40)
    source_type: DataSourceType = "manual_csv"
    is_simulated: bool = False
    notes: str | None = None


class ProductionRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: int
    machine_code: str | None = None
    run_date: date
    shift: str
    part_code: str
    planned_time_min: float
    operating_time_min: float
    ideal_cycle_time_sec: float
    total_count: int
    good_count: int
    reject_count: int
    rework_count: int
    target_count: int
    operator_code: str
    source_type: str
    is_simulated: bool
    notes: str | None = None
    availability_pct: float = 0.0
    performance_pct: float = 0.0
    quality_pct: float = 0.0
    oee_pct: float = 0.0


class DowntimeEventCreate(BaseModel):
    machine_id: int
    production_run_id: int | None = None
    started_at: datetime
    ended_at: datetime
    category: Literal[
        "breakdown", "changeover", "material_shortage", "minor_stop", "planned_pm", "quality_hold"
    ]
    reason_code: str = Field(..., min_length=2, max_length=40)
    description: str | None = None
    is_planned: bool = False
    source_type: DataSourceType = "manual_csv"
    is_simulated: bool = False


class DowntimeEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: int
    machine_code: str | None = None
    started_at: datetime
    ended_at: datetime
    duration_min: float
    category: str
    reason_code: str
    description: str | None = None
    is_planned: bool
    source_type: str
    is_simulated: bool


class DefectLogCreate(BaseModel):
    machine_id: int
    production_run_id: int | None = None
    logged_at: datetime
    shift: ShiftType
    lot_code: str = Field(..., min_length=2, max_length=48)
    defect_code: str = Field(..., min_length=2, max_length=48)
    defect_category: Literal[
        "dimensional", "surface_finish", "burr_flash", "hardness", "assembly", "other"
    ]
    quantity: int = Field(..., gt=0)
    disposition: Literal["scrap", "rework"] = "scrap"
    inspector_note: str | None = None
    source_type: DataSourceType = "manual_csv"
    is_simulated: bool = False


class DefectLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: int
    machine_code: str | None = None
    logged_at: datetime
    shift: str
    lot_code: str
    defect_code: str
    defect_category: str
    quantity: int
    disposition: str
    inspector_note: str | None = None
    source_type: str
    is_simulated: bool


class EnergyReadingCreate(BaseModel):
    machine_id: int
    production_run_id: int | None = None
    recorded_at: datetime
    shift: ShiftType
    run_state: Literal["running", "idle", "off"] = "running"
    energy_kwh: float = Field(..., ge=0)
    avg_power_kw: float = Field(..., ge=0)
    peak_power_kw: float = Field(..., ge=0)
    power_factor: float = Field(default=0.92, gt=0, le=1.0)
    source_type: DataSourceType = "manual_csv"
    is_simulated: bool = False


class EnergyReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: int
    machine_code: str | None = None
    recorded_at: datetime
    shift: str
    run_state: str
    energy_kwh: float
    avg_power_kw: float
    peak_power_kw: float
    power_factor: float
    source_type: str
    is_simulated: bool


class AnomalyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: int
    machine_code: str | None = None
    machine_name: str | None = None
    detected_at: datetime
    window_start: date
    window_end: date
    shift: str | None = None
    anomaly_type: str
    severity: str
    status: str
    metric_name: str
    observed_value: float
    expected_baseline: float
    threshold_value: float
    deviation_pct: float
    z_score: float | None = None
    formula_used: str
    explanation: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    data_quality_note: str
    suggested_action: str
    is_simulated: bool
    linked_work_order_id: int | None = None
    linked_wo_number: str | None = None


class AnomalyStatusUpdate(BaseModel):
    status: Literal["open", "acknowledged", "resolved", "dismissed"]


class CreateWOFromAnomalyRequest(BaseModel):
    title: str | None = Field(default=None, max_length=160)
    priority: PriorityType | None = None
    wo_type: WorkOrderType = "condition_based"
    assigned_to_id: int | None = None
    due_date: date | None = None
    notes: str | None = None


class WorkOrderCreate(BaseModel):
    machine_id: int
    anomaly_id: int | None = None
    title: str = Field(..., min_length=3, max_length=160)
    description: str = Field(..., min_length=3)
    wo_type: WorkOrderType = "corrective"
    priority: PriorityType = "medium"
    assigned_to_id: int | None = None
    due_date: date | None = None
    downtime_min: float = Field(default=0.0, ge=0)
    estimated_cost_inr: float = Field(default=0.0, ge=0)


class WorkOrderUpdate(BaseModel):
    status: WorkOrderStatusType | None = None
    priority: PriorityType | None = None
    assigned_to_id: int | None = None
    root_cause_code: str | None = Field(default=None, max_length=64)
    resolution_summary: str | None = None
    spare_parts_note: str | None = None
    downtime_min: float | None = Field(default=None, ge=0)
    estimated_cost_inr: float | None = Field(default=None, ge=0)
    post_fix_oee_pct: float | None = Field(default=None, ge=0, le=100)
    verification_note: str | None = None
    due_date: date | None = None


class WorkOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    wo_number: str
    machine_id: int
    machine_code: str | None = None
    machine_name: str | None = None
    anomaly_id: int | None = None
    title: str
    description: str
    wo_type: str
    priority: str
    status: str
    created_by_id: int | None = None
    assigned_to_id: int | None = None
    assignee_name: str | None = None
    root_cause_code: str | None = None
    resolution_summary: str | None = None
    spare_parts_note: str | None = None
    downtime_min: float
    estimated_cost_inr: float
    pre_fix_oee_pct: float | None = None
    post_fix_oee_pct: float | None = None
    verification_note: str | None = None
    due_date: date | None = None
    created_at: datetime
    started_at: datetime | None = None
    resolved_at: datetime | None = None
    verified_at: datetime | None = None
    updated_at: datetime


class ImportJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    dataset_type: str
    status: str
    total_rows: int
    valid_rows: int
    error_rows: int
    errors: list[dict[str, Any]] = Field(default_factory=list)
    is_simulated: bool
    created_at: datetime
