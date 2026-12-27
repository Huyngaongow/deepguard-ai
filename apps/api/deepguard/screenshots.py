"""Bounded, offline screenshot extraction. Extracted strings live only in the worker."""

import io
import os
import subprocess
from typing import Literal

import zxingcpp
from PIL import Image, ImageDraw, ImageOps
from pydantic import BaseModel

from .content_agent import analyze_content
from .response_agent import Report, render_text, respond
from .risk import assess

MAX_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 4_000_000
MAX_EDGE = 4096
MAX_QR = 8
FORMATS = {"image/png": "PNG", "image/jpeg": "JPEG"}


def open_image(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data), formats=list(FORMATS.values()))
    if max(image.size) > MAX_EDGE or image.width * image.height > MAX_PIXELS:
        image.close()
        raise ValueError("image dimensions")
    if getattr(image, "is_animated", False):
        image.close()
        raise ValueError("animated image")
    return image


def validate_image(data: bytes, media: str) -> None:
    with open_image(data) as image:
        if image.format != FORMATS[media]:
            raise ValueError("media mismatch")
        if image.format == "JPEG" and not data.endswith(b"\xff\xd9"):
            raise ValueError("incomplete JPEG")
        image.verify()
    # Some decoders verify headers only. Reject broken pixels before enqueueing.
    with open_image(data) as image:
        image.load()


class ImageSection(BaseModel):
    source: Literal["OCR", "QR"]
    length: int
    report: Report


class ImageReport(BaseModel):
    kind: Literal["image"] = "image"
    sections: list[ImageSection]
    notices: list[str]


def image_report(data: bytes) -> ImageReport:
    with open_image(data) as original:
        oriented = ImageOps.exif_transpose(original)
        if oriented.has_transparency_data:
            rgba = oriented.convert("RGBA")
            image = Image.new("RGB", rgba.size, "white")
            image.paste(rgba, mask=rgba.getchannel("A"))
        else:
            image = oriented.convert("RGB")
    sections = []
    notices = []

    def analyze(source: Literal["OCR", "QR"], value: str) -> None:
        value = value.replace("\x00", "").strip()
        if not value:
            return
        if len(value) > 10000:
            notices.append(f"{source}: nội dung vượt giới hạn 10.000 ký tự, đã bỏ qua.")
            return
        verified = assess("text", value, analyze_content("text", value))
        response = respond("completed", verified, verified.assessment, len(value))
        if response.report is None:
            raise ValueError("missing report")
        sections.append(ImageSection(source=source, length=len(value), report=response.report))

    codes = zxingcpp.read_barcodes(image, formats=zxingcpp.BarcodeFormat.QRCode)
    if len(codes) > MAX_QR:
        notices.append("Chỉ phân tích tám mã QR đầu tiên.")
    draw = ImageDraw.Draw(image)
    for index, code in enumerate(codes):
        pos = code.position
        corners = (pos.top_left, pos.top_right, pos.bottom_right, pos.bottom_left)
        draw.polygon([(p.x, p.y) for p in corners], fill="white")
        if index < MAX_QR:
            try:
                analyze("QR", code.bytes.decode("utf-8"))
            except UnicodeDecodeError:
                notices.append("Đã bỏ qua một mã QR chứa dữ liệu ngoài văn bản UTF-8.")

    # Pass only raster pixels to Tesseract, stripping filenames and metadata.
    pixels = io.BytesIO()
    image.convert("L").save(pixels, format="PPM")
    env = {**os.environ, "OMP_THREAD_LIMIT": "1"}
    try:
        languages = subprocess.check_output(
            ["tesseract", "--list-langs"], stderr=subprocess.DEVNULL, timeout=2, env=env
        ).splitlines()
        if not {b"vie", b"eng"}.issubset(languages):
            raise OSError("missing language data")
        result = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "vie+eng", "--psm", "11"],
            input=pixels.getvalue(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=12,
            env=env,
        )
    except (OSError, subprocess.SubprocessError):
        if not sections:
            raise
        notices.append("OCR chưa hoàn tất. Báo cáo chỉ có kết quả QR.")
    else:
        analyze("OCR", result.stdout.decode("utf-8"))

    if not sections:
        notices.append("Chưa đọc được nội dung để phân tích. Hãy thử ảnh rõ hơn.")
    notices.append("OCR có thể đọc sai dấu hoặc bỏ sót chữ và mã QR. Hãy đối chiếu với ảnh gốc.")
    return ImageReport(sections=sections, notices=notices)


def render_image_text(report: ImageReport) -> str:
    lines = ["DeepGuard AI · Phân tích ảnh", *report.notices]
    for i, section in enumerate(report.sections, 1):
        lines.extend([f"\n{i}. Nguồn {section.source}", render_text(section.report)])
    return "\n".join(lines) + "\n"
