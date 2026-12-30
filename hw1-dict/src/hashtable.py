


MASK64 = (1 << 64) - 1


def poly31(key: bytes) -> int:
    """Фиксированная функция ДЗ1: полином по основанию 31 mod 2^32."""
    h = 0
    for b in key:
        h = (h * 31 + b) & 0xFFFFFFFF
    return h


class HashTable:
    MIN_CAPACITY = 16
    MAX_LOAD = 1.0  # рост вдвое при n > MAX_LOAD * m (для цепочек 0.75-1)

    def __init__(self, hash_func=poly31, capacity=MIN_CAPACITY):
        self._hash = hash_func
        self._m = max(capacity, self.MIN_CAPACITY)
        self._buckets = [None] * self._m  # None или список [key, value]
        self._n = 0

    def __len__(self):
        return self._n

    def size(self):
        return self._n

    def _index(self, key):
        return (self._hash(key) & MASK64) % self._m

    def _grow(self):
        old = self._buckets
        self._m *= 2
        self._buckets = [None] * self._m
        for chain in old:
            if chain:
                for pair in chain:
                    i = self._index(pair[0])
                    if self._buckets[i] is None:
                        self._buckets[i] = []
                    self._buckets[i].append(pair)

    def insert(self, key, value):
        """True - новый ключ (NEW), False - перезапись (UPDATED)."""
        i = self._index(key)
        chain = self._buckets[i]
        if chain is None:
            chain = self._buckets[i] = []
        for pair in chain:
            if pair[0] == key:
                pair[1] = value
                return False
        chain.append([key, value])
        self._n += 1
        if self._n > self.MAX_LOAD * self._m:
            self._grow()
        return True

    def find(self, key):
        """Значение или None."""
        chain = self._buckets[self._index(key)]
        if chain:
            for pair in chain:
                if pair[0] == key:
                    return pair[1]
        return None

    def erase(self, key):
        """True, если ключ был удалён."""
        chain = self._buckets[self._index(key)]
        if chain:
            for j, pair in enumerate(chain):
                if pair[0] == key:
                    chain[j] = chain[-1]
                    chain.pop()
                    self._n -= 1
                    return True
        return False

    def items(self):
        """Обход в порядке ключей: сбор всех пар + сортировка, O(n log n)."""
        out = [(p[0], p[1]) for chain in self._buckets if chain for p in chain]
        out.sort()
        return out