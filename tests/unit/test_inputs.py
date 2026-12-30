import pytest

from app.algorithms.inputs import random_list


@pytest.mark.parametrize("size", [0, 1, 1000])
def test_random_list_respeta_el_tamano(size: int) -> None:
    assert len(random_list(size)) == size


def test_random_list_genera_listas_distintas() -> None:
    assert random_list(1000) != random_list(1000)
