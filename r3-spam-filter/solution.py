
import re
import sys
import time

from hashtable import HashTable
from hashfuncs import fnv1a
from heap import k_smallest_heap
from quickselect import k_smallest_select

K_MAX = 10 ** 9

# Буква слова (io-format.md): 0-9, a-z, A-Z, а-п (D0 B0-BF), р-я (D1 80-8F),
# А-П (D0 90-9F), Р-Я (D0 A0-AF), Ё (D0 81), ё (D1 91). Всё остальное — разделитель.
WORD_RE = re.compile(rb"(?:[0-9A-Za-z]|\xd0[\x81\x90-\xbf]|\xd1[\x80-\x8f\x91])+")

# Нижний регистр побайтово: заглавная -> строчная.
_LOWER = {}
for _c in range(0x41, 0x5B):
    _LOWER[bytes([_c])] = bytes([_c + 0x20])
for _b in range(0x90, 0xA0):                      # А-П -> а-п
    _LOWER[bytes([0xD0, _b])] = bytes([0xD0, _b + 0x20])
for _b in range(0xA0, 0xB0):                      # Р-Я -> р-я
    _LOWER[bytes([0xD0, _b])] = bytes([0xD1, _b - 0x20])
_LOWER[b"\xd0\x81"] = b"\xd1\x91"                 # Ё -> ё
LETTER_RE = re.compile(rb"[A-Z]|\xd0[\x81\x90-\xaf]")


def tokenize(text: bytes):
    """Множество слов текста (bytes, в нижнем регистре)."""
    words = set()
    for w in WORD_RE.findall(text):
        words.add(LETTER_RE.sub(lambda m: _LOWER[m.group()], w))
    return words


def clean(line: bytes) -> bytes:
    """Завершающий \\r, затем пробелы и табуляции по краям."""
    if line.endswith(b"\r"):
        line = line[:-1]
    return line.strip(b" \t")


def parse_k(s: bytes):
    parts = s.replace(b"\t", b" ").split(b" ")
    parts = [p for p in parts if p]
    if len(parts) != 2 or parts[0] != b"K" or not parts[1].isdigit():
        return None
    digits = parts[1].lstrip(b"0")
    if len(digits) > 10:
        return None
    k = int(digits) if digits else 0
    return k if 1 <= k <= K_MAX else None


def parse(data: bytes):
    """-> (header_error_line | None, k, train, queries, errors)
    train: [(line_no, label_bytes, text_bytes)], queries: [text_bytes],
    errors: [line_no] для bad_train_line."""
    raw_lines = data.split(b"\n")
    if raw_lines and raw_lines[-1] == b"":
        raw_lines.pop()                 # завершающий \n не даёт новой строки
    n_lines = len(raw_lines)
    k = None
    state = 0                           # 0 ждём K, 1 ждём TRAIN, 2 TRAIN, 3 QUERY
    train, queries, errors = [], [], []
    for no, raw in enumerate(raw_lines, 1):
        s = clean(raw)
        if not s:
            continue
        if state == 0:
            k = parse_k(s)
            if k is None:
                return no, None, [], [], []
            state = 1
        elif state == 1:
            if s != b"TRAIN":
                return no, None, [], [], []
            state = 2
        elif state == 2:
            if s == b"QUERY":
                state = 3
                continue
            pos = s.find(b"||")
            if pos < 0:
                errors.append(no)
                continue
            label = s[:pos].strip(b" \t")
            if not label or b" " in label or b"\t" in label:
                errors.append(no)
                continue
            train.append((no, label, s[pos + 2:]))
        else:
            queries.append(s)
    if state < 2:
        return n_lines + 1, None, [], [], []
    return None, k, train, queries, errors


def build_bags(texts, vocab, counter):
    """Каждый текст -> кортеж уникальных индексов слов (отсортирован)."""
    bags = []
    for t in texts:
        idx = set()
        for w in tokenize(t):
            idx.add(vocab.get_or_add(w, counter))
        bags.append(tuple(sorted(idx)))
    return bags


def intersection_size(a, b):
    """Пересечение двух отсортированных массивов слиянием, O(|A|+|B|)."""
    i = j = c = 0
    la, lb = len(a), len(b)
    while i < la and j < lb:
        x, y = a[i], b[j]
        if x == y:
            c += 1
            i += 1
            j += 1
        elif x < y:
            i += 1
        else:
            j += 1
    return c


def distances(query_bag, train_bags, train_lines, mark):
    """Кандидаты (d, номер строки). Пересечение через метки: O(|B|) на письмо.
    mark — bytearray размера словаря; результат тот же, что у слияния."""
    for w in query_bag:
        mark[w] = 1
    q = len(query_bag)
    cands = []
    for bag, line in zip(train_bags, train_lines):
        inter = 0
        for w in bag:
            inter += mark[w]
        cands.append((q + len(bag) - 2 * inter, line))
    for w in query_bag:
        mark[w] = 0
    return cands


def k_smallest_sort(cands, k):
    return sorted(cands)[:k]


METHODS = {
    "sort": k_smallest_sort,
    "heap": k_smallest_heap,
    "select": k_smallest_select,
}


def vote(neigh, label_of_line):
    """Большинство; при равенстве — метка, раньше встреченная среди соседей."""
    counts = {}  # подсчёт голосов по меткам, не словарь слов
    for _, line in neigh:
        lab = label_of_line[line]
        counts[lab] = counts.get(lab, 0) + 1
    best = max(counts.values())
    for _, line in neigh:
        lab = label_of_line[line]
        if counts[lab] == best:
            return lab


def usage(msg):
    sys.stderr.write("error: %s\nusage: solution.py --method sort|heap|select input output\n" % msg)
    sys.exit(2)


def main(argv):
    method = None
    files = []
    want_time = want_stats = False
    k_override = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--method" and i + 1 < len(argv):
            method = argv[i + 1]
            i += 2
            continue
        if a == "--k" and i + 1 < len(argv) and argv[i + 1].isdigit():
            k_override = int(argv[i + 1])
            i += 2
            continue
        if a == "--time":
            want_time = True
        elif a == "--stats":
            want_stats = True
        else:
            files.append(a)
        i += 1
    if method not in METHODS or len(files) != 2:
        usage("bad arguments")
    pick = METHODS[method]

    t0 = time.perf_counter()
    try:
        with open(files[0], "rb") as f:
            data = f.read()
    except OSError as e:
        usage("cannot read input: %s" % e)
    head_err, k, train, queries, errors = parse(data)
    t1 = time.perf_counter()

    out = []
    vocab = None
    t_dist = t_sel = 0.0
    if head_err is not None:
        out.append(b"ERROR %d bad_header" % head_err)
    else:
        if k_override:
            k = k_override
        for no in errors:
            out.append(b"ERROR %d bad_train_line" % no)
        vocab = HashTable(fnv1a)
        nxt = [0]

        def counter():
            v = nxt[0]
            nxt[0] += 1
            return v

        train_bags = build_bags([t for _, _, t in train], vocab, counter)
        query_bags = build_bags(queries, vocab, counter)
        train_lines = [no for no, _, _ in train]
        label_of_line = {no: lab for no, lab, _ in train}
        t1b = time.perf_counter()
        if not train:
            for qi in range(1, len(queries) + 1):
                out.append(b"Q %d -" % qi)
        else:
            mark = bytearray(len(vocab))
            kk = min(k, len(train))
            for qi, qb in enumerate(query_bags, 1):
                a = time.perf_counter()
                cands = distances(qb, train_bags, train_lines, mark)
                b = time.perf_counter()
                neigh = pick(cands, kk)
                c = time.perf_counter()
                t_dist += b - a
                t_sel += c - b
                lab = vote(neigh, label_of_line)
                out.append(b"Q %d %s %s" % (qi, lab,
                           " ".join("%d:%d" % (ln, d) for d, ln in neigh).encode()))

    try:
        with open(files[1], "wb") as f:
            if out:
                f.write(b"\n".join(out) + b"\n")
    except OSError as e:
        usage("cannot write output: %s" % e)

    if want_time and vocab is not None:
        nq = max(len(queries), 1)
        sys.stderr.write(
            "n_train=%d n_query=%d k=%d vocab=%d\n"
            "read+parse   %.6f s\n"
            "dictionary   %.6f s\n"
            "distances    %.6f s (%.6f per query)\n"
            "selection    %.6f s (%.6f per query) [%s]\n"
            % (len(train), len(queries), k, len(vocab), t1 - t0, t1b - t1,
               t_dist, t_dist / nq, t_sel, t_sel / nq, method))
    if want_stats and vocab is not None:
        s = vocab.stats()
        sys.stderr.write(
            "hash table (DZ1 chains, FNV-1a, max load %.2f):\n"
            "  words=%d m=%d load=%.3f avg_chain(non-empty)=%.3f max_chain=%d "
            "empty=%d rehashes=%d\n"
            % (HashTable.MAX_LOAD, s["size"], s["m"], s["load"],
               s["avg_chain_nonempty"], s["max_chain"], s["empty_buckets"], s["rehashes"]))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except MemoryError:
        sys.stderr.write("error: out of memory\n")
        sys.exit(1)
