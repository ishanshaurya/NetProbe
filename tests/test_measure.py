"""Integration: inject a known delay into one layer, assert netprobe blames that layer."""

import socket
import time

import pytest

from netprobe.demo import Delays, SlowServer
from netprobe.models import parse_target
from netprobe.probes import dns, tcp
from netprobe.services.analyze import summarize
from netprobe.services.measure import measure

DELAY = 0.25
RUNS = 3


def phase_median(summary, phase):
    return next(p.median for p in summary.phases if p.phase == phase)


def probe(server, scheme="http", cafile=None):
    target = parse_target(f"{scheme}://127.0.0.1:{server.port}/")
    results, failures = measure(target, RUNS, timeout=5, cafile=cafile)
    assert not failures
    return summarize(target, results)


def test_server_think_time_is_blamed_on_ttfb():
    with SlowServer(Delays(server=DELAY)) as server:
        summary = probe(server)
    assert summary.bottleneck.phase == "ttfb"
    assert phase_median(summary, "ttfb") >= DELAY * 1000 * 0.95


def test_slow_body_is_blamed_on_download():
    with SlowServer(Delays(download=DELAY)) as server:
        summary = probe(server)
    assert summary.bottleneck.phase == "download"
    assert phase_median(summary, "download") >= DELAY * 1000 * 0.9
    assert summary.size > 64 * 1024


def test_slow_handshake_is_blamed_on_tls(cert_pair):
    cert, key = cert_pair
    with SlowServer(Delays(tls=DELAY), cert, key) as server:
        summary = probe(server, "https", cafile=str(cert))
    assert summary.bottleneck.phase == "tls"
    assert summary.tls_version.startswith("TLS")
    assert phase_median(summary, "tls") >= DELAY * 1000 * 0.95


def test_slow_resolver_is_blamed_on_dns(monkeypatch):
    real = socket.getaddrinfo

    def slow_getaddrinfo(*args, **kwargs):
        time.sleep(DELAY)
        return real(*args, **kwargs)

    monkeypatch.setattr(dns.socket, "getaddrinfo", slow_getaddrinfo)
    with SlowServer(Delays()) as server:
        summary = probe(server)
    assert summary.bottleneck.phase == "dns"


def test_slow_connect_is_blamed_on_tcp(monkeypatch):
    real = tcp._connect_one

    def slow_connect(info, timeout):
        time.sleep(DELAY)
        return real(info, timeout)

    monkeypatch.setattr(tcp, "_connect_one", slow_connect)
    with SlowServer(Delays()) as server:
        summary = probe(server)
    assert summary.bottleneck.phase == "tcp"


def test_refused_connection_is_reported_as_tcp_failure():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    results, failures = measure(parse_target(f"http://127.0.0.1:{port}/"), 2, timeout=2)
    assert results == []
    assert [f.phase for f in failures] == ["tcp", "tcp"]


def test_dns_failure_is_reported():
    results, failures = measure(parse_target("http://does-not-exist.invalid/"), 1, timeout=2)
    assert results == [] and failures[0].phase == "dns"
