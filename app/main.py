from fastapi import FastAPI, HTTPException

from app.algorithms.registry import ALGORITHMS
from app.benchmark import RUNS, measure
from app.schemas import BenchmarkRequest, BenchmarkResponse

app = FastAPI(title="Benchmark Python - Equipo 6", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/algorithms")
def list_algorithms() -> dict[str, list[str]]:
    return {"algorithms": sorted(ALGORITHMS)}


@app.post("/api/v1/benchmark")
def benchmark(request: BenchmarkRequest) -> BenchmarkResponse:
    algorithm = ALGORITHMS.get(request.algorithm)
    if algorithm is None:
        raise HTTPException(404, f"Algoritmo no soportado: {request.algorithm}")
    if request.size > algorithm.max_size:
        raise HTTPException(422, f"El tamaño máximo es {algorithm.max_size}")

    return BenchmarkResponse(
        algorithm=request.algorithm,
        size=request.size,
        time_ms=measure(algorithm, request.size),
        runs=RUNS,
    )
