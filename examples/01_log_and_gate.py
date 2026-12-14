"""Log synthetic ideas and evaluate one series against the complete ledger."""

from pathlib import Path
from tempfile import TemporaryDirectory

from hurdle import Ledger, audit
from hurdle.demo import make_tape


def main() -> int:
    returns = make_tape("noise", 6)
    with TemporaryDirectory() as directory:
        ledger = Ledger(Path(directory))
        for i, series in enumerate(returns.T, 1):
            ledger.log(series, name=f"trial_{i:03}", tag="synthetic-example")
        result = audit(returns[:, 20], names=["trial_021"], ledger=ledger)
        print(
            f"{result.verdict}  DSR {result.dsr:.2f}  PBO {result.pbo:.2f}  N={result.n_trials}"
        )
        return int(result.verdict == "COOKED")


if __name__ == "__main__":
    raise SystemExit(main())
