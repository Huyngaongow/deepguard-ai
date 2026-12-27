import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text

from deepguard.db import Settings, database
from deepguard.main import create_app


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
