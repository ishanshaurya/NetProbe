import json

import pytest

from netprobe.cli import main
from netprobe.demo import Delays, SlowServer
from netprobe.report.compare import compare, load_report


def report(target="http://x/", ttfb=300.0, tls=None, bottleneck="ttfb"):
    phases = [("dns", 5.0), ("tcp", 10.0), ("ttfb", ttfb), ("download", 20.0)]
    if tls is not None:
        phases.insert(2, ("tls", tls))
    return {
        "target": target,
        "summary": {
            "bottleneck": bottleneck,
            "total_median_ms": sum(v for _, v in phases),
            "phases": [{"phase": p, "median": v} for p, v in phases],
        },
    }


def test_big_drop_is_faster_and_small_wobble_is_same():
    out = compare(report(ttfb=300), report(ttfb=150))
    assert "ttfb" in out and "-150.0  faster" in out
    assert next(l for l in out.splitlines() if l.startswith("dns")).endswith("same")
    assert "total (median of runs): 335.0 -> 185.0 ms, faster" in out


def test_regression_is_slower():
    assert "slower" in next(l for l in compare(report(ttfb=100), report(ttfb=400)).splitlines() if l.startswith("ttfb"))


def test_bottleneck_move_is_reported():
    out = compare(report(ttfb=300), report(ttfb=10, tls=200, bottleneck="tls"))
    assert "bottleneck moved: ttfb -> tls" in out
    assert "only in one report" in out


def test_different_targets_warn():
    assert "warning: targets differ" in compare(report(target="http://a/"), report(target="http://b/"))


def test_load_report_rejects_other_json(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{}")
    with pytest.raises(ValueError):
        load_report(bad)


def test_cli_round_trip_compares_a_real_report_with_itself(tmp_path, capsys):
    path = tmp_path / "r.json"
    with SlowServer(Delays(server=0.1)) as server:
        assert main([f"http://127.0.0.1:{server.port}/", "-n", "2", "--json", str(path)]) == 0
    capsys.readouterr()
    assert json.loads(path.read_text())["summary"]["bottleneck"] == "ttfb"
    assert main(["--compare", str(path), str(path)]) == 0
    out = capsys.readouterr().out
    assert "slower" not in out and "faster" not in out and "bottleneck: ttfb" in out


def test_cli_compare_missing_file_is_a_usage_error(tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        main(["--compare", str(tmp_path / "nope.json"), str(tmp_path / "nope2.json")])
    assert e.value.code == 2
