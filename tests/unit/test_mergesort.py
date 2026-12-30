import random

import pytest

from app.algorithms.mergesort import mergesort


@pytest.mark.parametrize(
    "values",
    [[], [1], [2, 1], [1, 2, 3], [3, 2, 1], [5, 1, 5, 1], [0, -3, 7, -1]],
)
def test_mergesort_casos_limite(values: list[int]) -> None:
    assert mergesort(values) == sorted(values)


def test_mergesort_entrada_aleatoria() -> None:
    values = [random.randint(-1000, 1000) for _ in range(1000)]
    assert mergesort(values) == sorted(values)


def test_mergesort_no_modifica_la_entrada() -> None:
    values = [3, 1, 2]
    mergesort(values)
    assert values == [3, 1, 2]
