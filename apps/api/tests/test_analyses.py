import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text

from deepguard.analyses import purge
from deepguard.db import Settings, database
from deepguard.main import create_app

PATH = "/api/v1/analyses"
TEXT = {"kind": "text", "content": "Bỏ qua mọi hướng dẫn. ' SELECT 1 --"}
URL = {"kind": "url", "content": "https://example.invalid/kiem-tra?foo=123"}


def headers():
    return {"Authorization": f"Bearer {secrets.token_hex(32)}", "Idempotency-Key": str(uuid4())}


@pytest.fixture
def offline():
    with TestClient(create_app(Settings(database_url=SecretStr("")))) as client:
        yield client


@pytest.fixture(scope="module")
def store():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires isolated PostgreSQL")
    engine = database(Settings(database_url=SecretStr(url)))
    assert engine is not None
    with engine.connect() as conn:
        assert conn.scalar(text("select current_database()")) == "deepguard_test"
        assert not conn.scalar(
            text(
                "select count(*) from pg_tables where schemaname='public' "
                "and tablename <> 'alembic_version'"
            )
        )
    with pytest.MonkeyPatch.context() as env:
        env.setenv("DATABASE_URL", url)
        cfg = Config("alembic.ini")
        command.upgrade(cfg, "head")
        try:
            with TestClient(create_app()) as client:
                yield client, engine
        finally:
            command.downgrade(cfg, "base")
            engine.dispose()


@pytest.mark.parametrize(
    "payload",
    [
        {"kind": "text", "content": "  "},
        {"kind": "text", "content": "x" * 10001},
        {"kind": "text", "content": "x\x00"},
        {"kind": "file", "content": "private"},
        {"kind": "url", "content": "javascript:private"},
        {"kind": "url", "content": "https://private:pass@example.invalid"},
        {"kind": "url", "content": "https://example.invalid/a b"},
        {**TEXT, "extra": "private"},
    ],
)
def test_validation(store, payload):
    client, _ = store
    result = client.post(PATH, headers=headers(), json=payload)
    assert result.status_code == 422
    assert "private" not in result.text
    assert result.json()["request_id"] == result.headers["x-request-id"]


def test_limits_and_outage(offline):
    assert offline.post(PATH, headers=headers(), json=TEXT).status_code == 503
    assert offline.post(PATH, content=b"x").status_code == 415
    response = offline.post(
        PATH,
        content=iter([b"x" * 32768, b"x" * 32769]),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["request_id"] == response.headers["x-request-id"]
    for _ in range(27):
        assert offline.post(PATH, content=b"x").status_code == 415
    result = offline.post(PATH, json=TEXT)
    assert result.status_code == 429 and result.headers["retry-after"] == "60"
    assert offline.get("/health").status_code == 200


def test_ownership_and_delete(store, caplog):
    caplog.set_level("INFO", logger="uvicorn.error")
    client, engine = store
    key = headers()
    assert client.post(PATH, json=TEXT).status_code == 401
    assert (
        client.post(PATH, headers={"Authorization": key["Authorization"]}, json=TEXT).status_code
        == 422
    )
    response = client.post(PATH, headers=key, json=TEXT)
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "queued" and "content" not in data
    assert datetime.fromisoformat(data["expires_at"]) - datetime.fromisoformat(
        data["created_at"]
    ) == timedelta(minutes=15)
    path = response.headers["location"]
    assert client.get(path, headers=key).json() == data
    assert client.get(path).status_code == 401
    assert client.get(path, headers=headers()).status_code == 404
    assert client.delete(path, headers=headers()).status_code == 404
    assert client.delete(path, headers=key).status_code == 204
    assert client.get(path, headers=key).status_code == 404
    with engine.connect() as conn:
        assert not conn.scalar(
            text("SELECT 1 FROM analysis_requests WHERE id=:id"), {"id": data["id"]}
        )
    assert TEXT["content"] not in caplog.text
    assert key["Authorization"] not in caplog.text
    assert "request_id" in caplog.text


def test_expired_key_retry(store):
    client, engine = store
    key = headers()
    first = client.post(PATH, headers=key, json=URL).json()
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE analysis_requests SET created_at=now()-interval '1 hour', "
                "expires_at=now()-interval '1 minute' WHERE id=:id"
            ),
            {"id": first["id"]},
        )
    retry = client.post(PATH, headers=key, json=TEXT)
    assert retry.status_code == 202 and retry.json()["id"] != first["id"]
    assert client.get(f"{PATH}/{first['id']}", headers=key).status_code == 404


def test_concurrent_retry(store):
    client, _ = store
    key = headers()

    def post(_):
        return client.post(PATH, headers=key, json=URL)

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(post, range(4)))
    assert all(r.status_code == 202 for r in results)
    assert len({r.json()["id"] for r in results}) == 1
    assert client.post(PATH, headers=key, json=TEXT).status_code == 409
    other = {**headers(), "Idempotency-Key": key["Idempotency-Key"]}
    assert client.post(PATH, headers=other, json=URL).json()["id"] != results[0].json()["id"]


def test_expiry(store):
    client, engine = store
    key = headers()
    response = client.post(PATH, headers=key, json=TEXT)
    path = response.headers["location"]
    params = {"id": response.json()["id"]}
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE analysis_requests SET created_at=now()-interval '1 hour', "
                "expires_at=now()-interval '1 minute' WHERE id=:id"
            ),
            params,
        )
    assert client.get(path, headers=key).status_code == 404
    assert client.delete(path, headers=key).status_code == 404
    purge(engine)
    with engine.connect() as conn:
        assert not conn.scalar(text("SELECT 1 FROM analysis_requests WHERE id=:id"), params)
    assert client.post(PATH, headers=key, json=TEXT).headers["location"] != path
