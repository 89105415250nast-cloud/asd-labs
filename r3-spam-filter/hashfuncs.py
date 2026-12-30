

MASK64 = (1 << 64) - 1
FNV_OFFSET = 14695981039346656037
FNV_PRIME = 1099511628211


def fnv1a(data: bytes) -> int:
    """FNV-1a: сначала xor с байтом, затем умножение на простое FNV, mod 2^64."""
    h = FNV_OFFSET
    for b in data:
        h ^= b
        h = (h * FNV_PRIME) & MASK64
    return h


def djb2(data: bytes) -> int:
    h = 5381
    for b in data:
        h = (h * 33 + b) & MASK64
    return h


def poly31_64(data: bytes) -> int:
    h = 0
    for b in data:
        h = (h * 31 + b) & MASK64
    return h
