import asyncio
import logging
import re
from datetime import datetime
from hashlib import sha256
from typing import Annotated, Literal, Self
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from PIL import Image
from pydantic import UUID4, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from .content_agent import ContentSignals, analyze_content
from .response_agent import ReportResponse, Status, render_text, respond
from .risk import Assessment
from .screenshots import ImageReport, render_image_text, validate_image
from .text_signals import TextSignals, analyze_text
from .url_signals import UrlSignals, analyze_url, parse_url


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["text", "url"]
    content: str = Field(min_length=1, max_length=10000)

    @model_validator(mode="after")
    def validate_content(self) -> Self:
        value = self.content
        if not value.strip() or "\x00" in value:
            raise ValueError("Invalid content")
        if self.kind == "url":
            parse_url(value)
        return self


class Receipt(BaseModel):
    id: UUID
    kind: Literal["text", "url", "image"]
    status: Status
    created_at: datetime
    expires_at: datetime


class WorkflowEvent(BaseModel):
    at: datetime
    status: Status
    attempt: int
    error: Literal["lease_expired", "timeout", "agent_error", "evidence_mismatch"] | None = None


class WorkflowResult(BaseModel):
    status: Status
    result: ContentSignals | ImageReport | None


class WorkflowAssessment(BaseModel):
    status: Status
    assessment: Assessment | None


class Error(BaseModel):
    code: str
    message: str
    request_id: str


router = APIRouter(
    prefix="/api/v1/analyses",
    tags=["analyses"],
    responses={n: {"model": Error} for n in (400, 401, 404, 409, 413, 415, 422, 429, 503)},
)


def owner(
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
) -> bytes:
    if auth is None or not re.fullmatch("[0-9a-f]{64}", auth.credentials):
        raise HTTPException(401, headers={"WWW-Authenticate": "Bearer"})
    return sha256(auth.credentials.encode()).digest()


def require_db(request: Request) -> Engine:
    if request.app.state.engine is None:
        raise HTTPException(503)
    return request.app.state.engine


Owner = Annotated[bytes, Depends(owner)]
Database = Annotated[Engine, Depends(require_db)]
FIELDS = "id, kind, status, created_at, expires_at"
OWNED = "id=:id AND owner_hash=:owner AND expires_at > statement_timestamp()"
PUBLIC_ASSESSMENT = """
    result->'assessment'->>'version' AS version,
    result->'assessment'->>'state' AS state,
    result->'assessment'->>'evidence_groups' AS evidence_groups
"""


@router.post("", status_code=202)
def submit(
    body: Submission,
    response: Response,
    db: Database,
    identity: Owner,
    idempotency_key: Annotated[UUID4, Header()],
) -> Receipt:
    return enqueue(body.kind, body.content, None, response, db, identity, idempotency_key)


@router.post(
    "/image",
    status_code=202,
    openapi_extra={
        "requestBody": {
            "content": {"image/jpeg": {"schema": {"type": "string", "format": "binary"}}}
        }
    },
)
def submit_image(
    data: Annotated[bytes, Body(media_type="image/png")],
    request: Request,
    response: Response,
    db: Database,
    identity: Owner,
    idempotency_key: Annotated[UUID4, Header()],
) -> Receipt:
    try:
        validate_image(data, request.headers["content-type"].split(";")[0].strip().lower())
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422) from None
    return enqueue("image", sha256(data).hexdigest(), data, response, db, identity, idempotency_key)


def enqueue(
    kind: str,
    content: str,
    image: bytes | None,
    response: Response,
    db: Engine,
    identity: bytes,
    idempotency_key: UUID,
) -> Receipt:
    params = {
        "owner": identity,
        "key": idempotency_key,
        "content": content,
        "kind": kind,
        "image": image,
    }
    with db.begin() as conn:
        row = (
            conn.execute(
                text(f"""
            INSERT INTO analysis_requests(owner_hash,retry_key,kind,content,image_bytes,expires_at)
            VALUES (:owner,:key,:kind,:content,:image,now()+interval '15 minutes')
            ON CONFLICT (owner_hash,retry_key) DO UPDATE
            SET kind=excluded.kind, content=excluded.content, image_bytes=excluded.image_bytes,
                id=gen_random_uuid(),
                created_at=now(), expires_at=excluded.expires_at, status='queued',
                attempt=0, available_at=now(), events='[]'::jsonb, result=NULL
            WHERE analysis_requests.expires_at <= now()
            RETURNING {FIELDS}
        """),
                params,
            )
            .mappings()
            .first()
        )
        if row is None:
            row = (
                conn.execute(
                    text(f"""
                SELECT {FIELDS} FROM analysis_requests
                WHERE owner_hash=:owner AND retry_key=:key AND kind=:kind AND content=:content
                AND expires_at > statement_timestamp()
            """),
                    params,
                )
                .mappings()
                .first()
            )
            if row is None:
                raise HTTPException(409)
    result = Receipt.model_validate(row)
    response.headers["Location"] = f"{router.prefix}/{result.id}"
    return result


@router.get("/{request_id}")
def read(request_id: UUID, db: Database, identity: Owner) -> Receipt:
    with db.connect() as conn:
        row = (
            conn.execute(
                text(f"SELECT {FIELDS} FROM analysis_requests WHERE {OWNED}"),
                {"id": request_id, "owner": identity},
            )
            .mappings()
            .first()
        )
    if row is None:
        raise HTTPException(404)
    return Receipt.model_validate(row)


@router.get("/{request_id}/events")
def events(request_id: UUID, db: Database, identity: Owner) -> list[WorkflowEvent]:
    with db.connect() as conn:
        row = conn.execute(
            text(f"SELECT created_at, events FROM analysis_requests WHERE {OWNED}"),
            {"id": request_id, "owner": identity},
        ).one_or_none()
    if row is None:
        raise HTTPException(404)
    return [
        WorkflowEvent(at=row.created_at, status="queued", attempt=0),
        *(WorkflowEvent.model_validate(event) for event in row.events),
    ]


@router.get("/{request_id}/result")
def workflow_result(request_id: UUID, db: Database, identity: Owner) -> WorkflowResult:
    """Return only the persisted worker output, never re-run the agent."""
    with db.connect() as conn:
        row = (
            conn.execute(
                text(
                    f"SELECT status, result - 'assessment' AS result "
                    f"FROM analysis_requests WHERE {OWNED}"
                ),
                {"id": request_id, "owner": identity},
            )
            .mappings()
            .first()
        )
    if row is None:
        raise HTTPException(404)
    return WorkflowResult.model_validate(row)


@router.get("/{request_id}/assessment")
def assessment(request_id: UUID, db: Database, identity: Owner) -> WorkflowAssessment:
    """Read verification coverage without publishing experimental scores."""
    with db.connect() as conn:
        row = conn.execute(
            text(f"""
                SELECT status, {PUBLIC_ASSESSMENT}
                FROM analysis_requests WHERE {OWNED}
            """),
            {"id": request_id, "owner": identity},
        ).one_or_none()
    if row is None:
        raise HTTPException(404)
    public = None
    if row.status == "completed" and row.version is not None:
        public = Assessment(
            version=row.version, state=row.state, evidence_groups=row.evidence_groups
        )
    return WorkflowAssessment(status=row.status, assessment=public)


class ImageReportResponse(BaseModel):
    status: Status
    message: str
    report: ImageReport


@router.get(
    "/{request_id}/report",
    response_model=ReportResponse | ImageReportResponse,
    responses={200: {"content": {"text/plain": {"schema": {"type": "string"}}}}},
)
def report(
    request_id: UUID, db: Database, identity: Owner, download: bool = False
) -> ReportResponse | ImageReportResponse | Response:
    """Build a Vietnamese report from the stored public evidence. Download when ready."""
    with db.connect() as conn:
        row = conn.execute(
            text(f"""
                SELECT kind, status, char_length(content) AS size, result - 'assessment' AS signals,
                       {PUBLIC_ASSESSMENT}
                FROM analysis_requests WHERE {OWNED}
            """),
            {"id": request_id, "owner": identity},
        ).one_or_none()
    if row is None:
        raise HTTPException(404)
    try:
        if row.kind == "image" and row.status == "completed":
            image = ImageReport.model_validate(row.signals, strict=True)
            if download:
                return Response(
                    render_image_text(image),
                    media_type="text/plain",
                    headers={"Content-Disposition": 'attachment; filename="deepguard-report.txt"'},
                )
            return ImageReportResponse(status=row.status, message="Đã phân tích ảnh.", report=image)
        signals = None
        public = None
        if row.status == "completed" and row.version is not None and row.signals is not None:
            signals = ContentSignals.model_validate(row.signals, strict=True)
            public = Assessment(
                version=row.version, state=row.state, evidence_groups=row.evidence_groups
            )
        response = respond(row.status, signals, public, row.size)
    except ValueError:
        response = ReportResponse(
            status=row.status, message="Không thể kiểm chứng dữ liệu báo cáo. Hãy gửi yêu cầu mới."
        )
    if download and response.report is not None:
        return Response(
            render_text(response.report),
            media_type="text/plain",
            headers={"Content-Disposition": 'attachment; filename="deepguard-report.txt"'},
        )
    return response


def owned_content(
    request_id: UUID, db: Engine, identity: bytes, kind: Literal["text", "url"] | None = None
) -> tuple[Literal["text", "url"], str]:
    with db.connect() as conn:
        row = conn.execute(
            text(
                f"SELECT kind, content FROM analysis_requests WHERE {OWNED} "
                "AND kind IN ('text','url') AND kind=coalesce(:kind,kind)"
            ),
            {"id": request_id, "owner": identity, "kind": kind},
        ).one_or_none()
    if row is None:
        raise HTTPException(404)
    return row.kind, row.content


@router.get("/{request_id}/text-signals")
def text_signals(request_id: UUID, db: Database, identity: Owner) -> TextSignals:
    """Inspect a live text request without persisting findings or changing the job status."""
    _, content = owned_content(request_id, db, identity, "text")
    return analyze_text(content)


@router.get("/{request_id}/url-signals")
def url_signals(request_id: UUID, db: Database, identity: Owner) -> UrlSignals:
    """Inspect a URL locally without DNS, network requests or redirect traversal."""
    _, content = owned_content(request_id, db, identity, "url")
    try:
        return analyze_url(content)
    except ValueError:
        # Older submissions may predate stricter host validation.
        raise HTTPException(422) from None


@router.get("/{request_id}/content-signals")
def content_signals(request_id: UUID, db: Database, identity: Owner) -> ContentSignals:
    """Run the offline Content & Link agent on a live request owned by the caller."""
    kind, content = owned_content(request_id, db, identity)
    return analyze_content(kind, content)


@router.delete("/{request_id}", status_code=204)
def delete(request_id: UUID, db: Database, identity: Owner) -> Response:
    with db.begin() as conn:
        count = conn.execute(
            text(f"DELETE FROM analysis_requests WHERE {OWNED}"),
            {"id": request_id, "owner": identity},
        ).rowcount
    if not count:
        raise HTTPException(404)
    return Response(status_code=204)


def purge(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "DELETE FROM analysis_requests WHERE owner_hash IS NOT NULL AND expires_at <= now()"
            )
        )


async def cleanup(engine: Engine) -> None:
    while True:
        try:
            await asyncio.to_thread(purge, engine)
        except SQLAlchemyError:
            logging.getLogger("uvicorn.error").warning("Expiry cleanup unavailable")
        await asyncio.sleep(60)
