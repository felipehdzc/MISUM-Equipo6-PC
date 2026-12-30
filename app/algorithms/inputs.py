import random


def random_list(size: int) -> list[int]:
    """Genera una lista de enteros aleatorios del tamaño indicado."""
    return [random.randint(0, 1_000_000) for _ in range(size)]
