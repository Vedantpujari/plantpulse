from app.models import Anomaly, Machine
from app.services.anomaly_service import run_anomaly_detection


def test_seeded_anomalies_are_explainable_and_detect_expected_faults(db_session):
    anomalies = db_session.query(Anomaly).all()
    assert len(anomalies) > 0

    # Every anomaly must expose formula, explanation, baseline/threshold, and data quality note
    for a in anomalies:
        assert a.formula_used
        assert a.explanation
        assert a.data_quality_note
        assert a.suggested_action
        assert a.is_simulated is True

    # Intentional scenarios seeded in last 3 days:
    # - CNC-02 defect spike / OEE drop / cycle drift
    # - PRESS-01 repeated minor stops
    # - FURN-01 idle energy waste
    machines = {m.id: m.code for m in db_session.query(Machine).all()}
    pairs = {(machines[a.machine_id], a.anomaly_type) for a in anomalies}
    assert ("CNC-02", "defect_spike") in pairs
    assert ("PRESS-01", "repeated_minor_stops") in pairs
    assert ("FURN-01", "idle_energy_waste") in pairs


def test_anomaly_detection_is_idempotent(db_session):
    before = db_session.query(Anomaly).count()
    res = run_anomaly_detection(db_session, lookback_days=3)
    after = db_session.query(Anomaly).count()
    assert res["created"] == 0
    assert after == before
