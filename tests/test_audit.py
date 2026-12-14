import numpy as np
import pytest

from hurdle import audit


def test_select() -> None:
    x = np.random.default_rng(1).normal(size=(64, 2))
    assert audit(x, names=["a", "b"], select="b").col == 1
    a = audit(x[:, :1])
    assert a.sr0 == 0 and a.pbo is None and a.warnings


@pytest.mark.parametrize(
    "x", [np.ones((60, 1)), np.arange(59)[:, None], np.full((64, 2), np.nan)]
)
def test_invalid(x: np.ndarray) -> None:
    with pytest.raises(ValueError):
        audit(x)
