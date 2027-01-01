from fastapi import FastAPI

from app.algorithms.registry import ALGORITHMS
from app.schemas import AlgorithmsResponse

app = FastAPI(title="Benchmark Python - Equipo 6", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "UP"}


@app.get("/api/v1/algorithms")
def list_algorithms() -> AlgorithmsResponse:
    """Devuelve los algoritmos disponibles en el microservicio."""
    return AlgorithmsResponse(algorithms=sorted(ALGORITHMS))
