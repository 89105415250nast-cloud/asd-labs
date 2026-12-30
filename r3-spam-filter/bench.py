
import sys, time, statistics
from solution import parse, build_bags, distances, METHODS
from hashtable import HashTable
from hashfuncs import fnv1a

REPEATS = 7
HYP = {"sort": lambda n, k: n * max(1, n.bit_length()),
       "heap": lambda n, k: n * max(1, k.bit_length()),
       "select": lambda n, k: n + k * max(1, k.bit_length())}

def main(argv):
    frac = None
    if argv[:1] == ["--k-frac"]:
        frac = float(argv[1]); argv = argv[2:]
    print("n,k,method,median_s,min_s,max_s,t_over_f,share_dict,share_dist,share_select")
    for path in sorted(argv, key=lambda p: int("".join(c for c in p if c.isdigit()) or 0)):
        _, k, train, queries, _ = parse(open(path, "rb").read())
        n = len(train)
        if frac: k = max(1, int(n * frac))
        t0 = time.perf_counter()
        vocab = HashTable(fnv1a); nxt = [0]
        def cnt():
            v = nxt[0]; nxt[0] += 1; return v
        tb = build_bags([t for _, _, t in train], vocab, cnt)
        qb = build_bags(queries, vocab, cnt)
        t_dict = time.perf_counter() - t0
        lines = [no for no, _, _ in train]; mark = bytearray(len(vocab))
        t0 = time.perf_counter()
        cands_all = [distances(q, tb, lines, mark) for q in qb]
        t_dist = (time.perf_counter() - t0) / len(qb)
        for m, fn in METHODS.items():
            samples = []
            for _ in range(REPEATS):
                t0 = time.perf_counter()
                for c in cands_all:
                    fn(c, k)
                samples.append((time.perf_counter() - t0) / len(cands_all))
            med = statistics.median(samples)
            total = t_dict / len(qb) + t_dist + med
            print("%d,%d,%s,%.6g,%.6g,%.6g,%.4g,%.3f,%.3f,%.3f" % (
                n, k, m, med, min(samples), max(samples), med / HYP[m](n, k),
                t_dict / len(qb) / total, t_dist / total, med / total))
            sys.stdout.flush()

if __name__ == "__main__":
    main(sys.argv[1:])
