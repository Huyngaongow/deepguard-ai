"""Measure the local production web/API/worker lifecycle with synthetic, offline fixtures."""

import argparse
import csv
import io
import json
import random
import secrets
import sys
import time
from collections import Counter
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from uuid import UUID, uuid4

import zxingcpp
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CASES = Path(__file__).with_name("workflow_cases.json")
ROOT = "/api/v1/analyses"
COLUMNS = (
    "round",
    "id",
    "mode",
    "scenario",
    "sources",
    "codes",
    "states",
    "notices",
    "report_ms",
    "lifecycle_ms",
    "outcome",
)


def payload(case, font):
    mode, value = case["mode"], case["content"]
    if mode in ("text", "url"):
        return ROOT, "application/json", json.dumps({"kind": mode, "content": value}).encode()
    style = case["style"]
    if mode == "qr":
        code = zxingcpp.create_barcode(value, zxingcpp.BarcodeFormat.QRCode)
        pixels = zxingcpp.write_barcode_to_image(code, scale=5)
        image = Image.frombytes("L", (pixels.shape[1], pixels.shape[0]), bytes(pixels))
        if style == "rotated":
            image = image.transpose(Image.Transpose.ROTATE_90)
        elif style == "damaged":
            ImageDraw.Draw(image).rectangle((0, 0, image.width * 2 // 3, image.height), fill=255)
    else:
        dark = style == "dark"
        image = Image.new("L", (740, 160), 25 if dark else 255)
        if style != "blank":
            face = ImageFont.truetype(font, 16 if style == "blur" else 30)
            ImageDraw.Draw(image).text((18, 36), value, font=face, fill=245 if dark else 15)
        if style == "blur":
            image = image.filter(ImageFilter.GaussianBlur(2))
    buffer = io.BytesIO()
    fmt = "JPEG" if style == "jpeg" else "PNG"
    image.save(buffer, format=fmt)
    return ROOT + "/image", f"image/{fmt.lower()}", buffer.getvalue()


def request(method, path, headers, expected, body=None, *, media_type=None):
    # Relative routes only. Never contact a submitted address or follow redirects.
    conn = HTTPConnection("127.0.0.1", 3000, timeout=12)
    try:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        data = response.read()
        if response.status != expected:
            raise RuntimeError(f"{method} expected HTTP {expected}, got {response.status}")
        if media_type and response.headers.get_content_type() != media_type:
            raise ValueError(f"{method} expected {media_type}")
        return data
    finally:
        conn.close()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_report(data, is_image):
    require(data["status"] == "completed", "unexpected report status")
    report = data["report"]
    if is_image:
        require(report["kind"] == "image" and report["notices"], "missing image limitations")
        parts = [(s["source"], s["report"]) for s in report["sections"]]
        require(all(s in {"QR", "OCR"} for s, _ in parts), "unexpected image source")
    else:
        parts = [("input", report)]
    codes = set()
    states = set()
    for _, section in parts:
        require(section["actions"] and section["limitations"], "incomplete report")
        codes.update(e["code"] for e in section["evidence"])
        states.add(section["state"])
    return {
        "sources": ",".join(s for s, _ in parts),
        "codes": ",".join(sorted(codes)),
        "states": ",".join(sorted(states)),
        "notices": len(report["notices"]) if is_image else 0,
    }, [s["summary"] for _, s in parts] or report["notices"]


def measure(case, fixture, row):
    path, media, body = fixture
    auth = {"Authorization": "Bearer " + secrets.token_hex(32)}
    headers = {**auth, "Content-Type": media, "Idempotency-Key": str(uuid4())}
    start = time.monotonic()
    receipt = json.loads(request("POST", path, headers, 202, body))
    base = ROOT + "/" + str(UUID(receipt["id"]))
    try:
        image = case["mode"] in {"ocr", "qr"}
        require(receipt["kind"] == ("image" if image else case["mode"]), "wrong receipt kind")
        while time.monotonic() - start < 60:
            time.sleep(0.5)
            events = json.loads(request("GET", base + "/events", auth, 200))
            stages = [event["status"] for event in events]
            require(stages, "missing event history")
            if stages[-1] == "completed":
                require(stages[0] == "queued" and "running" in stages, "missing worker history")
                break
            require(stages[-1] in {"running", "queued"}, "worker failed")
        else:
            raise TimeoutError("worker deadline")
        data = json.loads(request("GET", base + "/report", auth, 200))
        row["report_ms"] = round(1000 * (time.monotonic() - start))
        fields, summaries = inspect_report(data, image)
        row.update(fields)
        exported = request(
            "GET", base + "/report?download=true", auth, 200, media_type="text/plain"
        ).decode()
        require(all(s in exported for s in summaries), "TXT and JSON disagree")
    finally:
        request("DELETE", base, auth, 204)
        request("GET", base + "/report", auth, 404)
    row["lifecycle_ms"] = round(1000 * (time.monotonic() - start))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", default="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    fixtures = {c["id"]: payload(c, args.font) for c in cases}
    require(len(fixtures) == len(cases), "duplicate case ID")
    writer = csv.DictWriter(sys.stdout, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    failures = Counter()
    for round_id in range(1, args.rounds + 1):
        order = list(cases)
        random.Random(210 + round_id).shuffle(order)
        for case in order:
            start = time.monotonic()
            row = {k: case[k] for k in ("id", "mode", "scenario")}
            row.update({"round": round_id, "outcome": "ok"})
            try:
                measure(case, fixtures[case["id"]], row)
            except (HTTPException, KeyError, OSError, RuntimeError, ValueError) as error:
                row["outcome"] = f"{type(error).__name__}: {error}"
                failures[row["outcome"]] += 1
            writer.writerow(row)
            sys.stdout.flush()
            # Keep sequential requests within the production read and write quotas.
            time.sleep(max(0, 3 - (time.monotonic() - start)))
    if failures:
        print(dict(failures), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
