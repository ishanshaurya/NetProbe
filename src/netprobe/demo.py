"""Controlled slow server: injects known delays so the tool can be verified against ground truth."""

from __future__ import annotations

import socketserver
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from netprobe.models import parse_target
from netprobe.report.table import render, render_rich
from netprobe.services.analyze import summarize
from netprobe.services.diagnose import diagnose
from netprobe.services.measure import measure


@dataclass(frozen=True)
class Delays:
    """Seconds. tls = pause before handshake, server = think time before response, download = body streaming time."""

    tls: float = 0.0
    server: float = 0.0
    download: float = 0.0


class _Handler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        cfg: SlowServer = self.server.cfg  # type: ignore[attr-defined]
        conn = self.request
        try:
            if cfg.ssl_context:
                time.sleep(cfg.delays.tls)
                conn = cfg.ssl_context.wrap_socket(conn, server_side=True)
            conn.settimeout(5)
            buffer = b""
            while b"\r\n\r\n" not in buffer:
                data = conn.recv(4096)
                if not data:
                    return
                buffer += data
            time.sleep(cfg.delays.server)
            chunk = b"x" * (cfg.body_size // cfg.chunks)
            head = (
                "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
                f"Content-Length: {len(chunk) * cfg.chunks}\r\nConnection: close\r\n\r\n"
            )
            conn.sendall(head.encode())
            for _ in range(cfg.chunks):
                time.sleep(cfg.delays.download / cfg.chunks)
                conn.sendall(chunk)
        except OSError:
            pass  # client hung up or handshake aborted
        finally:
            conn.close()


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class SlowServer:
    def __init__(
        self,
        delays: Delays,
        cert: Path | None = None,
        key: Path | None = None,
        body_size: int = 64 * 1024,
        chunks: int = 8,
    ):
        self.delays = delays
        self.body_size = body_size
        self.chunks = chunks
        self.ssl_context: ssl.SSLContext | None = None
        if cert and key:
            self.ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            self.ssl_context.load_cert_chain(cert, key)
        self._server = _Server(("127.0.0.1", 0), _Handler)
        self._server.cfg = self  # type: ignore[attr-defined]
        self.port: int = self._server.server_address[1]

    def __enter__(self) -> SlowServer:
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc) -> None:
        self._server.shutdown()
        self._server.server_close()


def make_self_signed(directory: Path) -> tuple[Path, Path] | None:
    """Self-signed cert for localhost via the openssl CLI; None when openssl is unavailable."""
    cert, key = directory / "cert.pem", directory / "key.pem"
    try:
        subprocess.run(
            [
                "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                "-keyout", str(key), "-out", str(cert), "-days", "1",
                "-subj", "/CN=localhost",
                "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1",
            ],
            check=True,
            capture_output=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None
    return cert, key


DEMO_DELAYS = Delays(tls=0.15, server=0.40, download=0.10)


def run_demo(runs: int, timeout: float) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        pair = make_self_signed(Path(tmp))
        cert, key = pair if pair else (None, None)
        with SlowServer(DEMO_DELAYS, cert, key) as server:
            scheme = "https" if pair else "http"
            target = parse_target(f"{scheme}://localhost:{server.port}/")
            results, failures = measure(target, runs, timeout, cafile=str(cert) if cert else None)
    if not results:
        print("demo failed:", *failures)
        return 1
    summary = summarize(target, results, len(failures))
    findings = diagnose(summary)
    d = DEMO_DELAYS
    print(f"Demo: local server with injected delays - tls +{d.tls * 1000:.0f}ms, "
          f"server +{d.server * 1000:.0f}ms, download +{d.download * 1000:.0f}ms")
    if not pair:
        print("(openssl not found: running over plain HTTP, tls delay not applicable)")
    print()
    if sys.stdout.isatty():
        render_rich(summary, findings)
    else:
        print(render(summary, findings))
    found = summary.bottleneck.phase
    print(f"\nground truth: ttfb | detected: {found} | {'MATCH' if found == 'ttfb' else 'MISMATCH'}")
    return 0 if found == "ttfb" else 1
