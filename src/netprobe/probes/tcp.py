import socket
from time import perf_counter

from netprobe.models import ProbeError
from netprobe.timing import elapsed_ms


def _connect_one(info: tuple, timeout: float) -> socket.socket:
    family, socktype, proto, _, sockaddr = info
    sock = socket.socket(family, socktype, proto)
    sock.settimeout(timeout)
    try:
        sock.connect(sockaddr)
    except OSError:
        sock.close()
        raise
    return sock


def connect(infos: list, timeout: float) -> tuple[socket.socket, str, float]:
    """Try each resolved address in order (like create_connection); fallbacks count as TCP time."""
    start = perf_counter()
    last_error: OSError | None = None
    for info in infos:
        try:
            sock = _connect_one(info, timeout)
        except OSError as e:
            last_error = e
            continue
        return sock, info[4][0], elapsed_ms(start)
    raise ProbeError("tcp", str(last_error))
