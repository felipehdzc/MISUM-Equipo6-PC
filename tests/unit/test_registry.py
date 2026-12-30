from app.algorithms.registry import ALGORITHMS
from app.benchmark import measure


def test_mergesort_registrado_y_medible() -> None:
    assert measure(ALGORITHMS["mergesort"], 100) > 0
