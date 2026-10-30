from netprobe.models import PhaseTimings, RunResult, parse_target
from netprobe.services.analyze import summarize
from netprobe.services.diagnose import diagnose

TARGET = parse_target("https://example.com")


def run(dns, tcp, tls, ttfb, download):
    return RunResult(PhaseTimings(dns, tcp, tls, ttfb, download), 200, 100, "1.2.3.4", "TLSv1.3")


def test_first_finding_is_the_bottleneck_hint():
    findings = diagnose(summarize(TARGET, [run(10, 10, 10, 100, 10)]))
    assert findings[0].startswith("ttfb: slow server-side processing")


def test_ttfb_bottleneck_reports_server_time_minus_one_round_trip():
    findings = diagnose(summarize(TARGET, [run(5, 40, 30, 300, 5)]))
    assert any("server time is about 260 ms" in f for f in findings)


def test_server_time_is_only_reported_for_a_ttfb_bottleneck():
    findings = diagnose(summarize(TARGET, [run(5, 40, 300, 30, 5)]))
    assert not any("server time" in f for f in findings)


def test_cold_first_run_is_flagged_unstable():
    results = [run(200, 10, 20, 30, 5), run(5, 10, 20, 30, 5), run(5, 10, 20, 30, 5)]
    findings = diagnose(summarize(TARGET, results))
    assert any(f.startswith("dns is unstable: p95 200 ms vs median 5 ms") for f in findings)


def test_steady_runs_raise_no_instability_finding():
    results = [run(5, 10, 20, 30, 5)] * 4
    assert not any("unstable" in f for f in diagnose(summarize(TARGET, results)))


def test_two_runs_are_too_few_to_call_anything_unstable():
    results = [run(200, 10, 20, 30, 5), run(5, 10, 20, 30, 5)]
    assert not any("unstable" in f for f in diagnose(summarize(TARGET, results)))
