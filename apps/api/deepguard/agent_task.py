"""One bounded invocation of the offline agent."""

import json
import sys

from .content_agent import analyze_content


def main() -> None:
    payload = json.load(sys.stdin.buffer)
    kind = payload["kind"]
    if kind not in ("text", "url"):
        raise ValueError("Unsupported input kind")
    output = analyze_content(kind, payload["content"])
    sys.stdout.buffer.write(output.model_dump_json().encode("utf-8"))


if __name__ == "__main__":
    main()
