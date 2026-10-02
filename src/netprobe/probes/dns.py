import socket
from time import perf_counter

from netprobe.models import ProbeError
from netprobe.timing import elapsed_ms


def resolve(host: str, port: int) -> tuple[list, float]:
    start = perf_counter()
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise ProbeError("dns", str(e)) from e
    return infos, elapsed_ms(start)
