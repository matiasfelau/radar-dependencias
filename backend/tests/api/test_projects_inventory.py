from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_inventory_requires_authentication() -> None:
    resp = client.get("/api/v1/projects")
    assert resp.status_code == 401
