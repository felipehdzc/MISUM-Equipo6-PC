import pytest

from app import benchmark
from app.algorithms.registry import Algorithm


def test_measure_devuelve_la_mediana_de_cinco(monkeypatch: pytest.MonkeyPatch) -> None:
    # Pares inicio/fin: duraciones de 9, 1, 5, 2 y 100 ms
    ticks = iter([0, 9, 0, 1, 0, 5, 0, 2, 0, 100])
    monkeypatch.setattr(benchmark, "perf_counter_ns", lambda: next(ticks) * 1_000_000)
    sizes: list[int] = []
    algorithm = Algorithm(prepare=lambda n: n, run=sizes.append, max_size=10)

    assert benchmark.measure(algorithm, 3) == 5
    assert sizes == [3] * 5
