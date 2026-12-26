export type UserRole =
  | "owner"
  | "production_manager"
  | "maintenance_engineer"
  | "quality_inspector";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Line {
  id: number;
  plant_id: number;
  code: string;
  name: string;
  product_family: string;
}

export interface Machine {
  id: number;
  line_id: number;
  line_code: string | null;
  line_name: string | null;
  code: string;
  name: string;
  machine_type: string;
  status: "running" | "idle" | "breakdown" | "maintenance" | "offline";
  ideal_cycle_time_sec: number;
  rated_power_kw: number;
  data_source_type: "manual_csv" | "simulated_stream" | "api_gateway";
  is_simulated: boolean;
  install_year: number;
  criticality: string;
  oee_target_pct: number;
  defect_rate_threshold_pct: number;
  energy_kwh_unit_threshold: number;
  minor_stop_threshold_count: number;
}

export interface ParetoItem {
  label: string;
  value: number;
  share_pct: number;
  cumulative_pct: number;
}

export interface OverviewMachineItem {
  id: number;
  code: string;
  name: string;
  line_code: string;
  machine_type: string;
  status: string;
  data_source_type: string;
  is_simulated: boolean;
  oee_pct: number;
  oee_target_pct: number;
  defect_rate_pct: number;
  kwh_per_good_unit: number;
  open_anomalies: number;
  open_work_orders: number;
}

export interface OverviewResponse {
  has_data: boolean;
  is_simulated: boolean;
  summary: {
    oee_pct: number;
    availability_pct: number;
    performance_pct: number;
    quality_pct: number;
    good_count: number;
    target_count: number;
    attainment_pct: number;
    defect_rate_pct: number;
    fpy_pct?: number;
    downtime_min?: number;
    total_energy_kwh: number;
    idle_energy_kwh?: number;
    kwh_per_good_unit: number;
    idle_energy_share_pct: number;
    estimated_energy_cost_inr: number;
    mttr_min: number;
    mtbf_min: number;
    open_anomalies: number;
    open_work_orders: number;
    overdue_work_orders: number;
    machine_count: number;
  };
  machine_grid: OverviewMachineItem[];
  daily_oee_trend: Array<{
    date: string;
    oee_pct: number;
    availability_pct: number;
    performance_pct: number;
    quality_pct: number;
    good_count: number;
    target_count: number;
  }>;
  top_downtime_causes: ParetoItem[];
  data_quality_warnings: string[];
  tariff_inr_per_kwh: number;
}

export interface ProductionAnalytics {
  has_data: boolean;
  is_simulated: boolean;
  totals: Record<string, number>;
  by_machine: Array<Record<string, number | string>>;
  by_shift: Array<Record<string, number | string>>;
  daily_trend: Array<Record<string, number | string>>;
  downtime_by_category: ParetoItem[];
  downtime_pareto: ParetoItem[];
}

export interface QualityAnalytics {
  has_data: boolean;
  is_simulated: boolean;
  summary: {
    total_produced: number;
    total_reject: number;
    total_rework: number;
    logged_defect_events_qty: number;
    scrap_logged_qty: number;
    rework_logged_qty: number;
    defect_rate_pct: number;
    fpy_pct: number;
  };
  defect_pareto: ParetoItem[];
  by_category: ParetoItem[];
  by_machine: Array<{
    machine_id: number;
    machine_code: string;
    machine_name: string;
    total_count: number;
    reject_count: number;
    rework_count: number;
    defect_rate_pct: number;
    fpy_pct: number;
  }>;
  daily_trend: Array<{
    date: string;
    reject_count: number;
    rework_count: number;
    defect_rate_pct: number;
    fpy_pct: number;
  }>;
  shift_comparison: Array<{
    shift: string;
    total_count: number;
    reject_count: number;
    rework_count: number;
    defect_rate_pct: number;
  }>;
}

export interface EnergyAnalytics {
  has_data: boolean;
  is_simulated: boolean;
  tariff_inr_per_kwh: number;
  summary: {
    total_kwh: number;
    running_kwh: number;
    idle_kwh: number;
    idle_share_pct: number;
    kwh_per_good_unit: number;
    avg_power_factor: number;
    peak_power_kw: number;
    estimated_cost_inr: number;
    estimated_idle_waste_inr: number;
  };
  by_machine: Array<{
    machine_id: number;
    machine_code: string;
    machine_name: string;
    total_kwh: number;
    running_kwh: number;
    idle_kwh: number;
    idle_share_pct: number;
    good_units: number;
    kwh_per_good_unit: number;
    avg_power_factor: number;
    estimated_cost_inr: number;
  }>;
  daily_trend: Array<{
    date: string;
    total_kwh: number;
    running_kwh: number;
    idle_kwh: number;
    kwh_per_good_unit: number;
  }>;
  by_shift: Array<{
    shift: string;
    total_kwh: number;
    idle_kwh: number;
    idle_share_pct: number;
  }>;
}

export interface Anomaly {
  id: number;
  machine_id: number;
  machine_code: string | null;
  machine_name: string | null;
  detected_at: string;
  window_start: string;
  window_end: string;
  shift: string | null;
  anomaly_type: string;
  severity: "low" | "medium" | "high" | "critical";
  status: "open" | "acknowledged" | "work_order_created" | "resolved" | "dismissed";
  metric_name: string;
  observed_value: number;
  expected_baseline: number;
  threshold_value: number;
  deviation_pct: number;
  z_score: number | null;
  formula_used: string;
  explanation: string;
  evidence: Record<string, unknown>;
  data_quality_note: string;
  suggested_action: string;
  is_simulated: boolean;
  linked_work_order_id: number | null;
  linked_wo_number: string | null;
}

export interface WorkOrder {
  id: number;
  wo_number: string;
  machine_id: number;
  machine_code: string | null;
  machine_name: string | null;
  anomaly_id: number | null;
  title: string;
  description: string;
  wo_type: string;
  priority: "low" | "medium" | "high" | "critical";
  status: "open" | "assigned" | "in_progress" | "resolved" | "verified";
  created_by_id: number | null;
  assigned_to_id: number | null;
  assignee_name: string | null;
  root_cause_code: string | null;
  resolution_summary: string | null;
  spare_parts_note: string | null;
  downtime_min: number;
  estimated_cost_inr: number;
  pre_fix_oee_pct: number | null;
  post_fix_oee_pct: number | null;
  verification_note: string | null;
  due_date: string | null;
  created_at: string;
  started_at: string | null;
  resolved_at: string | null;
  verified_at: string | null;
  updated_at: string;
}

export interface WorkOrderSummary {
  total: number;
  by_status: Record<string, number>;
  overdue_count: number;
  avg_downtime_per_wo_min: number;
  total_estimated_cost_inr: number;
}

export interface ImportJob {
  id: number;
  filename: string;
  dataset_type: string;
  status: string;
  total_rows: number;
  valid_rows: number;
  error_rows: number;
  errors: Array<{ row: number; error: string }>;
  is_simulated: boolean;
  created_at: string;
}

export interface UploadResult {
  import_job_id?: number;
  filename: string;
  dataset_type: string;
  committed: boolean;
  status?: string;
  total_rows: number;
  valid_rows: number;
  error_rows: number;
  errors: Array<{ row: number; error: string }>;
  preview?: Array<Record<string, unknown>>;
}
