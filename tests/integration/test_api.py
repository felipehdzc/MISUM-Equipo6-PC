from math import isfinite
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.algorithms.registry import ALGORITHMS
from app.main import app

client = TestClient(app)

ALGORITHMS_URL = "/api/v1/algorithms"
BENCHMARK_URL = "/api/v1/benchmark"


def test_list_algorithms() -> None:
    response = client.get(ALGORITHMS_URL)

    assert response.status_code == 200
    assert response.json() == {"algorithms": sorted(ALGORITHMS)}
    assert "mergesort" in response.json()["algorithms"]


def test_list_algorithms_updates_dynamically(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(ALGORITHMS, "quicksort", ALGORITHMS["mergesort"])

    response = client.get(ALGORITHMS_URL)

    assert response.status_code == 200
    assert response.json() == {"algorithms": sorted(ALGORITHMS)}
    assert "quicksort" in response.json()["algorithms"]


def test_benchmark_mergesort() -> None:
    response = client.post(
        BENCHMARK_URL,
        json={"algorithm": "mergesort", "size": 1000},
    )

    assert response.status_code == 200

    body = response.json()

    assert set(body) == {"language", "algorithm", "size", "timeMs", "runs"}
    assert body["language"] == "python"
    assert body["algorithm"] == "mergesort"
    assert body["size"] == 1000
    assert type(body["runs"]) is int
    assert body["runs"] == 5
    assert type(body["timeMs"]) in (int, float)
    assert isfinite(body["timeMs"])
    assert body["timeMs"] > 0


@pytest.mark.parametrize("size", [1, 100_000])
def test_benchmark_valid_size_limits(size: int) -> None:
    with patch("app.main.measure", return_value=1.5) as mock_measure:
        response = client.post(
            BENCHMARK_URL,
            json={"algorithm": "mergesort", "size": size},
        )

    assert response.status_code == 200
    assert response.json()["size"] == size
    mock_measure.assert_called_once_with(ALGORITHMS["mergesort"], size)


@pytest.mark.parametrize(
    "size",
    [0, -1, 100_001, "1000", "abc", 1.5, True, False, None, [], {}],
)
def test_benchmark_invalid_size(size: object) -> None:
    with patch("app.main.measure") as mock_measure:
        response = client.post(
            BENCHMARK_URL,
            json={"algorithm": "mergesort", "size": size},
        )

    assert response.status_code == 400
    assert set(response.json()) == {"error"}
    assert isinstance(response.json()["error"], str)
    mock_measure.assert_not_called()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"algorithm": "mergesort"},
        {"size": 1000},
    ],
)
def test_benchmark_missing_fields(payload: dict[str, object]) -> None:
    with patch("app.main.measure") as mock_measure:
        response = client.post(BENCHMARK_URL, json=payload)

    assert response.status_code == 400
    assert set(response.json()) == {"error"}
    mock_measure.assert_not_called()


@pytest.mark.parametrize(
    "algorithm",
    ["unknown", "burbuja", "MERGESORT", "", 123, True, None, [], {}],
)
def test_benchmark_invalid_algorithm(algorithm: object) -> None:
    with patch("app.main.measure") as mock_measure:
        response = client.post(
            BENCHMARK_URL,
            json={"algorithm": algorithm, "size": 1000},
        )

    assert response.status_code == 400
    assert set(response.json()) == {"error"}
    mock_measure.assert_not_called()


def test_benchmark_algorithm_not_implemented(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(ALGORITHMS, "quicksort", raising=False)

    with patch("app.main.measure") as mock_measure:
        response = client.post(
            BENCHMARK_URL,
            json={"algorithm": "quicksort", "size": 1000},
        )

    assert response.status_code == 501
    assert set(response.json()) == {"error"}
    assert isinstance(response.json()["error"], str)
    mock_measure.assert_not_called()


def test_benchmark_invalid_json() -> None:
    with patch("app.main.measure") as mock_measure:
        response = client.post(
            BENCHMARK_URL,
            content='{"algorithm": "mergesort", "size":',
            headers={"Content-Type": "application/json"},
        )

    assert response.status_code == 400
    assert set(response.json()) == {"error"}
    mock_measure.assert_not_called()


def test_benchmark_preserves_time_precision() -> None:
    with patch("app.main.measure", return_value=0.000001):
        response = client.post(
            BENCHMARK_URL,
            json={"algorithm": "mergesort", "size": 1},
        )

    assert response.status_code == 200
    assert response.json()["timeMs"] == 0.000001
