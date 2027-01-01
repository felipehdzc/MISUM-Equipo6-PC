from typing import Literal

from pydantic import BaseModel, Field


class BenchmarkRequest(BaseModel):
    """Petición de ejecución de un benchmark."""

    algorithm: Literal[
        "mergesort",
        "quicksort",
        "insertionsort",
        "selectionsort",
        "fibonacci",
        "matmul",
    ]
    size: int = Field(strict=True, ge=1, examples=[1000])


class BenchmarkResponse(BaseModel):
    """Resultado de la ejecución de un benchmark."""

    language: Literal["python"] = "python"
    algorithm: str
    size: int
    time_ms: float = Field(
        serialization_alias="timeMs",
        gt=0,
        allow_inf_nan=False,
    )
    runs: int


class AlgorithmsResponse(BaseModel):
    """Algoritmos disponibles en el microservicio."""

    algorithms: list[str]


class ErrorResponse(BaseModel):
    """Respuesta de error del contrato común."""

    error: str
