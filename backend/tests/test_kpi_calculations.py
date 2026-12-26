from app.services.kpi_service import (
    compute_run_oee,
    get_energy_analytics,
    get_overview_kpis,
    get_production_analytics,
    get_quality_analytics,
)


def test_compute_run_oee_exact_formula():
    # Planned=400, Operating=360 -> Availability = 90.0%
    # Ideal cycle=60s, Total=300 -> Ideal sec=18000, Op sec=21600 -> Performance = 83.33%
    # Good=285, Total=300 -> Quality = 95.0%
    # OEE = 0.90 * (300*60 / 21600) * 0.95 = 0.7125 -> 71.25%
    res = compute_run_oee(
        planned_time_min=400.0,
        operating_time_min=360.0,
        ideal_cycle_time_sec=60.0,
        total_count=300,
        good_count=285,
    )
    assert res["availability_pct"] == 90.0
    assert res["performance_pct"] == 83.33
    assert res["quality_pct"] == 95.0
    assert res["oee_pct"] == 71.25


def test_compute_run_oee_zero_division_guards():
    res = compute_run_oee(0.0, 0.0, 45.0, 0, 0)
    assert res == {
        "availability_pct": 0.0,
        "performance_pct": 0.0,
        "quality_pct": 0.0,
        "oee_pct": 0.0,
    }


def test_overview_kpis_real_aggregation(db_session):
    overview = get_overview_kpis(db_session)
    assert overview["has_data"] is True
    assert overview["is_simulated"] is True
    s = overview["summary"]
    assert 0 < s["oee_pct"] <= 100
    assert s["good_count"] > 0
    assert s["total_energy_kwh"] > 0
    assert s["kwh_per_good_unit"] > 0
    assert len(overview["machine_grid"]) == 6
    assert any("SIMULATED" in w for w in overview["data_quality_warnings"])


def test_production_quality_energy_analytics(db_session):
    prod = get_production_analytics(db_session)
    assert prod["has_data"] is True
    assert len(prod["by_machine"]) == 6
    assert len(prod["by_shift"]) == 3
    assert len(prod["downtime_pareto"]) > 0

    qual = get_quality_analytics(db_session)
    assert qual["has_data"] is True
    assert qual["summary"]["total_produced"] > 0
    assert len(qual["defect_pareto"]) > 0

    energy = get_energy_analytics(db_session)
    assert energy["has_data"] is True
    assert energy["summary"]["total_kwh"] == round(
        energy["summary"]["running_kwh"] + energy["summary"]["idle_kwh"], 1
    ) or abs(energy["summary"]["total_kwh"] - (energy["summary"]["running_kwh"] + energy["summary"]["idle_kwh"])) < 0.3
