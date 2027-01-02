from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.algorithms.registry import ALGORITHMS
from app.benchmark import RUNS, measure
from app.schemas import (
    AlgorithmsResponse,
    BenchmarkRequest,
    BenchmarkResponse,
    ErrorResponse,
)

app = FastAPI(title="Benchmark Python - Equipo 6", version="0.1.0")


def error_response(status_code: int, message: str) -> JSONResponse:
    """Construye una respuesta de error conforme al contrato común."""
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error=message).model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_error(
    _request: Request,
    _exc: RequestValidationError,
) -> JSONResponse:
    """Convierte los errores de validación de FastAPI en respuestas HTTP 400."""
    return error_response(400, "Petición inválida. Revisa algorithm y size.")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "UP"}


@app.get("/api/v1/algorithms")
def list_algorithms() -> AlgorithmsResponse:
    """Devuelve los algoritmos disponibles en el microservicio."""
    return AlgorithmsResponse(algorithms=sorted(ALGORITHMS))


@app.post(
    "/api/v1/benchmark",
    response_model=BenchmarkResponse,
    responses={
        400: {"model": ErrorResponse},
        501: {"model": ErrorResponse},
    },
)
def benchmark(data: BenchmarkRequest) -> BenchmarkResponse | JSONResponse:
    """Ejecuta un benchmark y devuelve la mediana de los tiempos en milisegundos."""
    algorithm = ALGORITHMS.get(data.algorithm)

    if algorithm is None:
        return error_response(501, "Algoritmo pendiente de implementación.")

    if data.size > algorithm.max_size:
        return error_response(400, f"El tamaño máximo es {algorithm.max_size}.")

    return BenchmarkResponse(
        algorithm=data.algorithm,
        size=data.size,
        time_ms=measure(algorithm, data.size),
        runs=RUNS,
    )
