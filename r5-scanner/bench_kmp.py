"""Худший случай наивного поиска: данные 'aaa...a', сигнатуры 'aa...ab'."""
import time

from solution import aho_corasick, build, kmp, naive


def measure(func, *args):
    best = float("inf")
    for _ in range(3):
        start = time.perf_counter()
        result = func(*args)
        best = min(best, time.perf_counter() - start)
    return best, result


def ac(sigs, data):
    return aho_corasick(sigs, data, build(sigs))


def run(title, sigs, data):
    a, r1 = measure(naive, sigs, data)
    b, r2 = measure(kmp, sigs, data)
    c, r3 = measure(ac, sigs, data)
    assert r1 == r2 == r3
    print(f"{title:>8} {a:10.4f} {b:10.4f} {c:10.4f}")


data = b"a" * 30000
print("Одна сигнатура, растёт длина m (секунды)")
print("       m      naive        kmp         ac")
for m in (8, 16, 32, 64, 128, 256):
    run(str(m), [b"a" * (m - 1) + b"b"], data)

print("Растёт число сигнатур K, m = 32")
print("       K      naive        kmp         ac")
for k in (1, 2, 4, 8, 16, 32):
    run(str(k), [b"a" * 31 + bytes([98 + i]) for i in range(k)], data)
