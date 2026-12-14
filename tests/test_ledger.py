from pathlib import Path

import numpy as np

from hurdle import Ledger, audit


def test_history(tmp_path: Path) -> None:
    book = Ledger(tmp_path)
    x = np.random.default_rng(42).normal(size=(128, 3))
    first = book.log(x[:, 0], name="first")
    path = tmp_path / "ledger.jsonl"
    before = path.read_bytes()
    assert book.log(x[:, 0]) == first and path.read_bytes() == before
    book.log(x[:, 1])
    book.log(x[:80, 2])
    assert path.read_bytes().startswith(before)
    assert book.n_trials() == 3
    np.testing.assert_array_equal(book.matrix(128), x[:, :2])
    a = audit(x[:, :1], ledger=book)
    assert a.n_trials == 3 and a.pbo_trials == 2 and a.V == book.variance()


def test_concurrent_log(tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor

    book = Ledger(tmp_path)
    r = np.random.default_rng(42).standard_normal(64)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(book.log, [r] * 8))
    assert len(set(results)) == book.n_trials() == 1
