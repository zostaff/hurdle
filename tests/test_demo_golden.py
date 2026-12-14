import hashlib

import pytest

from hurdle import audit
from hurdle.demo import TAPES, make_tape


@pytest.mark.parametrize(
    "name,col,expected,verdict",
    [
        (
            "best_of_144_noise",
            20,
            (
                1.9805466878208653,
                1.887369666107807,
                0.5519901849910969,
                0.5682206682206682,
                0.09317702171305811,
                2.80091598682938,
            ),
            "COOKED",
        ),
        (
            "pairs_real_edge",
            66,
            (
                3.411306932370746,
                2.032484451570121,
                0.9740833058102664,
                0.08997668997668998,
                1.3788224808006249,
                4.824316529176067,
            ),
            "SURVIVED",
        ),
        (
            "trend_mild_edge",
            7,
            (
                2.961029900268376,
                1.9821426263969169,
                0.909663559039763,
                0.23333333333333334,
                0.9788872738714594,
                4.187528643551791,
            ),
            "COOKED",
        ),
    ],
)
def test_reference(
    name: str, col: int, expected: tuple[float, ...], verdict: str
) -> None:
    x = make_tape(*TAPES[name])
    a = audit(x)
    assert a.col == col and a.verdict == verdict
    assert (a.sr, a.sr0, a.dsr, a.pbo, a.hc, a.t) == pytest.approx(
        expected, abs=1e-9, rel=0
    )
    assert a.cost == pytest.approx(3.528)
    if name == "best_of_144_noise":
        assert hashlib.sha256(x.tobytes()).hexdigest()[:8] == "dc36dae2"
