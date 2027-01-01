from fastapi import FastAPI

app = FastAPI(title="Benchmark Python - Equipo 6", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "UP"}
