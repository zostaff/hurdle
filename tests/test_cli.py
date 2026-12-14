import json
import subprocess
from pathlib import Path

import pytest


def cli(*args: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["hurdle", *map(str, args), "--plain"],
        text=True,
        capture_output=True,
        check=False,
    )


@pytest.fixture(scope="module")
def demo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("demo")
    run = cli("demo", "--out", path)
    assert run.returncode == 0
    table = run.stdout.split("\n\n")[1].splitlines()
    assert [row.split() for row in table[2:]] == [
        ["best_of_144_noise", "1.98", "1.89", "0.55", "0.57", "COOKED"],
        ["pairs_real_edge", "3.41", "2.03", "0.97", "0.09", "SURVIVED"],
        ["trend_mild_edge", "2.96", "1.98", "0.91", "0.23", "COOKED"],
    ]
    return path


def test_commands(demo: Path, tmp_path: Path) -> None:
    noise = demo / "best_of_144_noise.csv"
    assert cli("gate", noise).returncode == 1
    assert cli("gate", demo / "pairs_real_edge.csv").returncode == 0
    assert cli("audit", noise, "--strict").returncode == 1
    assert json.loads(cli("audit", noise, "--json").stdout)["selected"] == "trial_021"
    assert cli("log", noise, "--ledger-dir", tmp_path).returncode == 0
    assert (
        json.loads(
            cli("audit", noise, "--ledger", "--ledger-dir", tmp_path, "--json").stdout
        )["n_trials"]
        == 144
    )
    lines = cli("telemetry", noise, "--gfx", "none").stdout.splitlines()
    assert lines[0].endswith("tape dc36dae2") and "pure luck" in lines[1]
    assert "DSR =" in lines[27] and "COOKED" in lines[41] and "dc36dae2" in lines[42]
    assert (
        lines
        == (Path(__file__).parent / "snapshots/telemetry.txt").read_text().splitlines()
    )


@pytest.mark.parametrize("contents", ["a\nNaN\n", "a,b\n1\n", "a\n0.1\n"])
def test_bad_csv(tmp_path: Path, contents: str) -> None:
    path = tmp_path / "x.csv"
    path.write_text(contents)
    run = cli("audit", path)
    assert run.returncode == 2 and len(run.stderr.splitlines()) == 1


def test_agent(tmp_path: Path) -> None:
    path = tmp_path / "AGENTS.md"
    for _ in range(2):
        assert cli("agent-install", "--path", path).returncode == 0
    assert path.read_text().count("<!-- hurdle:begin -->") == 1


def test_color_and_masking(demo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cmd = [
        "hurdle",
        "telemetry",
        str(demo / "best_of_144_noise.csv"),
        "--gfx",
        "ansi",
        "--color",
        "always",
        "--no-clear",
    ]
    monkeypatch.delenv("NO_COLOR", raising=False)
    assert "\033[" in subprocess.check_output(cmd, text=True)
    monkeypatch.setenv("NO_COLOR", "")
    masked = subprocess.check_output(cmd, text=True)
    assert masked.isascii() and "\033[" not in masked and "Sharpe needed" in masked


def test_png(demo: Path, tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    png = tmp_path / "figure.png"
    run = cli("telemetry", demo / "best_of_144_noise.csv", "--json", "--png", png)
    assert json.loads(run.stdout)["verdict"] == "COOKED"
    assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_ledger_gate_one_selected(demo: Path, tmp_path: Path) -> None:
    import csv

    path = demo / "best_of_144_noise.csv"
    with path.open() as f:
        rows = list(csv.reader(f))
    winner = tmp_path / "one.csv"
    winner.write_text("\n".join(row[20] for row in rows) + "\n")
    assert cli("log", path, "--ledger-dir", tmp_path).returncode == 0
    run = cli("gate", winner, "--ledger-dir", tmp_path, "--ledger", "--json")
    result = json.loads(run.stdout)
    assert run.returncode == 1 and result["n_trials"] == result["pbo_trials"] == 144
    assert result["pbo"] == pytest.approx(0.5682206682206682)
