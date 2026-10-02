import re
import socket
from time import perf_counter
from typing import NamedTuple

from netprobe import __version__
from netprobe.models import ProbeError, Target
from netprobe.timing import elapsed_ms

_STATUS = re.compile(rb"HTTP/\d(?:\.\d)? (\d{3})")
_RECV = 65536


class Response(NamedTuple):
    status: int
    size: int
    ttfb_ms: float
    download_ms: float


def fetch(sock: socket.socket, target: Target) -> Response:
    """TTFB = request sent -> first response byte. Download = first byte -> connection close."""
    request = (
        f"GET {target.path} HTTP/1.1\r\n"
        f"Host: {target.host_header}\r\n"
        f"User-Agent: netprobe/{__version__}\r\n"
        "Accept: */*\r\n"
        "Connection: close\r\n\r\n"
    ).encode()
    phase = "ttfb"
    try:
        start = perf_counter()
        sock.sendall(request)
        first = sock.recv(_RECV)
        ttfb = elapsed_ms(start)
        if not first:
            raise ProbeError("ttfb", "connection closed before any response")
        phase = "download"
        size = len(first)
        download_start = perf_counter()
        while chunk := sock.recv(_RECV):
            size += len(chunk)
        download = elapsed_ms(download_start)
    except OSError as e:
        raise ProbeError(phase, str(e)) from e
    match = _STATUS.match(first)
    return Response(int(match.group(1)) if match else 0, size, ttfb, download)
