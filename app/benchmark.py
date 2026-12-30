from statistics import median
from threading import Lock
from time import perf_counter_ns

from app.algorithms.registry import Algorithm

RUNS = 5
_lock = Lock()  # evita que dos benchmarks simultáneos alteren sus tiempos


def measure(algorithm: Algorithm, size: int) -> float:
    """Devuelve la mediana, en milisegundos, de RUNS mediciones."""
    times: list[int] = []
    with _lock:
        for _ in range(RUNS):
            data = algorithm.prepare(size)
            start = perf_counter_ns()
            algorithm.run(data)
            times.append(perf_counter_ns() - start)
    return median(times) / 1_000_000
