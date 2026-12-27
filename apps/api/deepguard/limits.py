import time
from collections import deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from .screenshots import FORMATS, MAX_BYTES

MESSAGES = {
    400: ("invalid_request", "Yêu cầu không hợp lệ."),
    401: ("unauthorized", "Cần mã phiên hợp lệ."),
    404: ("not_found", "Không tìm thấy yêu cầu."),
    405: ("method_not_allowed", "Phương thức không được hỗ trợ."),
    409: ("key_conflict", "Khóa gửi lại đã dùng cho nội dung khác."),
    413: ("too_large", "Dữ liệu vượt quá giới hạn."),
    415: ("unsupported_media", "Định dạng dữ liệu không được hỗ trợ."),
    422: ("invalid_input", "Kiểm tra loại, nội dung và khóa gửi lại."),
    429: ("rate_limited", "Vui lòng thử lại sau."),
    503: ("unavailable", "Dịch vụ tạm thời chưa sẵn sàng."),
}


def error(request: Request, status: int, headers=None) -> JSONResponse:
    code, message = MESSAGES.get(status, ("error", "Không thể xử lý yêu cầu."))
    return JSONResponse(
        {"code": code, "message": message, "request_id": request.state.request_id},
        status_code=status,
        headers=headers,
    )


class IntakeLimits:
    """Bound memory before parsing JSON, including chunked requests. Single local process."""

    def __init__(self, app: ASGIApp):
        self.app = app
        self.writes: deque[float] = deque()
        self.reads: deque[float] = deque()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/api/v1/analyses"):
            return await self.app(scope, receive, send)
        request = Request(scope, receive)
        is_post = request.method == "POST"
        hits, limit = (self.writes, 30) if is_post else (self.reads, 180)
        now = time.monotonic()
        while hits and hits[0] <= now - 60:
            hits.popleft()
        if len(hits) >= limit:
            return await error(request, 429, {"Retry-After": "60"})(scope, receive, send)
        hits.append(now)
        if not is_post:
            return await self.app(scope, receive, send)
        is_image = scope["path"] == "/api/v1/analyses/image"
        media = request.headers.get("content-type", "").split(";")[0].strip().lower()
        allowed = FORMATS if is_image else {"application/json"}
        if media not in allowed:
            return await error(request, 415)(scope, receive, send)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > (MAX_BYTES if is_image else 65536):
                return await error(request, 413)(scope, receive, send)
            body.extend(chunk)
            if not message.get("more_body", False):
                break

        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)
