
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ("src", "attack"):
    sys.path.insert(0, os.path.join(ROOT, d))

from hashtable import HashTable, poly31                  # noqa: E402
from randhash import poly31_random_init, poly_random_base  # noqa: E402
from collide import collisions                           # noqa: E402

HASHES = [("фиксированный (база 31)", poly31),
          ("случайное начальное h", poly31_random_init(2026)),
          ("случайная база mod 2^61-1", poly_random_base(2026))]

print("%-28s %6s %10s %12s %10s" % ("хеш", "n", "разных h", "макс.цепочка", "время, с"))
for n in (1000, 3000, 10000):
    keys = collisions(n)
    for name, h in HASHES:
        t = HashTable(h)
        t0 = time.perf_counter()
        for i, k in enumerate(keys):
            t.insert(k, i)
        dt = time.perf_counter() - t0
        longest = max(len(c) for c in t._buckets if c)
        print("%-28s %6d %10d %12d %10.3f" % (name, n, len({h(k) for k in keys}),
                                              longest, dt))
