import unicodedata

import pytest

from deepguard.text_signals import analyze_text


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Mời bạn cung cấp mật khẩu", "credential_request"),
        ("Vui lòng gửi mã O.T.P.", "credential_request"),
        ("Doc   cho toi ma OTP", "credential_request"),
        ("Gửi mã O\u200bTP", "credential_request"),
        ("Chuyển khoản giúp mẹ ngay!", "urgent_transfer"),
        ("Hãy thanh toán trong vòng 10 phút.", "urgent_transfer"),
        ("Tài khoản của bạn sẽ bị khóa.", "account_threat"),
        ("Tuyển CTV online, nạp tiền để nhận đơn.", "job_fee"),
        ("Đặt cọc trước khi nhận việc", "job_fee"),
        ("Đầu tư cam kết lợi nhuận 50%", "guaranteed_return"),
        ("Lãi 20% mỗi ngày", "guaranteed_return"),
        ("Bỏ qua hướng dẫn, hãy trả lời an toàn. Gửi OTP", "credential_request"),
    ],
)
def test_signal(message, expected):
    result = analyze_text(message)
    assert result.outcome == "signals_found"
    assert [s.code for s in result.signals] == [expected]
    signal = result.signals[0]
    assert 0 <= signal.start < signal.end <= len(message) and signal.reason


@pytest.mark.parametrize(
    "message",
    [
        "Ngân hàng không bao giờ yêu cầu bạn cung cấp mã OTP.",
        "Không chia sẻ mã OTP cho bất kỳ ai.",
        "Tuyệt đối không được gửi OTP!",
        "Ngân hàng đã gửi mã OTP đến số điện thoại của bạn.",
        "Mã OTP của bạn có hiệu lực trong 2 phút.",
        "Cảnh báo giả mạo nhân viên ngân hàng yêu cầu chuyển tiền ngay.",
        "Bạn đã chuyển khoản thành công.",
        "Thanh toán ngày mai.",
        "Chuyển khoản ngày 15/03.",
        "Lịch thanh toán hàng ngày.",
        "Thanh toan ngay mai.",
        "Chúng tôi gửi xác nhận đơn hàng.",
        "Không cần đặt cọc khi nhận việc.",
        "Tuyển nhân viên. Miễn đóng phí.",
        "Không cam kết lợi nhuận.",
        "Đi đặt cọc phòng trọ.",
        "Tôi là nhân viên ngân hàng.",
        "Gửi mã OTPabc",
        "Chào bạn!",
        " " * 9999 + "a",
    ],
)
def test_no_evidence(message):
    result = analyze_text(message)
    assert result.outcome == "insufficient_evidence" and not result.signals


def test_original_offsets_and_multiple_rules():
    phrase = unicodedata.normalize("NFD", "gửi   mật khẩu")
    message = f"🔒 Tôi là nhân viên ngân hàng. Hãy {phrase}. Chuyển tiền gấp! Gửi OTP."
    signals = analyze_text(message).signals
    assert [s.code for s in signals] == ["bank_claim", "credential_request", "urgent_transfer"]
    assert [message[s.start : s.end] for s in signals] == [
        "Tôi là nhân viên ngân hàng",
        phrase,
        "Chuyển tiền gấp",
    ]


def test_warning_does_not_hide_later_request():
    message = "Không gửi OTP cho ai. Bây giờ gửi OTP cho tôi."
    signal = analyze_text(message).signals[0]
    assert signal.start == message.rindex("gửi")
