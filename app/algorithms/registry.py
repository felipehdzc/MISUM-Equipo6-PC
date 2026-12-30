from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Algorithm:
    prepare: Callable[[int], Any]  # genera la entrada (no se mide)
    run: Callable[[Any], Any]  # ejecuta el algoritmo (se mide)
    max_size: int


ALGORITHMS: dict[str, Algorithm] = {}
