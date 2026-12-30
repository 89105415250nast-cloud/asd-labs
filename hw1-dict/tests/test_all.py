"""Запуск: python3 tests/test_all.py"""
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "attack"))

from hashtable import HashTable, poly31          # noqa: E402
from bst import BST                              # noqa: E402
from rbtree import RBTree                        # noqa: E402
from collide import collisions                   # noqa: E402

IMPLS = {"hash": HashTable, "bst": BST, "tree": RBTree}


def fuzz(cls, ops, alphabet, maxlen, seed):
    rnd = random.Random(seed)
    d, ref = cls(), {}
    for i in range(ops):
        k = bytes(rnd.choices(alphabet, k=rnd.randint(1, maxlen)))
        r = rnd.random()
        if r < 0.45:
            v = rnd.randint(-10**9, 10**9)
            assert d.insert(k, v) == (k not in ref)
            ref[k] = v
        elif r < 0.7:
            assert d.find(k) == ref.get(k)
        else:
            assert d.erase(k) == (k in ref)
            ref.pop(k, None)
        assert d.size() == len(ref)
        if isinstance(d, RBTree) and i % 97 == 0:
            d.check()
    assert d.items() == sorted(ref.items())
    if isinstance(d, RBTree):
        d.check()


def test_fuzz():
    for name, cls in IMPLS.items():
        fuzz(cls, 30000, b"abc", 7, 1)          # много перезаписей и удалений
        fuzz(cls, 30000, bytes(range(33, 127)), 4, 2)


def test_two_children_and_root():
    for cls in (BST, RBTree):
        d = cls()
        for k in [b"m", b"f", b"t", b"c", b"h", b"p", b"w", b"g", b"i"]:
            d.insert(k, 1)
        for k in [b"f", b"m", b"t", b"zz", b"h"]:   # 2 сына, корень, нет ключа
            d.erase(k)
            if isinstance(d, RBTree):
                d.check()
        assert [k for k, _ in d.items()] == sorted(k for k, _ in d.items())


def test_sorted_degenerate():
    n = 50000                                     # BST высотой n, без рекурсии
    keys = [b"%08d" % i for i in range(n)]
    for cls in (BST,):
        d = cls()
        for k in keys[:5000]:
            d.insert(k, 1)
        assert d.height() == 5000
        assert len(d.items()) == 5000
    t = RBTree()
    for k in keys:
        t.insert(k, 1)
    t.check()
    assert t.height() <= 2 * 16.6                 # 2*log2(n+1)
    for k in keys[::2]:
        t.erase(k)
    t.check()


def test_collisions():
    n = 3000
    ks = collisions(n)
    assert len(set(ks)) == n
    assert len({poly31(k) for k in ks}) == 1
    for cls in IMPLS.values():
        d = cls()
        for i, k in enumerate(ks):
            assert d.insert(k, i)
        for i, k in enumerate(ks):
            assert d.find(k) == i
        for k in ks[::2]:
            assert d.erase(k)
        assert d.size() == n // 2


def test_driver_agree():
    rnd = random.Random(5)
    lines = []
    for _ in range(3000):
        k = "".join(rnd.choices("abAB10", k=rnd.randint(1, 4)))
        lines.append(rnd.choice([f"INSERT {k} {rnd.randint(-99, 99)}",
                                 f"FIND {k}", f"ERASE {k}", "SIZE",
                                 "DUMP", "BAD cmd", f"INSERT {k} +1",
                                 "INSERT a 9223372036854775808"]))
    outs = []
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, "in.txt")
        with open(inp, "w") as f:
            f.write("\n".join(lines) + "\n")
        for impl in IMPLS:
            out = os.path.join(td, impl + ".txt")
            subprocess.run([sys.executable, os.path.join(ROOT, "src/main.py"),
                            "--impl", impl, inp, out], check=True)
            outs.append(open(out, "rb").read())
    assert outs[0] == outs[1] == outs[2]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
