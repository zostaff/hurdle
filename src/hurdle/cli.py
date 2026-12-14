"""Offline command-line interface for hurdle."""

import argparse
import csv
import json
import math
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

import numpy as np
from rich.console import Console
from rich.text import Text

from . import __version__, stats
from .agent import install
from .audit import audit
from .demo import TAPES, make_tape, write_tape
from .io import read_csv
from .ledger import Ledger
from .render.telemetry import dashboard
from .render.text import audit_lines, display, verdict_color, verdict_line


def options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--plain", action="store_true", default=argparse.SUPPRESS)
    p.add_argument(
        "--color", choices=["auto", "always", "never"], default=argparse.SUPPRESS
    )
    p.add_argument("--ledger-dir", type=Path, default=argparse.SUPPRESS)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="hurdle", description="Local trial ledger and Deflated Sharpe gate."
    )
    p.add_argument("--version", action="version", version=f"hurdle {__version__}")
    options(p)
    cmds = p.add_subparsers(dest="cmd", required=True)
    for name, desc in [
        ("audit", "Audit one trial against all ideas tried."),
        ("gate", "Apply the audit thresholds for CI."),
        ("telemetry", "Draw the local terminal dashboard."),
        ("demo", "Write and audit three seeded synthetic tapes."),
        ("cost", "Estimate annual spread cost drag."),
        ("need", "Compute analytic Sharpe requirements."),
        ("log", "Append trial columns to the ledger."),
        ("ledger", "Summarize logged trials."),
        ("agent-install", "Install the agent workflow in AGENTS.md."),
    ]:
        sub = cmds.add_parser(name, help=desc, description=desc)
        options(sub)
        if name in ("audit", "gate", "telemetry", "log"):
            sub.add_argument("file", type=Path)
        if name in ("audit", "gate", "telemetry"):
            sub.add_argument("--select", default="best", metavar="best|NAME")
            sub.add_argument("--ledger", action="store_true")
            sub.add_argument("--min-dsr", type=float, default=0.95)
            sub.add_argument("--max-pbo", type=float, default=0.50)
        if name in ("audit", "gate", "telemetry", "cost"):
            sub.add_argument("--turnover", type=float, default=0.35)
            sub.add_argument("--half-spread-bps", type=float, default=2.0)
        if name in ("audit", "gate", "telemetry", "ledger"):
            sub.add_argument("--json", action="store_true")
        if name == "audit":
            sub.add_argument("--strict", action="store_true")
        elif name == "telemetry":
            sub.add_argument(
                "--gfx",
                choices=["auto", "kitty", "iterm", "ansi", "none"],
                default="auto",
            )
            sub.add_argument("--png", type=Path)
            sub.add_argument("--no-clear", action="store_true")
            sub.add_argument("--animate", action="store_true")
        elif name == "log":
            sub.add_argument(
                "--name", default="trial", help="Prefix for unnamed columns."
            )
            sub.add_argument("--tag")
        elif name == "demo":
            sub.add_argument("--out", type=Path, default=Path("hurdle-demo"))
        elif name == "need":
            sub.add_argument("--ideas", type=int, required=True)
            sub.add_argument("--bars", type=int, required=True)
            sub.add_argument("--target-t", type=float, default=3.0)
        elif name == "agent-install":
            sub.add_argument("--path", type=Path, default=Path("AGENTS.md"))
    return p


def run(args: argparse.Namespace) -> int:
    color = getattr(args, "color", "auto")
    plain = (
        getattr(args, "plain", False)
        or "NO_COLOR" in os.environ
        or color == "never"
        or (color != "always" and not sys.stdout.isatty())
    )
    c = Console(
        force_terminal=not plain,
        color_system=None if plain else "truecolor",
        highlight=False,
        markup=False,
        soft_wrap=True,
        width=102,
    )

    def line(s: str) -> None:
        c.print(display(s, plain))

    book = Ledger(getattr(args, "ledger_dir", os.getenv("HURDLE_DIR", ".hurdle")))
    if args.cmd == "demo":
        args.out.mkdir(parents=True, exist_ok=True)
        line(
            "hurdle 0.1.0 · demo · 3 bundled tapes · 504 bars × 144 trials each · seeded"
        )
        results = []
        for name, params in TAPES.items():
            path = args.out / (name + ".csv")
            x = make_tape(*params)
            write_tape(path, x)
            line(f"wrote {path}")
            results.append((name, audit(x)))
        line("")
        line(f"{'tape':20}{'SR':>6}{'SR0':>7}{'DSR':>7}{'PBO':>7}   verdict")
        line("─" * 66)
        for name, a in results:
            row = Text(f"{name:20}{a.sr:6.2f}{a.sr0:7.2f}")
            row.append(f"{a.dsr:7.2f}", verdict_color(a))
            row.append(f"{a.pbo:7.2f}   ")
            row.append(a.verdict, "bold " + verdict_color(a))
            c.print(row)
    elif args.cmd == "cost":
        drag = stats.cost_drag(args.turnover, args.half_spread_bps)
        line(
            f"spread cost drag {drag:.2f}% of book per year   (2 × {args.turnover:g} × {args.half_spread_bps} bps × 252)"
        )
    elif args.cmd == "need":
        N, T, t = args.ideas, args.bars, args.target_t
        if N < 1 or T < 60 or not math.isfinite(t) or t <= 0:
            raise ValueError(
                "need requires positive ideas and target t, and at least 60 bars"
            )
        line(f"hurdle need · N={N} ideas · T={T} bars ({T / 252:.2f}y) · target t={t}")
        line(
            f"  luck hurdle SR0 (ann)            {stats.sr0_ann_theory(N, T):.2f}   best Sharpe from zero-edge ideas"
        )
        line(
            f"  Sharpe to pass DSR 0.95 (ann)    {stats.sharpe_to_pass(N, T):.2f}   solves DSR(SR) = 0.95"
        )
        line(
            f"  Sharpe needed for t={t} (ann)    {stats.required_sharpe(t, T):.2f}   clean forward data, {T} bars"
        )
    elif args.cmd == "agent-install":
        install(args.path)
        line(f"installed hurdle instructions in {args.path}")
    elif args.cmd == "ledger":
        entries = book.entries()
        N = len(entries)
        sharpes = np.array([e.sr_pp for e in entries])
        V = float(sharpes.var(ddof=1)) if N > 1 else 0.0
        lengths = [e.T for e in entries]
        summary = {
            "n_trials": N,
            "T_min": min(lengths, default=None),
            "T_max": max(lengths, default=None),
            "best": float(sharpes.max() * math.sqrt(252)) if N else None,
            "median": float(np.median(sharpes) * math.sqrt(252)) if N else None,
            "V": V,
            "sr0": stats.sr0(N, V) * math.sqrt(252) if N else None,
            "last": [asdict(e) for e in entries[-5:]],
        }
        if args.json:
            print(json.dumps(summary, allow_nan=False))
        elif N:
            line(f"ledger · N={N} · T={min(lengths)}..{max(lengths)} bars")
            line(
                f"Sharpe (ann) · best {summary['best']:.2f} · median {summary['median']:.2f}"
            )
            line(f"empirical V {V:.8g} · SR0 (ann) {summary['sr0']:.2f}")
            for e in entries[-5:]:
                line(
                    f"{e.ts}  {e.name}  T={e.T}  SR {e.sr_pp * math.sqrt(252):.2f}  {e.tag or ''}"
                )
        else:
            line("ledger · N=0")
    elif args.cmd == "log":
        tape = read_csv(args.file, args.name)
        entries, added = book.log_matrix(tape.x, tape.names, args.tag, str(args.file))
        line(
            f"logged {added} trials (+{len(entries) - added} duplicates) · N={book.n_trials()} · {book.file}"
        )
    else:
        tape = read_csv(args.file)
        a = audit(
            tape.x,
            args.select,
            args.turnover,
            args.half_spread_bps,
            names=tape.names,
            ledger=book if args.ledger else None,
            min_dsr=args.min_dsr,
            max_pbo=args.max_pbo,
        )
        if args.json:
            if args.cmd == "telemetry" and args.png:
                from .render.gfx import figure

                args.png.write_bytes(figure(a))
            report = a.to_dict()
            if tape.dates:
                report.update(first_date=tape.dates[0], last_date=tape.dates[-1])
            print(json.dumps(report, allow_nan=False))
        elif args.cmd == "telemetry":
            dashboard(
                c,
                a,
                tape.x,
                args.file.name,
                book.path if args.ledger else None,
                plain,
                args.gfx,
                args.png,
                not args.no_clear,
                args.animate,
            )
        else:
            for row in (
                audit_lines(a, args.file.name, plain)
                if args.cmd == "audit"
                else [verdict_line(a, plain, False)]
            ):
                c.print(row)
            if args.ledger:
                print(
                    f"ledger N={a.n_trials}, PBO used {a.pbo_trials} trials with T={a.T}",
                    file=sys.stderr if args.cmd == "gate" else sys.stdout,
                )
            for warning in a.warnings:
                Console(
                    stderr=True,
                    force_terminal=not plain,
                    color_system=None if plain else "truecolor",
                ).print(Text(warning, "yellow"))
        return int(
            a.verdict == "COOKED"
            and (args.cmd == "gate" or getattr(args, "strict", False))
        )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    try:
        return run(parser().parse_args(argv))
    except (ValueError, OSError, csv.Error, EOFError) as exc:
        print("hurdle: " + " ".join(str(exc).splitlines()), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
