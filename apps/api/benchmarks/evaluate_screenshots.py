"""Reproduce the seven synthetic screenshot checks on Linux with a Vietnamese-capable TTF."""

import argparse
import io
import json
import os
import subprocess
import sys
import tempfile
import time

import zxingcpp
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def samples(font: str):
    code = zxingcpp.create_barcode("http://example.invalid/demo", zxingcpp.BarcodeFormat.QRCode)
    pixels = zxingcpp.write_barcode_to_image(code, scale=5)
    qr = Image.frombytes("L", (pixels.shape[1], pixels.shape[0]), bytes(pixels))
    for name, size in [
        ("vi", 32),
        ("en", 32),
        ("small", 12),
        ("blur", 19),
        ("qr", 0),
        ("mixed", 32),
        ("4mp", 32),
    ]:
        image = Image.new("L", (2000, 2000) if name == "4mp" else (900, 320), 255)
        if size:
            sentence = (
                "Review your payment details."
                if name == "en"
                else "Vui lòng gửi mã OTP để xác nhận."
            )
            ImageDraw.Draw(image).text(
                (20, 20), sentence, fill=0, font=ImageFont.truetype(font, size)
            )
        if name == "blur":
            image = image.filter(ImageFilter.GaussianBlur(2))
        if name in {"qr", "mixed", "4mp"}:
            image.paste(qr, (640, 115))
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        yield name, buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", default="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    for name, data in samples(parser.parse_args().font):
        with tempfile.TemporaryFile() as src, tempfile.TemporaryFile() as dst:
            src.write(data)
            src.seek(0)
            start = time.monotonic()
            with subprocess.Popen(
                [sys.executable, "-m", "deepguard.agent_task", "image"], stdin=src, stdout=dst
            ) as proc:
                _, status, usage = os.wait4(proc.pid, 0)
                proc.returncode = os.waitstatus_to_exitcode(status)
                if proc.returncode:
                    raise subprocess.CalledProcessError(proc.returncode, proc.args)
            duration = time.monotonic() - start
            dst.seek(0)
            sources = {
                s["source"]: [e["code"] for e in s["report"]["evidence"]]
                for s in json.load(dst)["sections"]
            }
        print(name, f"{duration:.2f} s", f"maxrss {usage.ru_maxrss / 1024:.1f} MiB", sources)


if __name__ == "__main__":
    main()
