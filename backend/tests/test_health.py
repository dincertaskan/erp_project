import logging


def test_health_reports_database_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_logs_database_error_and_keeps_503_body(caplog):
    from fastapi.testclient import TestClient
    from sqlalchemy.exc import OperationalError

    from app.core.database import get_db
    from app.main import app

    class _BrokenSession:
        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("bağlantı reddedildi"))

    app.dependency_overrides[get_db] = lambda: _BrokenSession()
    try:
        with caplog.at_level(logging.WARNING, logger="app"), TestClient(app) as client:
            response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unavailable"}
    assert any(r.levelno == logging.WARNING and r.name == "app.controllers.health_controller" for r in caplog.records)


def test_pool_timeout_returns_json_503(db):
    from fastapi.testclient import TestClient
    from sqlalchemy.exc import TimeoutError as PoolTimeout

    from app.core.database import get_db
    from app.main import app

    def exhausted_pool():
        raise PoolTimeout("QueuePool limit reached")
        yield  # pragma: no cover

    app.dependency_overrides[get_db] = exhausted_pool
    try:
        with TestClient(app) as client:
            response = client.get("/categories", headers={"Authorization": "Bearer x"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json()["code"] == "SERVER_BUSY"
    assert response.headers["retry-after"] == "1"


def test_unexpected_errors_return_json_500(client, monkeypatch):
    from app.controllers import health_controller

    def boom(*args, **kwargs):
        raise RuntimeError("beklenmeyen")

    monkeypatch.setattr(health_controller, "text", boom)
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app, raise_server_exceptions=False) as raw_client:
        response = raw_client.get("/health")

    assert response.status_code == 500
    assert response.json() == {"code": "INTERNAL_ERROR", "message": "Beklenmeyen bir hata oluştu.", "details": None}


def test_thread_limit_matches_connection_pool(client):
    import anyio.to_thread

    from app.core.config import settings

    async def current_limit():
        return anyio.to_thread.current_default_thread_limiter().total_tokens

    # TestClient lifespan'ı çalıştırdı; aynı olay döngüsünde sınır havuz kapasitesine eşit olmalı.
    assert client.portal.call(current_limit) == settings.DB_POOL_SIZE + settings.DB_MAX_OVERFLOW
