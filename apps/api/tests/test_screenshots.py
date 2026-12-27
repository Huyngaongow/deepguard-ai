import io
import secrets
from pathlib import Path
from uuid import uuid4

import pytest
from PIL import Image
from sqlalchemy import text

from deepguard import orchestrator as flow
from deepguard.analyses import purge
from deepguard.screenshots import MAX_BYTES, image_report

MIXED = (Path(__file__).parent / "fixtures" / "ocr-qr.png").read_bytes()
PATH = "/api/v1/analyses/image"


def blank(fmt="PNG", size=(80, 80)):
    data = io.BytesIO()
    Image.new("RGB", size, "white").save(data, format=fmt)
    return data.getvalue()


def headers(media="image/png"):
    return {
        "Authorization": "Bearer " + secrets.token_hex(32),
        "Idempotency-Key": str(uuid4()),
        "Content-Type": media,
    }


@pytest.mark.parametrize(
    ("data", "media", "status"),
    [
        (b"invalid", "image/png", 422),
        (MIXED[:48], "image/png", 422),
        (MIXED, "image/jpeg", 422),
        (MIXED, "image/gif", 415),
        (blank("JPEG")[:-5], "image/jpeg", 422),
        (blank(size=(4097, 1)), "image/png", 422),
        (blank(size=(2001, 2000)), "image/png", 422),
        (b"x" * (MAX_BYTES + 1), "image/png", 413),
    ],
)
def test_upload_rejections(store, data, media, status):
    client, _ = store
    assert client.post(PATH, headers=headers(media), content=data).status_code == status


def test_image_worker_and_private_report(store):
    client, engine = store
    auth = headers()
    receipt = client.post(PATH, headers=auth, content=MIXED)
    assert receipt.status_code == 202 and receipt.json()["kind"] == "image"
    path = receipt.headers["Location"]
    assert flow.process_one(engine)
    events = client.get(path + "/events", headers=auth).json()
    assert [e["status"] for e in events] == ["queued", "running", "completed"]
    report = client.get(path + "/report", headers=auth).json()["report"]
    result = client.get(path + "/result", headers=auth).json()["result"]
    assert result == report
    evidence = {
        s["source"]: {e["code"] for e in s["report"]["evidence"]} for s in report["sections"]
    }
    assert evidence == {"OCR": {"credential_request"}, "QR": {"plain_http"}}
    txt = client.get(path + "/report?download=true", headers=auth)
    assert "Nguồn QR" in txt.text and "Nguồn OCR" in txt.text
    assert "example.invalid" not in txt.text and "candidate_score" not in str(report)
    with engine.connect() as conn:
        assert conn.scalar(
            text("SELECT image_bytes IS NULL FROM analysis_requests WHERE id=:id"),
            {"id": receipt.json()["id"]},
        )
    assert client.post(PATH, headers=auth, content=MIXED).json()["id"] == receipt.json()["id"]
    assert client.post(PATH, headers=auth, content=blank()).status_code == 409
    assert client.get(path + "/report", headers=headers()).status_code == 404
    assert client.delete(path, headers=auth).status_code == 204
    assert client.get(path + "/report", headers=auth).status_code == 404


@pytest.mark.parametrize("deleted", [True, False])
def test_image_cleanup_during_processing(store, deleted):
    client, engine = store
    auth = headers("image/jpeg")
    path = client.post(PATH, headers=auth, content=blank("JPEG")).headers["Location"]
    job = flow.claim(engine)
    assert job and job.kind == "image"
    if deleted:
        assert client.delete(path, headers=auth).status_code == 204
    else:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE analysis_requests SET created_at=now()-interval '2 hours',"
                    "expires_at=now()-interval '1 hour' WHERE id=:id"
                ),
                {"id": job.id},
            )
        purge(engine)
    result = flow.run_agent(job)
    assert not result.sections and "Chưa đọc được" in result.notices[0]
    assert not flow.finish(engine, job, result=result)
    assert client.get(path, headers=auth).status_code == 404


def test_partial_when_ocr_unavailable(monkeypatch):
    monkeypatch.setenv("TESSDATA_PREFIX", "/missing-language-data")
    report = image_report(MIXED)
    assert [s.source for s in report.sections] == ["QR"]
    assert any("OCR chưa hoàn tất" in n for n in report.notices)


def test_transparent_background_preserves_visible_content():
    with Image.open(io.BytesIO(MIXED)) as original:
        gray = original.convert("L")
    # Black ink on transparency becomes unreadable if the alpha channel is discarded.
    rgba = Image.new("RGBA", gray.size, "black")
    rgba.putalpha(gray.point(lambda p: 255 - p))
    encoded = io.BytesIO()
    rgba.save(encoded, format="PNG")
    report = image_report(encoded.getvalue())
    assert {s.source for s in report.sections if s.report.evidence} == {"OCR", "QR"}
