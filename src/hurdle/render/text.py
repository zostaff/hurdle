"""Human-readable output shared by audit, gate and telemetry."""

from rich.text import Text

from hurdle.audit import AuditResult

from .palette import DIM, GREEN, RED

ASCII = str.maketrans(
    {
        "·": "|",
        "×": "x",
        "−": "-",
        "≥": ">=",
        "≤": "<=",
        "─": "-",
        "→": "->",
        "ó": "o",
        "–": "-",
    }
)


def display(s: str, plain: bool) -> str:
    return s.translate(ASCII) if plain else s


def verdict_color(a: AuditResult) -> str:
    return GREEN if a.verdict == "SURVIVED" else RED


def comparisons(a: AuditResult) -> str:
    d = "≥" if a.dsr >= a.min_dsr else "<"
    p = (
        "PBO n/a"
        if a.pbo is None
        else f"PBO {a.pbo:.2f} {'≤' if a.pbo <= a.max_pbo else '>'} {a.max_pbo:.2f}"
    )
    return f"DSR {a.dsr:.2f} {d} {a.min_dsr:.2f} · {p}"


def verdict_line(a: AuditResult, plain: bool, full: bool = True) -> Text:
    out = Text()
    if full:
        out.append("VERDICT", "bold white on #35363c")
        out.append("  ")
    out.append(
        a.verdict,
        f"bold white on {verdict_color(a)}" if full else f"bold {verdict_color(a)}",
    )
    out.append("  " + display(comparisons(a) + (f" · {a.note}" if full else ""), plain))
    return out


def metrics(a: AuditResult) -> list[tuple[str, str, float, str]]:
    return [
        ("observed Sharpe (ann)", f"{a.sr:.2f}", a.sr / 4, a.selection_note),
        (
            "SR0 luck hurdle (ann)",
            f"{a.sr0:.2f}",
            a.sr0 / 4,
            f"E[max SR | N={a.n_trials}]",
        ),
        ("Deflated Sharpe Ratio", f"{a.dsr:.2f}", a.dsr, f"pass line {a.min_dsr:.2f}"),
        (
            "PBO (CSCV, S=16)",
            "n/a" if a.pbo is None else f"{a.pbo:.2f}",
            a.pbo or 0.0,
            f"CSCV · COOKED > {a.max_pbo:.2f}",
        ),
        ("haircut Sharpe", f"{a.hc:.2f}", a.hc / 4, "SR − SR0, floor 0"),
        ("t-stat", f"{a.t:.2f}", a.t / 6, f"{a.T} bars"),
        (
            "spread cost drag",
            f"{a.cost:.2f}%",
            a.cost / 50,
            f"turnover {a.turnover:g} · {a.hs} bps",
        ),
    ]


def audit_lines(a: AuditResult, filename: str, plain: bool) -> list[Text]:
    title = f"hurdle 0.1.0 · audit · {filename} · selected {a.selected} · T={a.T} bars · N={a.n_trials} trials"
    rows = [Text(display(title, plain), "bold")]
    for label, value, _, note in metrics(a):
        row = Text(f"  {label:<25}{value:>6}  ")
        row.append(display(note, plain), DIM)
        rows.append(row)
    rows.append(verdict_line(a, plain))
    return rows
