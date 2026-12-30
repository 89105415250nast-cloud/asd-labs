
import re
import sys

from interface import Dictionary
from hashtable import HashTable, poly31

Dictionary.register(HashTable)

_INT = re.compile(rb"-?[0-9]+")
_MIN, _MAX = -(1 << 63), (1 << 63) - 1


def make(impl):
    if impl == "hash":
        return HashTable(poly31)
    if impl == "bst":
        from bst import BST          # TODO
        return BST()
    if impl == "tree":
        from rbtree import RBTree    # TODO
        return RBTree()
    raise SystemExit("unknown impl: " + impl)


def valid_key(k):
    return 1 <= len(k) <= 256 and all(b > 0x20 and b != 0x7F for b in k)


def parse_value(tok):
    if not _INT.fullmatch(tok):
        return None
    neg = tok.startswith(b"-")
    digits = tok.lstrip(b"-").lstrip(b"0")
    if len(digits) > 19:             # защита от огромных чисел
        return None
    v = int(digits or b"0")
    v = -v if neg else v
    return v if _MIN <= v <= _MAX else None


def run(d, data):
    out = []
    for line in data.split(b"\n"):
        t = line.split()             # разделители: пробел, \t, \r, \v, \f
        if not t:
            continue
        cmd, n = t[0], len(t)
        if cmd == b"INSERT" and n == 3 and valid_key(t[1]):
            v = parse_value(t[2])
            if v is None:
                out.append(b"BAD")
            else:
                out.append(b"NEW" if d.insert(t[1], v) else b"UPDATED")
        elif cmd == b"FIND" and n == 2 and valid_key(t[1]):
            v = d.find(t[1])
            out.append(b"NOT_FOUND" if v is None else str(v).encode())
        elif cmd == b"ERASE" and n == 2 and valid_key(t[1]):
            out.append(b"ERASED" if d.erase(t[1]) else b"ABSENT")
        elif cmd == b"SIZE" and n == 1:
            out.append(str(d.size()).encode())
        elif cmd == b"DUMP" and n == 1:
            it = d.items()
            out.append(b"DUMP %d" % len(it))
            out.extend(k + b" " + str(v).encode() for k, v in it)
        else:
            out.append(b"BAD")
    return out


def main(argv):
    if len(argv) != 5 or argv[1] != "--impl":
        sys.exit("usage: main.py --impl hash|bst|tree in out")
    with open(argv[3], "rb") as f:
        data = f.read()
    out = run(make(argv[2]), data)
    with open(argv[4], "wb") as f:
        f.write(b"\n".join(out) + (b"\n" if out else b""))


if __name__ == "__main__":
    main(sys.argv)
