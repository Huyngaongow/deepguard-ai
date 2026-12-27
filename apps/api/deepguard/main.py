import asyncio
import json
import logging
from contextlib import asynccontextmanager, suppress
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from .analyses import cleanup, router
from .db import Settings, database, ready
from .limits import IntakeLimits, error


class Status(BaseModel):
    status: Literal["ok", "ready", "unavailable"]


def create_app(settings: Settings | None = None) -> FastAPI:
    engine = database(settings or Settings())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(cleanup(engine)) if engine is not None else None
        try:
            yield
        finally:
            if task is not None and engine is not None:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
                engine.dispose()

    api = FastAPI(title="DeepGuard AI", version="0.2.0", lifespan=lifespan)
    api.state.engine = engine
    api.add_middleware(IntakeLimits)
    api.include_router(router)

    @api.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        return error(request, 422)

    @api.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return error(request, exc.status_code, exc.headers)

    @api.exception_handler(SQLAlchemyError)
    async def unavailable(request: Request, exc: SQLAlchemyError):
        return error(request, 503)

    @api.middleware("http")
    async def trace(request: Request, call_next):
        request_id = str(uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers.update(
            {
                "X-Request-ID": request_id,
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
            }
        )
        logging.getLogger("uvicorn.error").info(
            json.dumps(
                {
                    "request_id": request_id,
                    "status": response.status_code,
                    "route": getattr(request.scope.get("route"), "path", "unknown"),
                }
            )
        )
        return response

    @api.get("/health")
    def health() -> Status:
        return Status(status="ok")

    @api.get("/ready", responses={503: {"model": Status}})
    def readiness(response: Response) -> Status:
        if ready(engine):
            return Status(status="ready")
        response.status_code = 503
        return Status(status="unavailable")

    return api


app = create_app()
