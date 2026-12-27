"""Produce a Vietnamese report from verified rule identifiers, never raw submissions."""

from typing import Literal

from pydantic import BaseModel

from .content_agent import ContentSignals, Span
from .risk import RULES, Assessment

Status = Literal["queued", "running", "completed", "failed", "cancelled"]

EXPLANATIONS = {
    "credential_request": (
        "Có yêu cầu tiết lộ mã xác thực hoặc mật khẩu. "
        "Người khác có thể dùng thông tin này để truy cập tài khoản."
    ),
    "urgent_transfer": "Yêu cầu chuyển tiền gấp có thể khiến bạn bỏ qua bước kiểm tra người nhận.",
    "account_threat": "Lời đe dọa khóa tài khoản có thể tạo áp lực buộc bạn hành động ngay.",
    "bank_claim": "Có nhắc đến đại diện ngân hàng gần một dấu hiệu cần kiểm tra.",
    "job_fee": "Yêu cầu nộp phí tuyển dụng có thể khiến bạn mất tiền trước khi nhận việc.",
    "guaranteed_return": "Lời hứa lợi nhuận hoặc lãi theo ngày chưa có bằng chứng bảo đảm.",
    "mixed_script": "Tên miền trộn nhiều hệ chữ có ký tự dễ nhìn nhầm.",
    "brand_mismatch": "Tên miền giống tên ngân hàng nhưng nằm ngoài danh sách đối chiếu.",
    "ip_host": "Liên kết dùng địa chỉ IP nên khó nhận biết tổ chức đứng sau.",
    "plain_http": "Liên kết dùng HTTP nên thông tin nhập vào có thể bị đọc trên đường truyền.",
    "short_link": "Liên kết rút gọn che địa chỉ đích cuối cùng.",
    "external_target": "Liên kết chứa địa chỉ khác. Chưa xác minh có chuyển hướng hay không.",
}

# Priority follows the action needed. Several findings can lead to one recommendation.
ADVICE = (
    (
        {"credential_request"},
        "Giữ kín OTP, mật khẩu và mã PIN, kể cả khi người hỏi tự xưng là nhân viên ngân hàng.",
    ),
    (
        {"urgent_transfer"},
        "Tạm dừng chuyển tiền. Gọi cho người yêu cầu bằng số bạn đã lưu để xác nhận.",
    ),
    ({"job_fee"}, "Không nạp tiền để nhận việc. Xác minh tin tuyển dụng trực tiếp với công ty."),
    (
        {"guaranteed_return"},
        "Chưa chuyển tiền đầu tư. Kiểm tra độc lập đơn vị chào mời và các rủi ro của sản phẩm.",
    ),
    (
        {"bank_claim", "account_threat", "brand_mismatch"},
        "Tự mở ứng dụng ngân hàng hoặc gọi số trên thẻ để kiểm tra thông báo.",
    ),
    (
        {
            "mixed_script",
            "brand_mismatch",
            "ip_host",
            "plain_http",
            "short_link",
            "external_target",
        },
        "Không nhập thông tin qua liên kết này. Tự mở ứng dụng hoặc trang chính thức bạn đã biết.",
    ),
)
FALLBACK = "Xác minh qua kênh liên lạc bạn đã biết trước khi cung cấp thông tin hoặc chuyển tiền."
RECOVERY = (
    "Nếu đã tiết lộ thông tin ngân hàng hoặc chuyển tiền đáng ngờ, "
    "hãy liên hệ ngay ngân hàng qua kênh chính thức."
)


class Evidence(BaseModel):
    source: str
    code: str
    explanation: str
    spans: list[Span]


class Report(BaseModel):
    agent: Literal["response-vi-v1"] = "response-vi-v1"
    detector: Literal["content-link-v1"]
    offset_unit: Literal["unicode_code_point"]
    state: Literal["insufficient_evidence", "partial", "awaiting_calibration"]
    summary: str
    evidence: list[Evidence]
    actions: list[str]
    limitations: list[str]
    links_checked: int
    invalid_links: int
    skipped_links: int


class ReportResponse(BaseModel):
    status: Status
    message: str
    report: Report | None = None


def respond(
    status: Status, signals: ContentSignals | None, assessment: Assessment | None, size: int
) -> ReportResponse:
    if status != "completed":
        message = {
            "queued": "Yêu cầu đang chờ xử lý.",
            "running": "Hệ thống đang phân tích. Vui lòng kiểm tra lại sau.",
            "failed": "Phân tích thất bại. Chưa thể kết luận. Hãy xem lịch sử xử lý.",
            "cancelled": "Yêu cầu đã bị hủy.",
        }[status]
        return ReportResponse(status=status, message=message)
    if signals is None or assessment is None:
        return ReportResponse(
            status=status, message="Thiếu kết quả đã kiểm chứng. Hãy gửi yêu cầu mới."
        )

    evidence = []
    codes = set()
    families = set()
    for item in signals.findings:
        rule = RULES.get((item.source, item.code))
        if (
            not rule
            or item.code not in EXPLANATIONS
            or item.code in codes
            or not item.spans
            or any(not 0 <= span.start < span.end <= size for span in item.spans)
        ):
            raise ValueError("Invalid stored evidence")
        codes.add(item.code)
        families.add(rule[0])
        evidence.append(
            Evidence(
                source=item.source,
                code=item.code,
                explanation=EXPLANATIONS[item.code],
                spans=item.spans,
            )
        )

    partial = bool(signals.invalid_links or signals.skipped_links)
    expected = (
        "partial" if partial else ("awaiting_calibration" if evidence else "insufficient_evidence")
    )
    if (
        assessment.state != expected
        or len(families) != assessment.evidence_groups
        or partial != (signals.coverage == "partial")
        or bool(evidence) != (signals.outcome == "signals_found")
        or min(signals.links_checked, signals.invalid_links, signals.skipped_links) < 0
    ):
        raise ValueError("Inconsistent stored assessment")

    summary = (
        f"Phát hiện {len(evidence)} dấu hiệu cần kiểm tra."
        if evidence
        else "Chưa đủ bằng chứng để kết luận. Nội dung vẫn có thể tiềm ẩn rủi ro."
    )
    limitations = [
        "Hệ thống chưa xác minh danh tính người gửi hoặc mức độ an toàn của nội dung.",
        "Chưa công bố điểm rủi ro vì các ngưỡng còn trong quá trình đánh giá.",
    ]
    if partial:
        summary = "Chỉ kiểm tra được một phần nội dung. " + summary
        limitations.insert(
            0,
            f"Có {signals.invalid_links} liên kết không hợp lệ và "
            f"{signals.skipped_links} liên kết vượt giới hạn kiểm tra.",
        )
    if signals.links_checked or partial:
        limitations.append(
            "Hệ thống không mở liên kết, theo chuyển hướng hoặc tra cứu danh tiếng trang web."
        )
    actions = [action for triggers, action in ADVICE if triggers & codes]
    if partial and not any(item.source == "url-rules-v1" for item in evidence):
        actions.append("Tránh mở liên kết chưa kiểm tra được. Hãy xác minh qua kênh độc lập.")
    if not actions:
        actions.append(FALLBACK)
    if codes & {
        "credential_request",
        "urgent_transfer",
        "job_fee",
        "guaranteed_return",
        "bank_claim",
        "brand_mismatch",
    }:
        actions.append(RECOVERY)
    return ReportResponse(
        status=status,
        message="Đã tạo báo cáo.",
        report=Report(
            detector=signals.agent,
            offset_unit=signals.offset_unit,
            state=assessment.state,
            summary=summary,
            evidence=evidence,
            actions=actions,
            limitations=limitations,
            links_checked=signals.links_checked,
            invalid_links=signals.invalid_links,
            skipped_links=signals.skipped_links,
        ),
    )


def render_text(report: Report) -> str:
    lines = ["DeepGuard AI · Kiểm chứng trước khi tin", "", report.summary, "", "Việc nên làm"]
    lines.extend(f"{i}. {action}" for i, action in enumerate(report.actions, 1))
    if report.evidence:
        lines.extend(
            [
                "",
                "Dấu hiệu phát hiện",
                "Vị trí tính theo điểm mã Unicode trong nội dung gốc, bắt đầu từ 1.",
            ]
        )
        for item in report.evidence:
            locations = ", ".join(f"{span.start + 1}–{span.end}" for span in item.spans)
            lines.extend(
                [f"- {item.explanation}", f"  Vị trí {locations} · {item.source} · {item.code}"]
            )
    lines.extend(
        ["", f"Số liên kết khác nhau đã kiểm tra: {report.links_checked}", "Giới hạn của báo cáo"]
    )
    lines.extend(f"- {limit}" for limit in report.limitations)
    lines.append(f"\nBộ phân tích {report.detector} · Báo cáo {report.agent}")
    return "\n".join(lines) + "\n"
