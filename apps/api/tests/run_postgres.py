"""Start a password-protected disposable PostgreSQL cluster for the API suite."""

import os
import secrets
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import psycopg


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        data = str(Path(tmp) / "cluster")
        password = secrets.token_hex(24)
        pwfile = Path(tmp) / "password"
        pwfile.write_text(password, encoding="ascii")
        subprocess.run(
            [
                "initdb",
                "-D",
                data,
                "-U",
                "tester",
                "-A",
                "scram-sha-256",
                "--pwfile",
                str(pwfile),
                "--locale=C",
                "-E",
                "UTF8",
            ],
            check=True,
        )
        pwfile.unlink()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = str(sock.getsockname()[1])
        control = ["pg_ctl", "-D", data, "-w"]
        subprocess.run(
            [*control, "-l", str(Path(tmp) / "pg.log"), "-o", f"-h 127.0.0.1 -p {port}", "start"],
            check=True,
        )
        try:
            with psycopg.connect(
                host="127.0.0.1",
                port=port,
                user="tester",
                password=password,
                dbname="postgres",
                autocommit=True,
            ) as conn:
                conn.execute("CREATE DATABASE deepguard_test")
            url = f"postgresql+psycopg://tester:{password}@127.0.0.1:{port}/deepguard_test"
            subprocess.run(
                [sys.executable, "-m", "pytest", "-q"],
                env={**os.environ, "DATABASE_URL": url, "TEST_DATABASE_URL": url},
                check=True,
            )
            if "--smoke" in sys.argv:
                from smoke import smoke

                smoke(url)
        finally:
            subprocess.run([*control, "stop", "-m", "fast"], check=True)


if __name__ == "__main__":
    main()
