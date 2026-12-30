"""Самопроверка: независимая побайтовая реализация io-format.md на dict/set/sorted
(библиотечные словари — только как эталон) + случайные тесты трёх способов."""
import os, random, subprocess, sys, tempfile


def ref_words(t):
    words, cur, i = set(), bytearray(), 0
    while i < len(t):
        b = t[i]
        nb = t[i + 1] if i + 1 < len(t) else -1
        ch = None
        if 0x30 <= b <= 0x39 or 0x61 <= b <= 0x7A: ch = bytes([b])
        elif 0x41 <= b <= 0x5A: ch = bytes([b + 0x20])
        elif b == 0xD0 and 0xB0 <= nb <= 0xBF: ch = bytes([b, nb])
        elif b == 0xD1 and 0x80 <= nb <= 0x8F: ch = bytes([b, nb])
        elif b == 0xD0 and 0x90 <= nb <= 0x9F: ch = bytes([0xD0, nb + 0x20])
        elif b == 0xD0 and 0xA0 <= nb <= 0xAF: ch = bytes([0xD1, nb - 0x20])
        elif (b, nb) in ((0xD0, 0x81), (0xD1, 0x91)): ch = b"\xd1\x91"
        if ch is None:
            if cur: words.add(bytes(cur)); cur = bytearray()
            i += 1
        else:
            cur += ch
            i += len(ch) if b >= 0x80 else 1
    if cur: words.add(bytes(cur))
    return words


def reference(data):
    lines = data.split(b"\n")
    if lines and lines[-1] == b"": lines.pop()
    ne = []
    for no, l in enumerate(lines, 1):
        if l.endswith(b"\r"): l = l[:-1]
        l = l.strip(b" \t")
        if l: ne.append((no, l))
    if not ne: return b"ERROR %d bad_header\n" % (len(lines) + 1)
    no, h = ne[0]
    p = h.split()
    ok = len(p) == 2 and p[0] == b"K" and p[1].isdigit() and 1 <= int(p[1]) <= 10**9
    if not ok: return b"ERROR %d bad_header\n" % no
    k = int(p[1])
    if len(ne) < 2: return b"ERROR %d bad_header\n" % (len(lines) + 1)
    if ne[1][1] != b"TRAIN": return b"ERROR %d bad_header\n" % ne[1][0]
    out, train, queries, inq = [], [], [], False
    for no, l in ne[2:]:
        if inq: queries.append(l); continue
        if l == b"QUERY": inq = True; continue
        if b"||" not in l: out.append(b"ERROR %d bad_train_line" % no); continue
        lab, txt = l.split(b"||", 1); lab = lab.strip(b" \t")
        if not lab or b" " in lab or b"\t" in lab:
            out.append(b"ERROR %d bad_train_line" % no); continue
        train.append((no, lab, ref_words(txt)))
    labs = {no: lab for no, lab, _ in train}
    for qi, q in enumerate(queries, 1):
        if not train: out.append(b"Q %d -" % qi); continue
        qs = ref_words(q)
        c = sorted((len(qs) + len(b) - 2 * len(qs & b), no) for no, _, b in train)[:k]
        cnt = {}
        for _, no in c: cnt[labs[no]] = cnt.get(labs[no], 0) + 1
        best = max(cnt.values())
        lab = next(labs[no] for _, no in c if cnt[labs[no]] == best)
        out.append(b"Q %d %s " % (qi, lab) + " ".join("%d:%d" % (n, d) for d, n in c).encode())
    return b"\n".join(out) + b"\n" if out else b""


def run(m, inp):
    fd, outp = tempfile.mkstemp(); os.close(fd)
    r = subprocess.run([sys.executable, "solution.py", "--method", m, inp, outp],
                       capture_output=True, timeout=60)
    assert r.returncode == 0, (m, inp, r.stderr)
    s = open(outp, "rb").read(); os.unlink(outp); return s


def tokens(b): return b.split()


def gen(rng):
    words = ["скидка", "Сегодня", "СЕГОДНЯ", "ёлка", "ЁЛКА", "елка", "SALE75", "w1", "10:00",
             "x_y", "Купите!", "№5", "—", "\xe9t\xe9", "і", "a", "Б"]
    out = []
    if rng.random() < 0.15:
        out.append(rng.choice(["K 0", "K", "k 3", "K 3 4", "K x", "K 99999999999", "K\t007", " "]))
    else:
        out.append("K %d" % rng.randint(1, 12) + rng.choice(["", " ", "\r", "\t"]))
    if rng.random() < 0.05: out.append("")
    out.append(rng.choice(["TRAIN"] * 10 + ["train", "TRAINX", " TRAIN\t"]))
    for _ in range(rng.randint(0, 50)):
        if rng.random() < 0.08:
            out.append(rng.choice(["no sep", " || текст", "a b || x", "ham||", "QUERY ||x", "", "  \t"]))
        else:
            out.append("%s %s %s" % (rng.choice(["ham", "spam", "phish", "x|y"]),
                       rng.choice(["||", " || ", "||||"]),
                       " ".join(rng.choice(words) for _ in range(rng.randint(0, 6)))))
    if rng.random() < 0.9:
        out.append("QUERY")
        for _ in range(rng.randint(0, 8)):
            out.append(" ".join(rng.choice(words) for _ in range(rng.randint(0, 5))))
    b = "\n".join(out).encode() + rng.choice([b"", b"\n", b"\n\n"])
    if rng.random() < 0.2:
        b += bytes(rng.randrange(256) for _ in range(30))
    return b


if __name__ == "__main__":
    rng = random.Random(7)
    files = list(sys.argv[1:])
    tmp = []
    for _ in range(150):
        fd, p = tempfile.mkstemp(suffix=".in"); os.write(fd, gen(rng)); os.close(fd)
        files.append(p); tmp.append(p)
    for extra in [b"", b"\n\n", b"K 3\n", b"K 3\nTRAIN", b"K 3\nTRAIN\nQUERY\nq\n", b"\xff\xfe\x00"]:
        fd, p = tempfile.mkstemp(suffix=".in"); os.write(fd, extra); os.close(fd)
        files.append(p); tmp.append(p)
    bad = 0
    for p in files:
        ref = reference(open(p, "rb").read())
        for m in ("sort", "heap", "select"):
            got = run(m, p)
            if tokens(got) != tokens(ref):
                bad += 1; print("MISMATCH", m, p); print(" ref", ref[:200]); print(" got", got[:200])
    for p in tmp:
        if bad == 0: os.unlink(p)
    print("checked", len(files), "files x 3 methods:", "OK" if not bad else "%d mismatches" % bad)
