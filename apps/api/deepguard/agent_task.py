"""One bounded invocation of the offline agent."""

import json
import subprocess
import sys

from .content_agent import analyze_content


def main() -> None:
    if sys.argv[1:] == ["image"]:
        if sys.platform.startswith("linux"):
            import resource

            resource.setrlimit(resource.RLIMIT_AS, (768 << 20, 768 << 20))
            resource.setrlimit(resource.RLIMIT_CPU, (16, 18))
        from .screenshots import MAX_BYTES, image_report

        data = sys.stdin.buffer.read(MAX_BYTES + 1)
        if not 0 < len(data) <= MAX_BYTES:
            raise ValueError("image size")
        try:
            report = image_report(data)
        except subprocess.TimeoutExpired:
            raise SystemExit(124) from None
        sys.stdout.buffer.write(report.model_dump_json().encode())
        return
    payload = json.load(sys.stdin.buffer)
    kind = payload["kind"]
    if kind not in ("text", "url"):
        raise ValueError("Unsupported input kind")
    output = analyze_content(kind, payload["content"])
    sys.stdout.buffer.write(output.model_dump_json().encode("utf-8"))


if __name__ == "__main__":
    main()
