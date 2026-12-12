from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_collections_list_has_deterministic_records():
    res = client.get("/api/collections")
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 6
    collected_sum = sum(r["amount"] for r in items if r["status"] == "collected")
    assert collected_sum == 10000.0


def test_dashboard_metrics_excludes_cancelled_payments():
    res = client.get("/api/dashboard/metrics")
    assert res.status_code == 200
    data = res.json()
    assert data["total_collected"] == 10000.0
    assert data["pending_amount"] == 4000.0
    assert data["recovery_percentage"] == 71.43
