from netprobe.models import PhaseTimings, ProbeError, RunResult, Target
from netprobe.probes import dns, http, tcp, tls


def measure_once(target: Target, timeout: float, cafile: str | None = None) -> RunResult:
    """One cold request on a fresh connection: DNS -> TCP -> TLS -> request/response."""
    infos, dns_ms = dns.resolve(target.host, target.port)
    sock, ip, tcp_ms = tcp.connect(infos, timeout)
    tls_ms = version = None
    try:
        if target.is_tls:
            sock, version, tls_ms = tls.handshake(sock, target.host, cafile)
        response = http.fetch(sock, target)
    finally:
        sock.close()
    timings = PhaseTimings(dns_ms, tcp_ms, tls_ms, response.ttfb_ms, response.download_ms)
    return RunResult(timings, response.status, response.size, ip, version)


def measure(
    target: Target, runs: int, timeout: float, cafile: str | None = None
) -> tuple[list[RunResult], list[ProbeError]]:
    results: list[RunResult] = []
    failures: list[ProbeError] = []
    for _ in range(runs):
        try:
            results.append(measure_once(target, timeout, cafile))
        except ProbeError as e:
            failures.append(e)
    return results, failures
