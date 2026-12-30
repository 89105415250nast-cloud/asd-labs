"""Бенчмарк по протоколу С2.  python3 bench/bench.py [out.csv]

Нагрузка = вставка всех ключей, затем поиск всех ключей.
Прогрев: полный прогон на 1000 ключей той же нагрузки. 7 повторов, медиана и
квартили. GC отключён во всех замерах. Таймаут точки 10 с (SIGALRM): при
превышении точка помечается TIMEOUT и бóльшие размеры не запускаются.
"""
import csv
import gc
import os
import platform
import random
import signal
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "attack"))

from hashtable import HashTable                  # noqa: E402
from bst import BST                              # noqa: E402
from rbtree import RBTree                        # noqa: E402
from collide import collisions                   # noqa: E402

SIZES = [1000, 3000, 10000, 30000, 100000]
REPEATS, LIMIT, SEED = 7, 10.0, 12345
IMPLS = {"hash": HashTable, "bst": BST, "tree": RBTree}


def random_keys(n, seed=SEED):
    rnd = random.Random(seed)
    s = set()
    while len(s) < n:
        s.add("".join(rnd.choices("abcdefghijklmnopqrstuvwxyz0123456789",
                                  k=12)).encode())
    ks = sorted(s)
    rnd.shuffle(ks)
    return ks


def workload_keys(name, n):
    if name == "random":
        return random_keys(n)
    if name == "sorted":
        return sorted(random_keys(n))
    return collisions(n)                          # подобранные коллизии


class Timeout(Exception):
    pass


def _alarm(*_):
    raise Timeout


def run_once(cls, keys):
    d = cls()
    t0 = time.perf_counter()
    for i, k in enumerate(keys):
        d.insert(k, i)
    for k in keys:
        d.find(k)
    return time.perf_counter() - t0


def measure(impl, workload, n):
    cls = IMPLS[impl]
    keys = workload_keys(workload, n)
    run_once(cls, workload_keys(workload, 1000))   # прогрев
    times = []
    signal.signal(signal.SIGALRM, _alarm)
    for _ in range(REPEATS):
        gc.collect()
        gc.disable()
        signal.setitimer(signal.ITIMER_REAL, LIMIT)
        try:
            times.append(run_once(cls, keys))
        except Timeout:
            return None
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            gc.enable()
    q = statistics.quantiles(times, n=4)
    return statistics.median(times), q[0], q[2]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "bench/results.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl", "workload", "n", "median", "q1", "q3", "status"])
        for workload in ("random", "sorted", "collisions"):
            for impl in IMPLS:
                dead = False
                for n in SIZES:
                    if dead:
                        w.writerow([impl, workload, n, "", "", "", "SKIPPED"])
                        continue
                    r = measure(impl, workload, n)
                    if r is None:
                        dead = True
                        w.writerow([impl, workload, n, "", "", "", "TIMEOUT"])
                    else:
                        w.writerow([impl, workload, n, *r, "ok"])
                    f.flush()
                    print(impl, workload, n, "TIMEOUT" if r is None else
                          "%.4f" % r[0], flush=True)
    with open(os.path.join(os.path.dirname(out), "env.txt"), "w") as f:
        f.write("Python %s, %s, %s\nGC disabled during timing; "
                "time.perf_counter; seed %d; repeats %d; timeout %.0f s\n" % (
                    sys.version.split()[0], platform.platform(),
                    platform.processor() or platform.machine(), SEED,
                    REPEATS, LIMIT))


if __name__ == "__main__":
    main()
