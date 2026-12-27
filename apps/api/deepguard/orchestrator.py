"""PostgreSQL-backed workflow for the local Content & Link agent."""

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID

from sqlalchemy import Engine, text

from .content_agent import ContentSignals
from .evidence import EvidenceMismatch
from .risk import VerifiedResult, assess
from .screenshots import ImageReport

MAX_ATTEMPTS = 3
TIMEOUT_SECONDS = 10
LEASE_SECONDS = 30


@dataclass(frozen=True)
class Job:
    id: UUID
    kind: Literal["text", "url", "image"]
    attempt: int
    content: str = field(repr=False)
    image: bytes | None = field(default=None, repr=False)


def claim(engine: Engine) -> Job | None:
    """Claim one due row, including work abandoned by a crashed worker."""
    with engine.begin() as conn:
        row = conn.execute(
            text("""
            SELECT id,kind,content,image_bytes,status,attempt FROM analysis_requests
            WHERE status IN ('queued','running') AND owner_hash IS NOT NULL
              AND kind IN ('text','url','image') AND expires_at > now() AND available_at <= now()
            ORDER BY available_at,created_at,id FOR UPDATE SKIP LOCKED LIMIT 1
        """)
        ).one_or_none()
        if row is None:
            return None
        if row.attempt >= MAX_ATTEMPTS:
            conn.execute(
                text("""
                UPDATE analysis_requests SET status='failed',image_bytes=NULL,
                  events=events || jsonb_build_object('status','failed','attempt',attempt,
                    'at',now(),'error','lease_expired')
                WHERE id=:id
            """),
                {"id": row.id},
            )
            return None
        conn.execute(
            text("""
            UPDATE analysis_requests SET status='running',attempt=attempt+1,
                available_at=now()+make_interval(secs=>:lease),
                events=events || jsonb_build_object('status','running','attempt',attempt+1,
                    'at',now(),'error',CASE WHEN status='running' THEN 'lease_expired' END)
            WHERE id=:id
        """),
            {"id": row.id, "lease": LEASE_SECONDS},
        )
        return Job(row.id, row.kind, row.attempt + 1, row.content, row.image_bytes)


def finish(
    engine: Engine,
    job: Job,
    *,
    result: VerifiedResult | ImageReport | None = None,
    error: Literal["timeout", "agent_error", "evidence_mismatch"] | None = None,
) -> bool:
    """A deleted, expired or superseded attempt cannot publish anything."""
    if (result is None) == (error is None):
        raise ValueError("Expected exactly one result or error")
    retry = error == "timeout" and job.attempt < MAX_ATTEMPTS
    status = "queued" if retry else ("failed" if error else "completed")
    with engine.begin() as conn:
        changed = conn.execute(
            text("""
            UPDATE analysis_requests SET status=CAST(:status AS text),
                image_bytes=CASE WHEN CAST(:status AS text)='queued' THEN image_bytes END,
                result=CAST(:result AS jsonb), available_at=now()+make_interval(secs=>:delay),
                events=events || jsonb_build_object('status',CAST(:status AS text),
                  'attempt',attempt,'at',now(),'error',CAST(:error AS text))
            WHERE id=:id AND attempt=:attempt AND status='running'
              AND expires_at>clock_timestamp() AND available_at>clock_timestamp()
        """),
            {
                "id": job.id,
                "attempt": job.attempt,
                "status": status,
                "result": result.model_dump_json() if result else None,
                "delay": 2 ** (job.attempt - 1) if retry else 0,
                "error": error,
            },
        )
        return changed.rowcount == 1


def run_agent(job: Job) -> VerifiedResult | ImageReport:
    """Run only the fixed local tool, passing the private payload via stdin."""
    env = {
        key: os.environ[key]
        for key in ("SYSTEMROOT", "PATH", "TEMP", "TMP", "TESSDATA_PREFIX")
        if key in os.environ
    }
    if job.kind == "image":
        proc = subprocess.run(
            [sys.executable, "-m", "deepguard.agent_task", "image"],
            input=job.image,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
            timeout=20,
            check=False,
        )
        if proc.returncode == 124:
            raise subprocess.TimeoutExpired(proc.args, 12)
        proc.check_returncode()
        return ImageReport.model_validate_json(proc.stdout, strict=True)
    proc = subprocess.run(
        [sys.executable, "-m", "deepguard.agent_task"],
        input=json.dumps({"kind": job.kind, "content": job.content}).encode(),
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=env,
        timeout=TIMEOUT_SECONDS,
        check=True,
    )
    claimed = ContentSignals.model_validate_json(proc.stdout, strict=True)
    return assess(job.kind, job.content, claimed)


def process_one(engine: Engine) -> bool:
    job = claim(engine)
    if job is None:
        return False
    try:
        result = run_agent(job)
    except subprocess.TimeoutExpired:
        finish(engine, job, error="timeout")
    except EvidenceMismatch:
        finish(engine, job, error="evidence_mismatch")
    except (ValueError, OSError, subprocess.CalledProcessError):
        finish(engine, job, error="agent_error")
    else:
        finish(engine, job, result=result)
    return True
