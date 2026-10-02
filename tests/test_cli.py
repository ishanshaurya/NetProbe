import json

from netprobe.cli import main
from netprobe.demo import Delays, SlowServer


def test_demo_detects_injected_bottleneck(capsys):
    assert main(["--demo", "-n", "2"]) == 0
    out = capsys.readouterr().out
    assert "<-- bottleneck" in out and "MATCH" in out and "MISMATCH" not in out


def test_json_and_csv_reports(tmp_path, capsys):
    json_path, csv_path = tmp_path / "r.json", tmp_path / "r.csv"
    with SlowServer(Delays(server=0.1)) as server:
        code = main([f"http://127.0.0.1:{server.port}/", "-n", "2", "--json", str(json_path), "--csv", str(csv_path)])
    assert code == 0
    report = json.loads(json_path.read_text())
    assert report["summary"]["bottleneck"] == "ttfb"
    assert len(report["runs"]) == 2 and report["meta"]["runs_requested"] == 2
    assert len(csv_path.read_text().splitlines()) == 3  # header + 2 runs


def test_all_runs_failing_exits_nonzero(capsys):
    assert main(["http://does-not-exist.invalid/", "-n", "1", "--timeout", "2"]) == 1
    assert "run failed: dns" in capsys.readouterr().err
