import pytest
from fastapi.testclient import TestClient

from app.algorithms.registry import ALGORITHMS, Algorithm
from app.main import app

client = TestClient(app)
URL = "/api/v1/benchmark"


@pytest.fixture(autouse=True)
def algoritmo_de_prueba(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = Algorithm(prepare=range, run=sum, max_size=1000)
    monkeypatch.setitem(ALGORITHMS, "prueba", fake)


def test_lista_de_algoritmos() -> None:
    response = client.get("/api/v1/algorithms")

    assert response.status_code == 200
    assert "prueba" in response.json()["algorithms"]


def test_benchmark_cumple_el_contrato() -> None:
    response = client.post(URL, json={"algorithm": "prueba", "size": 100})

    assert response.status_code == 200
    body = response.json()
    assert body.pop("timeMs") > 0
    assert body == {"language": "python", "algorithm": "prueba", "size": 100, "runs": 5}


def test_algoritmo_desconocido() -> None:
    response = client.post(URL, json={"algorithm": "noexiste", "size": 100})

    assert response.status_code == 404


@pytest.mark.parametrize("size", [0, -1, "abc", 1001])
def test_size_no_valido(size: object) -> None:
    response = client.post(URL, json={"algorithm": "prueba", "size": size})

    assert response.status_code == 422
