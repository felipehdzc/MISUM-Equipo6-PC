from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.algorithms.inputs import random_list
from app.algorithms.mergesort import mergesort


@dataclass(frozen=True)
class Algorithm:
    prepare: Callable[[int], Any]  # genera la entrada (no se mide)
    run: Callable[[Any], Any]  # ejecuta el algoritmo (se mide)
    max_size: int


ALGORITHMS: dict[str, Algorithm] = {
    "mergesort": Algorithm(prepare=random_list, run=mergesort, max_size=100_000),
}
