"""Exercise the production web build and API on disposable loopback ports."""

import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from urllib.error import URLError
from urllib.request import urlopen


@contextmanager
def server(args, path, cwd, env):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    origin = f"http://127.0.0.1:{port}"
    with subprocess.Popen([*args, "--port", port], cwd=cwd, env=env) as proc:
        try:
            for _ in range(60):
                if proc.poll() is not None:
                    raise RuntimeError("Server exited unexpectedly")
                try:
                    with urlopen(origin + path, timeout=3):
                        break
                except URLError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Startup timed out")
            yield origin
        finally:
            proc.terminate()
            proc.wait(timeout=10)


def smoke(url):
    api_env = {**os.environ, "DATABASE_URL": url}
    api = [sys.executable, "-m", "uvicorn", "deepguard.main:app", "--no-access-log"]
    web = ["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1"]
    with server(api, "/health", ".", api_env) as origin:
        env = {**os.environ, "API_ORIGIN": origin, "NEXT_TELEMETRY_DISABLED": "1"}
        with server(web, "/", "../web", env) as site:
            for revision, expected in [("base", "Chưa sẵn sàng"), ("head", "Sẵn sàng")]:
                subprocess.run(
                    [sys.executable, "-m", "alembic", "upgrade", revision], check=True, env=api_env
                )
                with urlopen(site, timeout=10) as response:
                    html = response.read().decode()
                    assert "Đã kết nối" in html and expected in html
                    assert response.headers["X-Content-Type-Options"] == "nosniff"
                print("HTTP smoke OK:", revision)
