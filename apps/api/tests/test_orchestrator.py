import secrets
import subprocess
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy import text

from deepguard import orchestrator as flow

API = "/api/v1/analyses"
TEXT = {"kind": "text", "content": "Gửi mã OTP 123456. http://example.invalid/private"}
URL = {"kind": "url", "content": "https://example.invalid/private"}


@pytest.fixture
def session(store):
    client, engine = store
    auth = {"Authorization": "Bearer " + secrets.token_hex(32), "Idempotency-Key": str(uuid4())}
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM analysis_requests"))
    return client, engine, auth


def make_due(engine):
    with engine.begin() as conn:
        conn.execute(text("UPDATE analysis_requests SET available_at=now()-interval '1 second'"))


def expire(engine):
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE analysis_requests SET created_at=now()-interval '2 hours', "
                "expires_at=now()-interval '1 hour'"
            )
        )


@pytest.mark.parametrize("body", [TEXT, URL])
def test_real_agent(session, body):
    client, engine, auth = session
    receipt = client.post(API, json=body, headers=auth)
    path = receipt.headers["location"]
    assert client.get(path + "/result", headers=auth).json() == {"status": "queued", "result": None}
    assert client.get(path + "/assessment", headers=auth).json()["assessment"] is None
    waiting = client.get(path + "/report?download=true", headers=auth)
    assert waiting.json()["report"] is None and "content-disposition" not in waiting.headers
    assert flow.process_one(engine)
    assert not flow.process_one(engine)
    events = client.get(path + "/events", headers=auth).json()
    assert [e["status"] for e in events] == ["queued", "running", "completed"]
    assert [e["attempt"] for e in events] == [0, 1, 1]
    result = client.get(path + "/result", headers=auth)
    assert result.json()["result"] == client.get(path + "/content-signals", headers=auth).json()
    assert result.json()["status"] == "completed"
    assert "private" not in result.text and "123456" not in result.text
    response = client.get(path + "/assessment", headers=auth)
    assessment = response.json()["assessment"]
    assert assessment["state"] == (
        "awaiting_calibration" if body == TEXT else "insufficient_evidence"
    )
    assert assessment["score"] is None and assessment["level"] is None
    assert assessment["evidence_groups"] == (2 if body == TEXT else 0)
    assert "candidate" not in response.text + result.text
    assert "contributions" not in response.text + result.text
    assert response.headers["cache-control"] == "no-store"
    response = client.get(path + "/report", headers=auth)
    report = response.json()["report"]
    assert report["state"] == assessment["state"]
    assert [f["code"] for f in report["evidence"]] == [
        f["code"] for f in result.json()["result"]["findings"]
    ]
    download = client.get(path + "/report?download=true", headers=auth)
    assert download.headers["content-type"] == "text/plain; charset=utf-8"
    assert download.headers["content-disposition"] == 'attachment; filename="deepguard-report.txt"'
    assert download.headers["cache-control"] == "no-store"
    assert report["summary"] in download.text
    for secret in (
        "private",
        "123456",
        "candidate",
        "contributions",
        "score",
        "level",
        auth["Authorization"],
    ):
        assert secret not in response.text + download.text
    retry = client.post(API, json=body, headers=auth)
    assert retry.json()["id"] == receipt.json()["id"] and retry.json()["status"] == "completed"
    assert not flow.process_one(engine)
    for suffix in ("/events", "/result", "/assessment", "/report", "/report?download=true"):
        assert client.get(path + suffix).status_code == 401
        assert (
            client.get(
                path + suffix, headers={"Authorization": "Bearer " + secrets.token_hex(32)}
            ).status_code
            == 404
        )
    expire(engine)
    for suffix in ("/events", "/result", "/assessment", "/report", "/report?download=true"):
        assert client.get(path + suffix, headers=auth).status_code == 404
    fresh = client.post(API, json=body, headers=auth)
    new = fresh.headers["location"]
    assert new != path and len(client.get(new + "/events", headers=auth).json()) == 1
    assert client.get(new + "/result", headers=auth).json()["result"] is None


def test_competing_workers_and_stale_write(session):
    client, engine, auth = session
    path = client.post(API, json=TEXT, headers=auth).headers["location"]
    with ThreadPoolExecutor(4) as pool:
        jobs = list(pool.map(flow.claim, [engine] * 4))
    (first,) = [j for j in jobs if j]
    assert first.attempt == 1
    assert client.get(path, headers=auth).json()["status"] == "running"
    assert client.get(path + "/report", headers=auth).json()["report"] is None
    make_due(engine)
    second = flow.claim(engine)
    assert second.attempt == 2
    assert not flow.finish(engine, first, error="agent_error")
    assert flow.finish(engine, second, error="agent_error")
    events = client.get(path + "/events", headers=auth).json()
    assert [e["error"] for e in events] == [None, None, "lease_expired", "agent_error"]
    assert not flow.process_one(engine)


@pytest.mark.parametrize("deleted", [True, False])
def test_cancel_during_execution(session, deleted):
    client, engine, auth = session
    path = client.post(API, json=TEXT, headers=auth).headers["location"]
    job = flow.claim(engine)
    if deleted:
        assert client.delete(path, headers=auth).status_code == 204
    else:
        expire(engine)
    assert not flow.finish(engine, job, result=flow.run_agent(job))
    assert not flow.process_one(engine)
    for suffix in ("", "/events", "/result", "/assessment"):
        assert client.get(path + suffix, headers=auth).status_code == 404


def test_timeout_retry_budget(session, monkeypatch):
    client, engine, auth = session
    path = client.post(API, json=URL, headers=auth).headers["location"]
    monkeypatch.setattr(flow, "TIMEOUT_SECONDS", 0)
    for attempt in range(1, 4):
        assert flow.process_one(engine)
        assert flow.claim(engine) is None
        event = client.get(path + "/events", headers=auth).json()[-1]
        assert event["attempt"] == attempt and event["error"] == "timeout"
        assert event["status"] == ("failed" if attempt == 3 else "queued")
        make_due(engine)
    assert not flow.process_one(engine)
    assert client.get(path + "/result", headers=auth).json() == {"status": "failed", "result": None}
    failed = client.get(path + "/report?download=true", headers=auth)
    assert failed.json()["report"] is None and "thất bại" in failed.json()["message"]


def test_agent_failure_is_sanitized(session, monkeypatch):
    client, engine, auth = session
    path = client.post(API, json=URL, headers=auth).headers["location"]

    def broken(job):
        raise subprocess.CalledProcessError(1, ["tool"], stderr=b"private")

    monkeypatch.setattr(flow, "run_agent", broken)
    assert flow.process_one(engine)
    response = client.get(path + "/events", headers=auth)
    assert response.json()[-1]["error"] == "agent_error" and "private" not in response.text
    assert not flow.process_one(engine)


def test_crash_budget(session):
    client, engine, auth = session
    path = client.post(API, json=URL, headers=auth).headers["location"]
    for n in range(1, 4):
        assert flow.claim(engine).attempt == n
        make_due(engine)
    assert flow.claim(engine) is None
    last = client.get(path + "/events", headers=auth).json()[-1]
    assert last["status"] == "failed" and last["error"] == "lease_expired"


def test_mismatch_fails_closed(session, monkeypatch):
    from deepguard.content_agent import analyze_content

    client, engine, auth = session
    path = client.post(API, json=TEXT, headers=auth).headers["location"]
    fake = analyze_content("text", "Chào bạn")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            [], 0, stdout=fake.model_dump_json().encode()
        ),
    )
    assert flow.process_one(engine)
    assert client.get(path + "/events", headers=auth).json()[-1]["error"] == "evidence_mismatch"
    assert client.get(path + "/assessment", headers=auth).json() == {
        "status": "failed",
        "assessment": None,
    }
    assert not flow.process_one(engine)


def test_legacy_result(session):
    client, engine, auth = session
    path = client.post(API, json=URL, headers=auth).headers["location"]
    assert flow.process_one(engine)
    with engine.begin() as conn:
        conn.execute(text("UPDATE analysis_requests SET result=result-'assessment'"))
    assert client.get(path + "/assessment", headers=auth).json() == {
        "status": "completed",
        "assessment": None,
    }
    assert client.get(path + "/result", headers=auth).json()["result"]["agent"] == "content-link-v1"
    assert client.get(path + "/report", headers=auth).json()["report"] is None


def test_partial_and_corrupt_report(session):
    client, engine, auth = session
    body = {"kind": "text", "content": "Gửi OTP. https://a..b.invalid"}
    path = client.post(API, json=body, headers=auth).headers["location"]
    assert flow.process_one(engine)
    report = client.get(path + "/report", headers=auth).json()["report"]
    assert report["state"] == "partial" and report["invalid_links"] == 1
    assert report["evidence"][0]["code"] == "credential_request"
    with engine.begin() as conn:
        conn.execute(
            text(
                """UPDATE analysis_requests SET result=jsonb_set(
               result,'{findings,0,code}',to_jsonb('private'::text))"""
            )
        )
    response = client.get(path + "/report?download=true", headers=auth)
    assert response.json()["report"] is None
    assert "private" not in response.text and "content-disposition" not in response.headers
