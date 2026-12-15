from pathlib import Path

from fastapi.testclient import TestClient
from backend.api.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[1]

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_status():
    response = client.get("/status")
    assert response.status_code == 200
    assert "customer_360_available" in response.json()


def test_backend_charts_are_bundled_with_frontend():
    backend_chart_dirs = [
        ROOT / "backend" / "data" / "reports" / "figures",
        ROOT / "backend" / "ml" / "reports" / "figures",
    ]
    generated = {
        chart.name
        for directory in backend_chart_dirs
        if directory.exists()
        for chart in directory.glob("*.png")
    }
    bundled = {
        chart.name
        for chart in (ROOT / "frontend" / "public" / "charts").glob("*.png")
    }

    assert generated <= bundled, (
        f"Charts missing from frontend/public/charts: {sorted(generated - bundled)}"
    )
