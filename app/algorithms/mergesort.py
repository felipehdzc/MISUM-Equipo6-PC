def mergesort(values: list[int]) -> list[int]:
    """Devuelve una lista nueva con los valores ordenados de menor a mayor."""
    if len(values) <= 1:
        return values[:]

    middle = len(values) // 2
    return _merge(mergesort(values[:middle]), mergesort(values[middle:]))


def _merge(left: list[int], right: list[int]) -> list[int]:
    result: list[int] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result
