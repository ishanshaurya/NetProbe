from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

PHASES = ("dns", "tcp", "tls", "ttfb", "download")


class ProbeError(Exception):
    def __init__(self, phase: str, message: str):
        super().__init__(f"{phase}: {message}")
        self.phase = phase


@dataclass(frozen=True)
class Target:
    scheme: str
    host: str
    port: int
    path: str

    @property
    def is_tls(self) -> bool:
        return self.scheme == "https"

    @property
    def host_header(self) -> str:
        host = f"[{self.host}]" if ":" in self.host else self.host
        default = 443 if self.is_tls else 80
        return host if self.port == default else f"{host}:{self.port}"

    @property
    def url(self) -> str:
        return f"{self.scheme}://{self.host_header}{self.path}"


def parse_target(url: str) -> Target:
    if "://" not in url:
        url = "https://" + url
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"unsupported URL: {url}")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    return Target(parts.scheme, parts.hostname, port, path)


@dataclass(frozen=True)
class PhaseTimings:
    """All values in milliseconds. `tls` is None for plain HTTP."""

    dns: float
    tcp: float
    tls: float | None
    ttfb: float
    download: float

    def items(self) -> list[tuple[str, float]]:
        return [(p, getattr(self, p)) for p in PHASES if getattr(self, p) is not None]

    @property
    def total(self) -> float:
        return sum(v for _, v in self.items())


@dataclass(frozen=True)
class RunResult:
    timings: PhaseTimings
    status: int
    size: int
    ip: str
    tls_version: str | None
