from tests.conftest import get_auth_headers


def test_health_endpoint_unauthenticated(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_protected_endpoint_requires_jwt(client):
    resp = client.get("/api/overview")
    assert resp.status_code == 401


def test_rbac_prevents_quality_inspector_from_resetting_demo_data(client):
    headers = get_auth_headers(client, "quality@plantpulse.local", "qual123")
    resp = client.post("/api/imports/seed-simulated", headers=headers)
    assert resp.status_code == 403


def test_rbac_prevents_quality_inspector_from_creating_work_order(client):
    headers = get_auth_headers(client, "quality@plantpulse.local", "qual123")
    machines = client.get("/api/machines", headers=headers).json()
    resp = client.post(
        "/api/work-orders",
        headers=headers,
        json={
            "machine_id": machines[0]["id"],
            "title": "Unauthorized WO",
            "description": "Should be rejected by RBAC.",
        },
    )
    assert resp.status_code == 403


def test_closed_loop_anomaly_to_verified_work_order(client):
    maint_headers = get_auth_headers(client, "maint@plantpulse.local", "maint123")

    anomalies = client.get("/api/anomalies?status=open", headers=maint_headers).json()
    assert len(anomalies) > 0
    target = anomalies[0]

    # 1. Create WO from anomaly
    wo_resp = client.post(
        f"/api/anomalies/{target['id']}/create-work-order",
        headers=maint_headers,
        json={"notes": "Triage started during Shift A review."},
    )
    assert wo_resp.status_code == 201, wo_resp.text
    wo = wo_resp.json()
    assert wo["anomaly_id"] == target["id"]

    # 2. Cannot resolve without root_cause_code & resolution_summary
    bad_resolve = client.patch(
        f"/api/work-orders/{wo['id']}",
        headers=maint_headers,
        json={"status": "resolved"},
    )
    assert bad_resolve.status_code == 422

    # 3. Resolve properly -> linked anomaly auto-resolves
    good_resolve = client.patch(
        f"/api/work-orders/{wo['id']}",
        headers=maint_headers,
        json={
            "status": "resolved",
            "root_cause_code": "TOOL_WEAR",
            "resolution_summary": "Replaced carbide insert and recalibrated tool offset.",
            "downtime_min": 28.0,
        },
    )
    assert good_resolve.status_code == 200, good_resolve.text
    assert good_resolve.json()["status"] == "resolved"

    updated_anoms = client.get("/api/anomalies", headers=maint_headers).json()
    linked_anom = next(a for a in updated_anoms if a["id"] == target["id"])
    assert linked_anom["status"] == "resolved"

    # 4. Verify post-fix OEE
    verify_resp = client.patch(
        f"/api/work-orders/{wo['id']}",
        headers=maint_headers,
        json={
            "status": "verified",
            "post_fix_oee_pct": 79.4,
            "verification_note": "OEE recovered and defect rate normalized over 2 shifts.",
        },
    )
    assert verify_resp.status_code == 200, verify_resp.text
    assert verify_resp.json()["status"] == "verified"


def test_csv_export_endpoint(client):
    headers = get_auth_headers(client, "owner@plantpulse.local", "owner123")
    resp = client.get("/api/analytics/reports/export?dataset=production_runs", headers=headers)
    assert resp.status_code == 200
    assert "text/csv" in resp.headers["content-type"]
    assert "oee_pct" in resp.text
