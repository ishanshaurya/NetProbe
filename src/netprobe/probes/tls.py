import socket
import ssl
from time import perf_counter

from netprobe.models import ProbeError
from netprobe.timing import elapsed_ms


def handshake(
    sock: socket.socket, host: str, cafile: str | None = None
) -> tuple[ssl.SSLSocket, str | None, float]:
    context = ssl.create_default_context(cafile=cafile)
    start = perf_counter()
    try:
        secured = context.wrap_socket(sock, server_hostname=host)
    except OSError as e:
        sock.close()
        raise ProbeError("tls", str(e)) from e
    return secured, secured.version(), elapsed_ms(start)
