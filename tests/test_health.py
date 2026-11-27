"""Pruebas básicas del endpoint de salud de SG Bijoux."""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    """Verifica que /health responda HTTP 200 y estado ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"