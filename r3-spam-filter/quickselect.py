
import random

from heap import heap_sort

_rng = random.Random(20260913)


def select_k_smallest(a, k):
    """Переставляет список a так, что a[:k] — k наименьших (в произвольном порядке)."""
    n = len(a)
    if k <= 0:
        return
    if k >= n:
        return
    lo, hi = 0, n - 1
    target = k - 1  # позиция k-го по счёту элемента
    rnd = _rng.randint
    while lo < hi:
        p = rnd(lo, hi)
        a[p], a[hi] = a[hi], a[p]
        pivot = a[hi]
        store = lo
        for i in range(lo, hi):
            if a[i] < pivot:
                a[i], a[store] = a[store], a[i]
                store += 1
        a[store], a[hi] = a[hi], a[store]
        if store == target:
            return
        if store < target:
            lo = store + 1
        else:
            hi = store - 1


def k_smallest_select(cands, k):
    a = list(cands)
    k = min(k, len(a))
    select_k_smallest(a, k)
    return heap_sort(a[:k])  # O(k log k), своя куча
