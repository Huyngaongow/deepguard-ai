"""Local Vietnamese text rules. All offsets refer to the original Unicode string."""

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel


class Signal(BaseModel):
    code: str
    start: int
    end: int
    reason: str


class TextSignals(BaseModel):
    source: Literal["vi-rules-v1"] = "vi-rules-v1"
    offset_unit: Literal["unicode_code_point"] = "unicode_code_point"
    outcome: Literal["signals_found", "insufficient_evidence"]
    signals: list[Signal]


@dataclass(frozen=True)
class Rule:
    code: str
    reason: str
    expression: str
    context: str | None = None
    requires_any: tuple[str, ...] = ()


TRANSFER = r"(?:chuyen (?:khoan|tien)|gui tien|nop tien|thanh toan)"
SECRETS = r"(?:(?:ma )?o[ .-]?t[ .-]?p|ma xac thuc|ma xac minh|mat khau|ma pin)"
URGENT = r"(?:ngay(?! (?:mai|kia|mot|hom|thu|\d))|gap|lap tuc|trong (?:vong )?\d{1,3} (?:phut|gio))"
RULES = (
    Rule(
        "credential_request",
        "Tin nhắn yêu cầu tiết lộ mã xác thực hoặc thông tin đăng nhập.",
        rf"(?:gui|doc|dua|cung cap|chia se|chuyen|cho xin|tra loi)"
        rf"(?: lai)?(?: cho (?:toi|minh|em|anh|chi|chung toi|nhan vien))? {SECRETS}",
    ),
    Rule(
        "urgent_transfer",
        "Yêu cầu chuyển tiền kèm áp lực thời gian làm giảm cơ hội kiểm tra người nhận.",
        rf"(?:{TRANSFER}(?: \w+){{0,5}}? {URGENT}|{URGENT} (?:hay )?{TRANSFER})",
    ),
    Rule(
        "account_threat",
        "Lời đe dọa khóa tài khoản có thể gây áp lực buộc người nhận hành động.",
        r"(?:(?:tai khoan|the)(?: cua ban)? (?:sap|se)(?: bi)? "
        r"(?:khoa|tam khoa|dinh chi)|de tranh (?:bi )?khoa tai khoan)",
    ),
    Rule(
        "bank_claim",
        "Tin nhắn nhắc đến người đại diện ngân hàng gần một dấu hiệu đáng ngờ. "
        "Chưa xác minh được danh tính.",
        r"(?:(?:toi|em|minh|anh|chi) (?:la |ben )?(?:nhan vien |dai dien )?ngan hang"
        r"|(?:nhan vien|dai dien) ngan hang)",
        requires_any=("credential_request", "urgent_transfer", "account_threat"),
    ),
    Rule(
        "job_fee",
        "Nội dung tuyển dụng yêu cầu ứng tiền, đóng phí hoặc đặt cọc trước khi làm việc.",
        r"(?:dong phi|nop phi|dat coc|dong coc|chuyen coc|ung tien|nap tien|chuyen tien truoc)",
        r"tuyen dung|tuyen (?:ctv|cong tac vien|nhan vien)|viec lam|nhan viec|nhan don|"
        r"lam nhiem vu|thu viec|ung tuyen",
    ),
    Rule(
        "guaranteed_return",
        "Thông tin về lãi hằng ngày hoặc cam kết lợi nhuận cần được kiểm chứng.",
        r"(?:(?:cam ket|dam bao|bao dam) (?:muc )?(?:loi nhuan|lai suat|sinh loi|co lai|"
        r"khong (?:thua )?lo)|(?:dau tu|loi nhuan) (?:chac chan|khong rui ro)|"
        r"(?:lai|loi nhuan) \d{1,3}% (?:moi ngay|mot ngay|ngay))",
    ),
)

NEGATION = re.compile(
    r"\b(?:khong|dung|cho|tuyet doi khong|khong bao gio|khong nen|khong duoc|"
    r"khong can|khong yeu cau|khong bao gio yeu cau|mien|cam|da|vua|da duoc|"
    r"canh giac voi yeu cau|tu choi)(?: ban| quy khach| phai| nen| ai)? $"
)
WARNING = re.compile(
    r"\b(?:canh bao|canh giac|de phong|lua dao|ke gian|doi tuong|gia mao|"
    r"vi du|thu doan|co nen|bi yeu cau)\b"
)


def normalize(value: str) -> tuple[str, list[int]]:
    """Fold Vietnamese accents and spacing, retaining source index for each output character."""
    chars: list[str] = []
    positions: list[int] = []
    for index, char in enumerate(value):
        if unicodedata.category(char) == "Cf":
            continue
        for folded in unicodedata.normalize("NFKD", char.casefold()):
            if unicodedata.category(folded).startswith("M"):
                continue
            if folded.isspace():
                if chars and chars[-1] == " ":
                    continue
                folded = " "
            chars.append("d" if folded == "đ" else folded)
            positions.append(index)
    return "".join(chars), positions


def analyze_text(value: str, *, all_matches: bool = False) -> TextSignals:
    normalized, positions = normalize(value)
    candidates: dict[str, list[Signal]] = {}
    for rule in RULES:
        for match in re.finditer(rf"\b(?:{rule.expression})\b", normalized):
            start, end = match.span()
            prefix = normalized[max(0, start - 100) : start]
            clause = re.split(r"[.!?;]", prefix)[-1]
            if NEGATION.search(clause) or WARNING.search(clause):
                continue
            if rule.context:
                nearby = normalized[max(0, start - 120) : end + 120]
                if not re.search(rf"\b(?:{rule.context})\b", nearby):
                    continue
            stop = positions[end - 1] + 1
            while stop < len(value) and unicodedata.category(value[stop]).startswith("M"):
                stop += 1
            if rule.code == "urgent_transfer":
                original = unicodedata.normalize("NFC", value[positions[start] : stop].casefold())
                if re.search(r"\bngày\b", original) and "ngay" not in original:
                    continue
            candidates.setdefault(rule.code, []).append(
                Signal(code=rule.code, reason=rule.reason, start=positions[start], end=stop)
            )

    found = []
    for rule in RULES:
        for signal in candidates.get(rule.code, []):
            if rule.requires_any and not any(
                abs(other.start - signal.start) <= 200
                for code in rule.requires_any
                for other in candidates.get(code, [])
            ):
                continue
            found.append(signal)
            if not all_matches:
                break
    return TextSignals(
        outcome="signals_found" if found else "insufficient_evidence",
        signals=sorted(found, key=lambda signal: signal.start),
    )
