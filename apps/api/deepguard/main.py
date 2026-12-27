import json
import logging
from contextlib import asynccontextmanager
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from pydantic import BaseModel

from .db import Settings, database, ready


class Status(BaseModel):
    status: Literal["ok", "ready", "unavailable"]


def create_app(settings: Settings | None = None) -> FastAPI:
    engine = database(settings or Settings())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        if engine is not None:
            engine.dispose()

    api = FastAPI(title="DeepGuard AI", version="0.1.0", lifespan=lifespan)

    @api.middleware("http")
    async def trace(request: Request, call_next):
        request_id = str(uuid4())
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
