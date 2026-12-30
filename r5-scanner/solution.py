"""Р5. Сигнатурный сканер: наивный поиск, КМП и автомат Ахо-Корасика.

Запуск: solution.py --method naive|ac|kmp вход.txt выход.txt [--bench]
"""
import sys
import time
from collections import deque


def parse(raw):
    """Разбор входа по io-format.md. Возвращает (список сигнатур, данные)."""
    pos, number, header, sigs = 0, 0, False, []
    while pos < len(raw):
        number += 1
        end = pos
        while end < len(raw) and raw[end] != 10:
            end += 1
        line = raw[pos:end]
        if line.endswith(b"\r"):
            line = line[:-1]
        pos = end + 1
        if not line:
            continue
        if not header:
            if line.strip(b" \t") != b"SIGNATURES":
                raise ValueError(f"ERROR {number} bad_header")
            header = True
        elif line == b"DATA":
            return sigs, raw[pos:]
        else:
            sigs.append(line)
    raise ValueError(f"ERROR {number + 1} bad_header")


def naive(sigs, data):
    n, result = len(data), []
    for sig in sigs:
        m, count, first = len(sig), 0, -1
        for i in range(n - m + 1):
            j = 0
            while j < m and data[i + j] == sig[j]:
                j += 1
            if j == m:
                count += 1
                if first < 0:
                    first = i
        result.append((count, first))
    return result


def prefix_function(sig):
    """pi[i] - длина наибольшей собственной грани sig[:i+1]."""
    pi = [0] * len(sig)
    k = 0
    for i in range(1, len(sig)):
        while k and sig[i] != sig[k]:
            k = pi[k - 1]
        if sig[i] == sig[k]:
            k += 1
        pi[i] = k
    return pi


def kmp(sigs, data):
    """Кнут-Моррис-Пратт: O(n + m) на каждую сигнатуру."""
    result = []
    for sig in sigs:
        pi, m = prefix_function(sig), len(sig)
        k, count, first = 0, 0, -1
        for i, c in enumerate(data):
            while k and c != sig[k]:
                k = pi[k - 1]
            if c == sig[k]:
                k += 1
            if k == m:
                count += 1
                if first < 0:
                    first = i - m + 1
                k = pi[k - 1]    # не теряем перекрывающиеся вхождения
        result.append((count, first))
    return result


def build(sigs):
    """Бор со словарями переходов, суффиксные ссылки и ссылки на выход."""
    go, ids = [{}], [[]]
    for k, sig in enumerate(sigs):
        v = 0
        for c in sig:
            u = go[v].get(c)
            if u is None:
                u = len(go)
                go[v][c] = u
                go.append({})
                ids.append([])
            v = u
        ids[v].append(k)

    link = [0] * len(go)
    out = [0] * len(go)          # 0 = выхода нет (корень не терминален)
    queue = deque(go[0].values())
    while queue:
        v = queue.popleft()
        for c, u in go[v].items():
            f = link[v]
            while f and c not in go[f]:
                f = link[f]
            f = go[f].get(c, 0) if v else 0
            link[u] = f
            out[u] = f if ids[f] else out[f]
            queue.append(u)
    return go, ids, link, out


def aho_corasick(sigs, data, automaton):
    go, ids, link, out = automaton
    # Считаем по вершинам: одинаковые сигнатуры не замедляют проход
    count = [0] * len(go)
    last = [0] * len(go)         # конец первого вхождения
    v = 0
    for i, c in enumerate(data):
        while v and c not in go[v]:
            v = link[v]
        v = go[v].get(c, 0)
        u = v if ids[v] else out[v]
        while u:
            if not count[u]:
                last[u] = i
            count[u] += 1
            u = out[u]

    result = [(0, -1)] * len(sigs)
    for u, keys in enumerate(ids):
        for k in keys:
            if count[u]:
                result[k] = (count[u], last[u] - len(sigs[k]) + 1)
    return result


def main(argv):
    bench = "--bench" in argv
    args = [a for a in argv if a != "--bench"]
    if len(args) != 4 or args[0] != "--method" or args[1] not in ("naive", "ac", "kmp"):
        print("usage: solution.py --method naive|ac|kmp in out [--bench]", file=sys.stderr)
        return 2
    method, src, dst = args[1:]
    with open(src, "rb") as f:
        raw = f.read()
    try:
        sigs, data = parse(raw)
    except ValueError as e:
        with open(dst, "w", newline="\n") as f:
            f.write(f"{e}\n")
        return 0

    t0 = time.perf_counter()
    automaton = build(sigs) if method == "ac" else None
    t1 = time.perf_counter()
    if method == "ac":
        result = aho_corasick(sigs, data, automaton)
    elif method == "kmp":
        result = kmp(sigs, data)    # префикс-функции входят во время поиска
    else:
        result = naive(sigs, data)
    t2 = time.perf_counter()

    with open(dst, "w", newline="\n") as f:
        f.writelines(f"{c} {p}\n" for c, p in result)
    if bench:
        states = len(automaton[0]) if automaton else 0
        print(f"build={t1 - t0:.6f} search={t2 - t1:.6f} states={states}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
