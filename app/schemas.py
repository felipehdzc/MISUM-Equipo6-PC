from pydantic import BaseModel, Field


class BenchmarkRequest(BaseModel):
    algorithm: str = Field(examples=["mergesort"])
    size: int = Field(ge=1, examples=[10_000])


class BenchmarkResponse(BaseModel):
    language: str = "python"
    algorithm: str
    size: int
    time_ms: float = Field(serialization_alias="timeMs")
    runs: int
