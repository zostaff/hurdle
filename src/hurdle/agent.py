"""Maintain one marked instructions block without changing surrounding text."""

import re
from pathlib import Path

BLOCK = """<!-- hurdle:begin -->
## Backtest honesty (hurdle)
After EVERY backtest you run, before you report any Sharpe:
1. Save the daily return series as a CSV column and run: `hurdle log returns.csv --tag <idea-name>`
2. Run: `hurdle gate returns.csv --ledger --min-dsr 0.95`
3. If it prints COOKED (exit 1): do not call the strategy good, do not tune it further on the same data. Report the DSR, PBO and N from the output and say what out-of-sample data would be needed (`hurdle need --ideas N --bars T --target-t 3`).
4. Never delete or edit .hurdle/ledger.jsonl. Counting failed ideas is the point.
<!-- hurdle:end -->"""


def install(path: Path) -> None:
    old = path.read_bytes().decode("utf-8") if path.exists() else ""
    begin, end = BLOCK.splitlines()[0], BLOCK.splitlines()[-1]
    if begin in old or end in old:
        if (
            old.count(begin) != 1
            or old.count(end) != 1
            or old.index(begin) > old.index(end)
        ):
            raise ValueError("ambiguous hurdle markers")
        new = re.sub(
            re.escape(begin) + ".*?" + re.escape(end),
            lambda _: BLOCK,
            old,
            flags=re.DOTALL,
        )
    else:
        new = old + ("\n\n" if old else "") + BLOCK + "\n"
    if new != old:
        path.write_bytes(new.encode())
