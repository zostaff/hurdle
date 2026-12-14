"""Fixed-cell dashboard for a 102-column terminal."""

import hashlib
import time
from pathlib import Path

import numpy as np
from rich.console import Console
from rich.text import Text

from hurdle.audit import AuditResult
from hurdle.stats import Array

from . import gfx
from .palette import BODY, CYAN, DIM, GREEN, RED, bar, color, sparkline
from .panels import heatmaps, surface
from .text import display, metrics, verdict_line


def fit(row: Text, width: int) -> Text:
    row.truncate(width, pad=True)
    return row


def ansi_panels(a: AuditResult, plain: bool) -> list[Text]:
    _, srs, grid = surface(a.T, 26, 7, 1.2, 3.6)
    left = [
        Text("DSR surface", "bold white"),
        Text("backtest Sharpe x ideas tried", DIM),
    ]
    for sr, values in zip(srs[::-1], grid[::-1]):
        left.append(Text(f"SR {sr:.1f}", DIM))
        line = Text()
        frontier = next((i for i, v in enumerate(values) if v < 0.95), -1)
        for i, v in enumerate(values):
            glyph = "▌ " if i == frontier else "  "
            if plain:
                glyph = "| " if i == frontier else " .:-=+*#@"[round(v * 8)] * 2
            line.append(glyph, f"white on {color(v)}")
        left.append(line)
    left.append(Text("10          100         1K          10K        100K", DIM))
    left.append(
        Text(
            " " * min(48, max(0, round((np.log10(a.n_trials) - 1) * 12)))
            + ("^" if plain else "▲")
            + f" today N={a.n_trials}",
            CYAN,
        )
    )
    left.append(Text("white frontier = DSR 0.95 (pass line)", GREEN))
    right = []
    for p in heatmaps(a, 43, 10):
        right.append(Text(p.title, "bold white"))
        flip = p.values[::-1]
        levels = np.digitize(flip, p.contours)
        mx = int(np.argmin(abs(p.x - p.marker[0])))
        my = int(np.argmin(abs(p.y[::-1] - p.marker[1])))
        for i in range(0, 10, 2):
            line = Text()
            for j in range(43):
                top, bottom = flip[i : i + 2, j] / p.vmax
                glyph = (
                    " .:-=+*#@"[round(min(1, (top + bottom) / 2) * 8)] if plain else "▀"
                )
                fg = color(top)
                if i <= my < i + 2 and j == mx:
                    glyph, fg = ("*" if plain else "▌"), CYAN
                elif levels[i, j] != levels[i + 1, j] or (
                    j and levels[i, j] != levels[i, j - 1]
                ):
                    glyph, fg = ("|" if plain else "│"), "white"
                line.append(glyph, fg + " on " + color(bottom))
            line.append("  ")
            line.append(
                " .:-=+*#@"[round((1 - i / 10) * 8)] if plain else "▀",
                color(1 - i / 10) + " on " + color(0.9 - i / 10),
            )
            right.append(line)
        right.append(
            Text(f"{p.x[0]:g}   {p.xlabel}   {p.x[-1]:g}    0..{p.vmax:g}", DIM)
        )
        right.append(Text(display(p.caption, plain), CYAN))
    return [
        fit(left[i] if i < len(left) else Text(), 52) + Text("  ") + fit(right[i], 48)
        for i in range(24)
    ]


def dashboard(
    console: Console,
    a: AuditResult,
    x: Array,
    filename: str,
    ledger: Path | None,
    plain: bool,
    mode: str,
    png_path: Path | None,
    clear: bool,
    animate: bool,
) -> None:
    tape = hashlib.sha256(np.asarray(x, dtype="<f8").tobytes()).hexdigest()[:8]
    mode = gfx.backend(mode, plain)
    png = None
    if png_path or mode in ("iterm", "kitty"):
        try:
            png = gfx.figure(a)
        except ValueError:
            if png_path or mode not in ("iterm", "kitty"):
                raise
            mode = "ansi"
    if png_path and png:
        png_path.write_bytes(png)
    if clear and not plain and console.is_terminal:
        console.clear()
    rows = []
    title = Text()
    for i, c in enumerate("HURDLE"):
        title.append(c, "bold " + color(i / 5))
    title.append(" telemetry  ", "bold white")
    title.append(
        display(
            f"{filename} · T={a.T} bars · N={a.n_trials} trials · tape {tape}", plain
        ),
        DIM,
    )
    rows.extend(
        [
            title,
            Text(
                "Probability your backtest Sharpe beats pure luck, given how many ideas you tried.",
                DIM,
            ),
            Text(),
        ]
    )
    rows.extend(
        ansi_panels(a, plain) if mode == "ansi" else [Text() for _ in range(24)]
    )
    formulas = (
        (
            "DSR = Phi((SR - SR0)*sqrt(T-1) / sqrt(1 - g3*SR + (g4-1)/4*SR^2))",
            "SR0 = sqrt(V)*[(1-g)*Phi^-1(1-1/N) + g*Phi^-1(1-1/(N*e))]  g = 0.5772 (Euler-Mascheroni)",
        )
        if plain
        else (
            "DSR = Φ((SR − SR0)·√(T−1) / √(1 − γ3·SR + (γ4−1)/4·SR²))",
            "SR0 = √V·[(1−γ)Φ⁻¹(1−1/N) + γΦ⁻¹(1−1/(N·e))]  γ = 0.5772 (Euler–Mascheroni)",
        )
    )
    rows.extend(
        [
            Text(formulas[0], "#fdc328"),
            Text(formulas[1], "#ff9086"),
            Text(
                display(
                    "Bailey & López de Prado (2014) · PBO via CSCV (2015) · cost = 2 × turnover × half-spread × 252",
                    plain,
                ),
                DIM,
            ),
            Text(),
        ]
    )
    for i, (label, value, frac, note) in enumerate(metrics(a)):
        row = Text(f"{label:<24}")
        row.append(f"{value:>8}", "bold white")
        row.append(" ")
        row += bar(
            frac,
            plain,
            a.min_dsr if i == 2 else a.max_pbo if i == 3 else None,
            GREEN if i == 2 else "white",
        )
        row.append("  " + display(note, plain), DIM)
        rows.append(row)
    r = x[:, a.col]
    equity = Text("equity (in-sample)   ")
    if np.all(r > -1):
        returns = np.log1p(r).cumsum()
        equity += sparkline(returns, 64, plain)
        equity.append(
            f"  {np.expm1(returns[-1]):+.0%} backtest",
            "bold " + (GREEN if returns[-1] >= 0 else RED),
        )
    else:
        equity.append("n/a (log return undefined)", DIM)
    hist = Text("trial Sharpe dist    ")
    hist += sparkline(np.histogram(a.srs, bins=32)[0], 32, plain, True)
    hist.append(
        f"  best {max(a.srs):.2f} vs SR0 {a.sr0:.2f}"
        + (f": {a.n_trials} coin flips" if a.verdict == "COOKED" else ""),
        DIM,
    )
    rows.extend([equity, hist, Text(), verdict_line(a, plain)])
    foot = Text("ledger ", DIM)
    if ledger:
        foot.append(str(ledger / "ledger.jsonl"), CYAN)
        foot.append(
            display(
                f" · {a.n_trials} trials logged · PBO used {a.pbo_trials} · tape {tape}",
                plain,
            ),
            DIM,
        )
    else:
        foot.append(
            display(f"(not used) · N from file columns · tape {tape}", plain), DIM
        )
    rows.extend([foot, Text("Cost model excludes impact.", DIM)])
    rows.extend(Text(w, "yellow") for w in a.warnings)
    for i, line in enumerate(rows):
        if i == 3 and mode in ("kitty", "iterm") and png:
            console.file.write(gfx.inline(png, mode))
            if mode == "iterm":
                console.file.write("\033[23A\r")
        console.print(line, soft_wrap=True, style=BODY)
        if animate and not plain:
            time.sleep(0.025)
