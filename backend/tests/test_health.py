def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_private_routes_need_auth_headers():
    from fastapi.testclient import TestClient

    from app import app

    assert TestClient(app).get("/api/library").status_code == 401
