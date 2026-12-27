import os
from uuid import UUID

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from deepguard.db import Settings, database
from deepguard.main import create_app


def test_without_database():
    with TestClient(create_app(Settings(database_url=SecretStr("")))) as client:
        live = client.get("/health")
        assert live.status_code == 200 and live.json() == {"status": "ok"}
        result = client.get("/ready", headers={"Origin": "https://example.org"})
        assert result.status_code == 503 and result.json() == {"status": "unavailable"}
        assert UUID(result.headers["x-request-id"]) != UUID(live.headers["x-request-id"])
        assert result.headers["cache-control"] == "no-store"
        assert "access-control-allow-origin" not in result.headers
        assert "503" in client.get("/openapi.json").json()["paths"]["/ready"]["get"]["responses"]


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Requires isolated PostgreSQL")
def test_migration(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    engine = database(Settings())
    assert engine is not None
    with engine.connect() as conn:
        assert conn.scalar(text("select current_database()")) == "deepguard_test"
        assert not conn.scalar(
            text(
                "select count(*) from pg_tables where schemaname='public' "
                "and tablename <> 'alembic_version'"
            )
        )
    config = Config("alembic.ini")
    with TestClient(create_app()) as client:
        assert client.get("/ready").status_code == 503
        command.upgrade(config, "0001")
        assert client.get("/ready").status_code == 503
        command.upgrade(config, "0002")
        assert client.get("/ready").status_code == 503
        command.upgrade(config, "0003")
        assert client.get("/ready").status_code == 503
        with engine.begin() as conn:
            prior = conn.scalar(
                text("""
                INSERT INTO analysis_requests(kind,content,owner_hash,retry_key,expires_at)
                VALUES ('text','giữ lại',:owner,gen_random_uuid(),now()+interval '15 minutes')
                RETURNING id
            """),
                {"owner": bytes(32)},
            )
        command.upgrade(config, "head")
        assert client.get("/ready").json() == {"status": "ready"}
        with engine.connect() as conn:
            assert conn.execute(
                text("SELECT content,image_bytes,status FROM analysis_requests WHERE id=:id"),
                {"id": prior},
            ).one() == ("giữ lại", None, "queued")
            assert (
                conn.scalar(
                    text(
                        "insert into analysis_requests(kind,expires_at) "
                        "values ('text',now()+interval '1 hour') returning status"
                    )
                )
                == "queued"
            )
            with pytest.raises(IntegrityError):
                conn.execute(
                    text("insert into analysis_requests(kind,expires_at) values ('text',now())")
                )
        command.downgrade(config, "0003")
        with engine.connect() as conn:
            assert (
                conn.scalar(
                    text("SELECT content FROM analysis_requests WHERE id=:id"), {"id": prior}
                )
                == "giữ lại"
            )
        command.downgrade(config, "0002")
        assert client.get("/ready").status_code == 503
        command.downgrade(config, "0001")
        assert client.get("/ready").status_code == 503
        command.downgrade(config, "base")
        assert client.get("/ready").status_code == 503
    engine.dispose()
