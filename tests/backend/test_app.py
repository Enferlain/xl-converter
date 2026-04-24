from fastapi.testclient import TestClient

from backend.app import app
from backend.models import UpdateStatusResponse


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_update_endpoint(monkeypatch):
    monkeypatch.setattr(
        "backend.app.service.get_update_status",
        lambda: UpdateStatusResponse(
            current_version="1.0.0",
            latest_version="1.1.0",
            update_available=True,
            download_url="https://example.com",
            message="Update available",
            message_url="https://example.com/release-notes",
        ),
    )

    client = TestClient(app)
    response = client.get("/api/update")

    assert response.status_code == 200
    assert response.json()["latest_version"] == "1.1.0"


def test_job_stream_endpoint(monkeypatch):
    monkeypatch.setattr(
        "backend.app.service.stream_job",
        lambda job_id: iter(['event: job\ndata: {"job_id":"abc","status":"completed"}\n\n']),
    )

    client = TestClient(app)
    response = client.get("/api/jobs/abc/stream")

    assert response.status_code == 200
    assert response.text == 'event: job\ndata: {"job_id":"abc","status":"completed"}\n\n'
