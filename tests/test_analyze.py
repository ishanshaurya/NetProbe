import pytest

from netprobe.models import PhaseTimings, RunResult, parse_target
from netprobe.services.analyze import summarize

TARGET = parse_target("https://example.com")


def run(dns, tcp, tls, ttfb, download):
    return RunResult(PhaseTimings(dns, tcp, tls, ttfb, download), 200, 100, "1.2.3.4", "TLSv1.3")


def test_bottleneck_is_largest_median_not_largest_outlier():
    # ttfb has one huge outlier but tls has the biggest median.
    results = [run(5, 10, 80, 20, 5), run(5, 10, 90, 20, 5), run(5, 10, 85, 900, 5)]
    summary = summarize(TARGET, results)
    assert summary.bottleneck.phase == "tls"
    ttfb = next(p for p in summary.phases if p.phase == "ttfb")
    assert (ttfb.median, ttfb.p95, ttfb.min) == (20, 900, 20)


def test_shares_sum_to_100():
    summary = summarize(TARGET, [run(10, 20, 30, 40, 50)])
    assert sum(p.share for p in summary.phases) == pytest.approx(100)
    assert summary.total_median == 150


def test_plain_http_has_no_tls_phase():
    summary = summarize(TARGET, [run(1, 2, None, 30, 4)])
    assert [p.phase for p in summary.phases] == ["dns", "tcp", "ttfb", "download"]
    assert summary.bottleneck.phase == "ttfb"


def test_no_results_raises():
    with pytest.raises(ValueError):
        summarize(TARGET, [])
