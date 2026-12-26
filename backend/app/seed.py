"""Deterministic SIMULATED dataset generator for a fictional Pune auto-component MSME.

ALL OPERATIONAL RECORDS ARE EXPLICITLY TAGGED `is_simulated = True` and NEVER represent
real factory telemetry. The seeded scenarios intentionally exhibit realistic operational
patterns so users can test OEE calculation, explainable anomalies, energy intensity, and
closed-loop maintenance workflows immediately.
"""

from datetime import date, datetime, timedelta
import numpy as np
from sqlalchemy.orm import Session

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
from app.security import hash_password
from app.services.anomaly_service import run_anomaly_detection


DEMO_USERS = [
    ("owner@plantpulse.local", "Rajesh Kulkarni", "owner", "owner123"),
    ("prod@plantpulse.local", "Sneha Deshmukh", "production_manager", "prod123"),
    ("maint@plantpulse.local", "Vikram Patil", "maintenance_engineer", "maint123"),
    ("quality@plantpulse.local", "Ananya Joshi", "quality_inspector", "qual123"),
]


def ensure_users(db: Session) -> dict[str, User]:
    users_by_role: dict[str, User] = {}
    for email, name, role, pwd in DEMO_USERS:
        existing = db.query(User).filter(User.email == email).first()
        if not existing:
            existing = User(
                email=email,
                full_name=name,
                role=role,
                password_hash=hash_password(pwd),
                is_active=True,
            )
            db.add(existing)
            db.flush()
        users_by_role[role] = existing
    db.commit()
    return users_by_role


def seed_simulated_plant(db: Session, days: int = 21, force: bool = False) -> dict[str, int]:
    """Seed fictional Chakan MSME plant with clearly labeled SIMULATED data."""
    users = ensure_users(db)

    if db.query(Plant).first() and not force:
        return {"skipped": 1, "runs": 0, "anomalies": 0}

    if force:
        # Clear operational data for a clean simulated reset while keeping users
        for model in (WorkOrder, Anomaly, EnergyReading, DefectLog, DowntimeEvent, ProductionRun, Machine, Line, Plant):
            db.query(model).delete()
        db.commit()

    rng = np.random.default_rng(42)

    plant = Plant(
        code="SPC-PNQ-01",
        name="Sahyadri Precision Components [DEMO / SIMULATED]",
        location="Chakan Industrial Cluster, Pune, Maharashtra",
        industry_type="Tier-2 Automotive Machining & Stamping MSME (Simulated)",
        currency="INR",
    )
    db.add(plant)
    db.flush()

    line_mach = Line(
        plant_id=plant.id,
        code="LINE-A",
        name="CNC Machining Cell A",
        product_family="Brake Caliper Brackets & Shafts",
    )
    line_press = Line(
        plant_id=plant.id,
        code="LINE-B",
        name="Stamping & Heat-Treat Line B",
        product_family="Clutch Plates & Flange Rings",
    )
    db.add_all([line_mach, line_press])
    db.flush()

    machine_specs = [
        # (line, code, name, type, status, cycle_sec, rated_kw, source, year, crit, oee_t, def_t, sec_t, mstop_t, part)
        (line_mach, "CNC-01", "VMC-850 Turning Center #1", "CNC VMC", "running", 45.0, 18.0, "simulated_stream", 2021, "high", 76.0, 3.0, 0.90, 4, "BRK-410"),
        (line_mach, "CNC-02", "VMC-850 Turning Center #2", "CNC VMC", "idle", 46.0, 18.5, "simulated_stream", 2017, "critical", 75.0, 3.2, 0.95, 4, "BRK-412"),
        (line_mach, "LAT-01", "Legacy Turret Lathe #1", "Conventional Lathe", "running", 60.0, 9.5, "manual_csv", 2009, "medium", 70.0, 4.0, 0.70, 5, "SHF-105"),
        (line_press, "PRESS-01", "160T Hydraulic Stamping Press", "Hydraulic Press", "breakdown", 14.0, 32.0, "simulated_stream", 2014, "critical", 74.0, 3.5, 0.55, 4, "CLT-204"),
        (line_press, "FURN-01", "Batch Heat-Treat Furnace", "Electric Furnace", "running", 90.0, 58.0, "simulated_stream", 2015, "high", 72.0, 3.0, 2.20, 3, "FLG-309"),
        (line_press, "GRND-01", "Cylindrical Surface Grinder", "Surface Grinder", "maintenance", 38.0, 14.0, "manual_csv", 2011, "medium", 73.0, 3.2, 0.75, 4, "SHF-108"),
    ]

    machines: dict[str, Machine] = {}
    machine_parts: dict[str, str] = {}
    for ln, code, name, mtype, st, cyc, kw, src, yr, crit, oee_t, def_t, sec_t, ms_t, part in machine_specs:
        m = Machine(
            line_id=ln.id,
            code=code,
            name=name,
            machine_type=mtype,
            status=st,
            ideal_cycle_time_sec=cyc,
            rated_power_kw=kw,
            data_source_type=src,
            is_simulated=True,
            install_year=yr,
            criticality=crit,
            oee_target_pct=oee_t,
            defect_rate_threshold_pct=def_t,
            energy_kwh_unit_threshold=sec_t,
            minor_stop_threshold_count=ms_t,
        )
        db.add(m)
        db.flush()
        machines[code] = m
        machine_parts[code] = part

    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)
    shift_starts = {"A": 6, "B": 14, "C": 22}
    planned_min = 450.0  # 7.5h productive shift window excluding breaks

    defect_palette = [
        ("OD_OVERSIZE", "dimensional"),
        ("BORE_TAPER", "dimensional"),
        ("CHATTER_MARK", "surface_finish"),
        ("EDGE_BURR", "burr_flash"),
        ("WARPAGE", "hardness"),
        ("FIT_PLAY", "assembly"),
    ]
    dt_reasons = [
        ("breakdown", "SPINDLE_FAULT", "Spindle drive overload trip"),
        ("breakdown", "HYD_SEAL_LEAK", "Hydraulic pressure drop on ram cylinder"),
        ("changeover", "DIE_SETUP", "Fixture/die changeover and first-piece check"),
        ("material_shortage", "BLANK_WAIT", "Waiting for raw forging blanks"),
        ("minor_stop", "CHIP_JAM", "Swarf/chip accumulation sensor trip"),
        ("minor_stop", "FEEDER_STALL", "Auto-feeder alignment micro-stop"),
        ("planned_pm", "PM_LUBE", "Scheduled lubrication and filter check"),
    ]

    run_count = 0
    dt_count = 0
    def_count = 0
    en_count = 0

    for day_offset in range(days):
        cur_date = start_date + timedelta(days=day_offset)
        is_recent_window = day_offset >= days - 3

        for code, m in machines.items():
            for sh in ("A", "B", "C"):
                sh_start = datetime(cur_date.year, cur_date.month, cur_date.day, shift_starts[sh], 0, 0)
                part = machine_parts[code]

                # Intentional, realistic operational degradation in the last 3 days:
                # - CNC-02: tool wear -> cycle time drift + OD_OVERSIZE defect spike
                # - PRESS-01: repeated FEEDER_STALL minor stops + hydraulic breakdown
                # - FURN-01: elevated idle energy waste during waiting gaps
                downtime_loss = float(rng.uniform(22.0, 58.0))
                perf_factor = float(rng.uniform(0.84, 0.94))
                def_rate = float(rng.uniform(0.012, 0.028))
                idle_kwh_ratio = float(rng.uniform(0.06, 0.13))

                if code == "CNC-02" and is_recent_window:
                    perf_factor = float(rng.uniform(0.68, 0.76))
                    def_rate = float(rng.uniform(0.062, 0.095))
                    downtime_loss = float(rng.uniform(55.0, 95.0))
                elif code == "PRESS-01" and is_recent_window:
                    downtime_loss = float(rng.uniform(95.0, 145.0))
                    perf_factor = float(rng.uniform(0.76, 0.85))
                elif code == "FURN-01" and is_recent_window:
                    idle_kwh_ratio = float(rng.uniform(0.28, 0.39))
                    downtime_loss = float(rng.uniform(45.0, 75.0))
                elif code == "LAT-01":
                    # Legacy manual lathe naturally has slightly higher variance
                    perf_factor = float(rng.uniform(0.79, 0.89))
                    def_rate = float(rng.uniform(0.022, 0.042))
                elif code == "CNC-01":
                    perf_factor = float(rng.uniform(0.88, 0.96))
                    def_rate = float(rng.uniform(0.008, 0.018))

                # Slight B/C shift effect for realism
                if sh == "C":
                    perf_factor *= 0.97

                op_min = max(180.0, round(planned_min - downtime_loss, 1))
                ideal_capacity = int((op_min * 60.0) / m.ideal_cycle_time_sec)
                total_cnt = max(20, int(ideal_capacity * perf_factor))
                bad_cnt = max(0, int(round(total_cnt * def_rate)))
                reject_cnt = int(round(bad_cnt * 0.65))
                rework_cnt = bad_cnt - reject_cnt
                good_cnt = max(0, total_cnt - reject_cnt - rework_cnt)
                target_cnt = int((planned_min * 60.0 / m.ideal_cycle_time_sec) * 0.82)

                run = ProductionRun(
                    machine_id=m.id,
                    run_date=cur_date,
                    shift=sh,
                    part_code=part,
                    planned_time_min=planned_min,
                    operating_time_min=op_min,
                    ideal_cycle_time_sec=m.ideal_cycle_time_sec,
                    total_count=total_cnt,
                    good_count=good_cnt,
                    reject_count=reject_cnt,
                    rework_count=rework_cnt,
                    target_count=target_cnt,
                    operator_code=f"OP-{sh}{int(rng.integers(1, 5)):02d}",
                    source_type=m.data_source_type,
                    is_simulated=True,
                    notes="Simulated shift log" if m.data_source_type == "manual_csv" else "Simulated telemetry aggregate",
                )
                db.add(run)
                db.flush()
                run_count += 1

                # Downtime logs aligned to shift downtime
                if code == "PRESS-01" and is_recent_window:
                    # 2 minor stops per shift -> 6+ in recent window
                    for j in range(2):
                        st_dt = sh_start + timedelta(minutes=60 + j * 90)
                        db.add(
                            DowntimeEvent(
                                machine_id=m.id,
                                production_run_id=run.id,
                                started_at=st_dt,
                                ended_at=st_dt + timedelta(minutes=8),
                                duration_min=8.0,
                                category="minor_stop",
                                reason_code="FEEDER_STALL",
                                description="Auto-feeder jam micro-stop (simulated)",
                                is_planned=False,
                                source_type=m.data_source_type,
                                is_simulated=True,
                            )
                        )
                        dt_count += 1
                    rem = max(15.0, round(downtime_loss - 16.0, 1))
                    st_dt = sh_start + timedelta(minutes=220)
                    db.add(
                        DowntimeEvent(
                            machine_id=m.id,
                            production_run_id=run.id,
                            started_at=st_dt,
                            ended_at=st_dt + timedelta(minutes=rem),
                            duration_min=rem,
                            category="breakdown",
                            reason_code="HYD_SEAL_LEAK",
                            description="Hydraulic pressure drop on ram cylinder (simulated)",
                            is_planned=False,
                            source_type=m.data_source_type,
                            is_simulated=True,
                        )
                    )
                    dt_count += 1
                else:
                    if downtime_loss >= 35.0:
                        cat, rcode, desc = dt_reasons[int(rng.integers(0, len(dt_reasons)))]
                        if cat == "minor_stop":
                            dur = round(min(14.0, downtime_loss * 0.35), 1)
                        else:
                            dur = round(downtime_loss * 0.72, 1)
                        st_dt = sh_start + timedelta(minutes=int(rng.integers(30, 280)))
                        db.add(
                            DowntimeEvent(
                                machine_id=m.id,
                                production_run_id=run.id,
                                started_at=st_dt,
                                ended_at=st_dt + timedelta(minutes=dur),
                                duration_min=dur,
                                category=cat,
                                reason_code=rcode,
                                description=f"{desc} (simulated)",
                                is_planned=(cat == "planned_pm"),
                                source_type=m.data_source_type,
                                is_simulated=True,
                            )
                        )
                        dt_count += 1

                # Defect logs matching bad_cnt
                if bad_cnt > 0:
                    if code == "CNC-02" and is_recent_window:
                        dcode, dcat = "OD_OVERSIZE", "dimensional"
                    elif code == "FURN-01":
                        dcode, dcat = "WARPAGE", "hardness"
                    else:
                        dcode, dcat = defect_palette[int(rng.integers(0, len(defect_palette)))]
                    db.add(
                        DefectLog(
                            machine_id=m.id,
                            production_run_id=run.id,
                            logged_at=sh_start + timedelta(minutes=210),
                            shift=sh,
                            lot_code=f"LOT-{cur_date.strftime('%d%m')}{sh}",
                            defect_code=dcode,
                            defect_category=dcat,
                            quantity=bad_cnt,
                            disposition="scrap" if reject_cnt >= rework_cnt else "rework",
                            inspector_note="Simulated QA inspection log",
                            source_type=m.data_source_type,
                            is_simulated=True,
                        )
                    )
                    def_count += 1

                # Energy readings (running + idle)
                load_factor = float(rng.uniform(0.62, 0.80))
                if code == "CNC-02" and is_recent_window:
                    load_factor = float(rng.uniform(0.84, 0.96))  # Worn tool draws higher spindle current
                run_kwh = round((op_min / 60.0) * m.rated_power_kw * load_factor, 2)
                idle_kwh = round(run_kwh * idle_kwh_ratio / max(0.2, 1.0 - idle_kwh_ratio), 2)
                db.add(
                    EnergyReading(
                        machine_id=m.id,
                        production_run_id=run.id,
                        recorded_at=sh_start + timedelta(minutes=180),
                        shift=sh,
                        run_state="running",
                        energy_kwh=run_kwh,
                        avg_power_kw=round(m.rated_power_kw * load_factor, 2),
                        peak_power_kw=round(m.rated_power_kw * min(1.08, load_factor + 0.14), 2),
                        power_factor=round(float(rng.uniform(0.90, 0.96)), 3),
                        source_type=m.data_source_type,
                        is_simulated=True,
                    )
                )
                db.add(
                    EnergyReading(
                        machine_id=m.id,
                        production_run_id=run.id,
                        recorded_at=sh_start + timedelta(minutes=420),
                        shift=sh,
                        run_state="idle",
                        energy_kwh=idle_kwh,
                        avg_power_kw=round(m.rated_power_kw * 0.24, 2),
                        peak_power_kw=round(m.rated_power_kw * 0.31, 2),
                        power_factor=round(float(rng.uniform(0.78, 0.87)), 3),
                        source_type=m.data_source_type,
                        is_simulated=True,
                    )
                )
                en_count += 2

    db.commit()

    # Run transparent explainable anomaly engine on the simulated history
    anom_res = run_anomaly_detection(db, lookback_days=3)

    # Seed realistic maintenance work orders (one verified, one in-progress, one linked to an anomaly)
    sample_anom = (
        db.query(Anomaly)
        .filter(Anomaly.machine_id == machines["CNC-02"].id)
        .order_by(Anomaly.severity.desc())
        .first()
    )
    maint_user = users["maintenance_engineer"]
    prod_user = users["production_manager"]

    now = datetime.now()
    wos = [
        WorkOrder(
            wo_number="WO-2026-0001",
            machine_id=machines["GRND-01"].id,
            title="Scheduled wheel dressing & coolant flush",
            description="Quarterly preventive dressing on Cylindrical Surface Grinder GRND-01.",
            wo_type="preventive",
            priority="medium",
            status="in_progress",
            created_by_id=prod_user.id,
            assigned_to_id=maint_user.id,
            due_date=date.today() + timedelta(days=1),
            downtime_min=45.0,
            estimated_cost_inr=3200.0,
            pre_fix_oee_pct=68.4,
            started_at=now - timedelta(hours=2),
        ),
        WorkOrder(
            wo_number="WO-2026-0002",
            machine_id=machines["CNC-01"].id,
            title="Replace coolant pump seal ring",
            description="Minor seepage noticed near coolant manifold during Shift B check.",
            wo_type="corrective",
            priority="low",
            status="verified",
            created_by_id=maint_user.id,
            assigned_to_id=maint_user.id,
            root_cause_code="SEAL_WEAR",
            resolution_summary="Replaced mechanical seal and pressure-tested line for 20 min.",
            spare_parts_note="1x 28mm NBR mechanical seal (₹680)",
            downtime_min=32.0,
            estimated_cost_inr=1450.0,
            pre_fix_oee_pct=71.2,
            post_fix_oee_pct=78.6,
            verification_note="No leakage across 3 subsequent shifts; OEE stabilized above 76% target.",
            due_date=date.today() - timedelta(days=2),
            started_at=now - timedelta(days=4),
            resolved_at=now - timedelta(days=3, hours=18),
            verified_at=now - timedelta(days=2),
        ),
    ]
    if sample_anom:
        sample_anom.status = "work_order_created"
        wos.append(
            WorkOrder(
                wo_number="WO-2026-0003",
                machine_id=machines["CNC-02"].id,
                anomaly_id=sample_anom.id,
                title="Inspect CNC-02 tool wear & spindle offset",
                description=sample_anom.explanation,
                wo_type="condition_based",
                priority="high",
                status="assigned",
                created_by_id=prod_user.id,
                assigned_to_id=maint_user.id,
                due_date=date.today(),
                pre_fix_oee_pct=sample_anom.observed_value if sample_anom.anomaly_type == "oee_drop" else None,
                estimated_cost_inr=4500.0,
            )
        )
    db.add_all(wos)
    db.commit()

    return {
        "machines": len(machines),
        "runs": run_count,
        "downtime_events": dt_count,
        "defect_logs": def_count,
        "energy_readings": en_count,
        "anomalies": anom_res["created"],
        "work_orders": len(wos),
    }
