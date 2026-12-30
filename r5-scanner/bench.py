"""Замеры для отчёта: время от числа сигнатур K и худший случай Ахо-Корасика.

Запуск (рядом с solution.py): py bench.py
Входы строятся здесь же, не через gen.py курса.
"""
import math
import random
import time

from solution import aho_corasick, build, naive

SEED, SIZE = 403656, 30000


def measure(func, *args):
    """Лучшее из трёх запусков: (секунды, результат)."""
    best = float("inf")
    for _ in range(3):
        start = time.perf_counter()
        result = func(*args)
        best = min(best, time.perf_counter() - start)
    return best, result


rng = random.Random(SEED)
data = bytes(rng.randrange(256) for _ in range(SIZE))
all_sigs = [bytes(rng.randrange(256) for _ in range(8)) for _ in range(1600)]

print("K;naive;naive/K;ac_search;ac_build;states")
rows = []
for k in (1, 2, 4, 8, 16, 32, 50, 100, 200, 400, 800, 1600):
    sigs = all_sigs[:k]
    t_build, automaton = measure(build, sigs)
    t_ac, r1 = measure(aho_corasick, sigs, data, automaton)
    t_naive, r2 = measure(naive, sigs, data)
    assert r1 == r2
    rows.append((k, t_naive, t_ac, t_build))
    print(f"{k};{t_naive:.4f};{t_naive / k:.6f};{t_ac:.4f};{t_build:.5f};{len(automaton[0])}")

print("\nХудший случай Ахо-Корасика: данные 'aaa...a', сигнатуры 'a', 'aa', ...")
print("K;matches;ac_search;ns_per_match")
data_a = b"a" * SIZE
for k in (25, 50, 100, 200, 400, 800):
    sigs = [b"a" * m for m in range(1, k + 1)]
    automaton = build(sigs)
    t, result = measure(aho_corasick, sigs, data_a, automaton)
    z = sum(count for count, _ in result)
    print(f"{k};{z};{t:.4f};{t / z * 1e9:.1f}")

try:
    import matplotlib.pyplot as plt
except ImportError:
    print("\nДля графиков: py -m pip install matplotlib")
else:
    ks, tn, ta, tb = zip(*rows)
    for values, label in ((tn, "наивный, поиск"), (ta, "Ахо-Корасик, поиск"),
                          (tb, "Ахо-Корасик, построение")):
        plt.plot(ks, values, marker="o", label=label)
    plt.xscale("log", base=2)
    plt.yscale("log")
    plt.xlabel("Число сигнатур K")
    plt.ylabel("Время, с")
    plt.legend()
    plt.grid(True)
    plt.savefig("bench.png", dpi=150)
    print("\nГрафик сохранён в bench.png")
