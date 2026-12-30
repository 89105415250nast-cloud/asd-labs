
import math
import random
import sys

from hashfuncs import fnv1a
from hashtable import HashTable
from heap import k_smallest_heap
from solution import WORD_RE, LETTER_RE, _LOWER, parse

SEED = 95269
FOLDS = 5
K_LIST = [1, 3, 5, 7, 11, 15, 25, 51]
CLASSES = [b"ham", b"spam", b"phish"]
METRICS = ["basic", "jaccard", "cosine"]


def words_with_counts(text):
    """Список (индекс слова, частота) — частоты для косинусной меры."""
    return [LETTER_RE.sub(lambda m: _LOWER[m.group()], w) for w in WORD_RE.findall(text)]


class Corpus:
    def __init__(self, train):
        self.vocab = HashTable(fnv1a)
        nxt = [0]

        def counter():
            v = nxt[0]
            nxt[0] += 1
            return v

        self.lines = [no for no, _, _ in train]
        self.labels = [lab for _, lab, _ in train]
        self.texts = [t for _, _, t in train]
        self.sets, self.freqs = [], []        # sets: кортеж индексов; freqs: [(idx, cnt)]
        for t in self.texts:
            ids = sorted(self.vocab.get_or_add(w, counter) for w in words_with_counts(t))
            fr = []
            for x in ids:                      # подсчёт частот по отсортированному списку
                if fr and fr[-1][0] == x:
                    fr[-1][1] += 1
                else:
                    fr.append([x, 1])
            self.freqs.append([tuple(p) for p in fr])
            self.sets.append(tuple(p[0] for p in fr))
        self.norm = [math.sqrt(sum(c * c for _, c in f)) for f in self.freqs]
        self.post = [[] for _ in range(len(self.vocab))]   # инвертированный индекс
        for d, f in enumerate(self.freqs):
            for w, c in f:
                self.post[w].append((d, c))

    def distances(self, qd, allowed, metric):
        """Кандидаты (расстояние, номер строки) от письма qd до писем из allowed."""
        n = len(self.sets)
        inter = [0] * n
        dot = [0] * n
        for w, c in self.freqs[qd]:
            for d, cd in self.post[w]:
                inter[d] += 1
                dot[d] += c * cd
        qa = len(self.sets[qd])
        qn = self.norm[qd]
        out = []
        for d in allowed:
            b = len(self.sets[d])
            if metric == "basic":
                dist = qa + b - 2 * inter[d]
            elif metric == "jaccard":
                union = qa + b - inter[d]
                dist = 1.0 - inter[d] / union if union else 0.0
            else:
                den = qn * self.norm[d]
                dist = 1.0 - dot[d] / den if den else 1.0
            out.append((dist, self.lines[d]))
        return out


def vote(neigh, label_of_line):
    counts = {}
    for _, ln in neigh:
        counts[label_of_line[ln]] = counts.get(label_of_line[ln], 0) + 1
    best = max(counts.values())
    for _, ln in neigh:
        if counts[label_of_line[ln]] == best:
            return label_of_line[ln]


def crossval(corpus):
    n = len(corpus.sets)
    order = list(range(n))
    random.Random(SEED).shuffle(order)
    fold_of = [0] * n
    for i, d in enumerate(order):
        fold_of[d] = i % FOLDS
    label_of_line = dict(zip(corpus.lines, corpus.labels))
    kmax = max(K_LIST)
    # pred[metric][k] = список (истинная, предсказанная); neigh — для поиска примеров
    pred = {m: {k: [] for k in K_LIST} for m in METRICS}
    nearest = {m: [None] * n for m in METRICS}
    for f in range(FOLDS):
        allowed = [d for d in range(n) if fold_of[d] != f]
        for qd in range(n):
            if fold_of[qd] != f:
                continue
            for m in METRICS:
                neigh = k_smallest_heap(corpus.distances(qd, allowed, m), kmax)
                nearest[m][qd] = neigh
                for k in K_LIST:
                    pred[m][k].append((corpus.labels[qd], vote(neigh[:k], label_of_line)))
    return pred, nearest, label_of_line


def confusion(pairs):
    mat = {(a, b): 0 for a in CLASSES for b in CLASSES}
    for t, p in pairs:
        if (t, p) in mat:
            mat[(t, p)] += 1
    return mat


def s(b):
    return b.decode("utf-8", "replace")


def main(path):
    head_err, k_file, train, queries, errors = parse(open(path, "rb").read())
    if head_err is not None or not train:
        sys.exit("нет корректной обучающей выборки")
    corpus = Corpus(train)
    pred, nearest, label_of_line = crossval(corpus)
    n = len(train)
    p = print
    p("# Р3, повышенный уровень: метрики и качество классификации\n")
    p("Вход: `%s`, писем: %d (%s), кросс-валидация %d частей, seed %d.\n" % (
        path, n, ", ".join("%s %d" % (s(c), corpus.labels.count(c)) for c in CLASSES),
        FOLDS, SEED))

    p("## 1. Доля верных ответов (accuracy) по метрикам и k\n")
    p("| k | " + " | ".join(METRICS) + " |")
    p("|---|" + "---|" * len(METRICS))
    for k in K_LIST:
        row = []
        for m in METRICS:
            pr = pred[m][k]
            row.append("%.3f" % (sum(t == q for t, q in pr) / len(pr)))
        p("| %d | %s |" % (k, " | ".join(row)))

    p("\n## 2. Длина писем-соседей (среднее число разных слов, k = %d)\n" % k_file)
    avg_len = sum(len(x) for x in corpus.sets) / n
    p("Средняя длина письма в выборке: %.2f слова.\n" % avg_len)
    idx_of_line = {ln: i for i, ln in enumerate(corpus.lines)}
    for m in METRICS:
        tot = cnt = 0
        for neigh in nearest[m]:
            for _, ln in neigh[:k_file]:
                tot += len(corpus.sets[idx_of_line[ln]])
                cnt += 1
        p("- %s: %.2f" % (m, tot / cnt))

    p("\n## 3. Матрицы ошибок (строки — истинный класс, столбцы — ответ)\n")
    for m in METRICS:
        for k in (1, k_file, 25):
            mat = confusion(pred[m][k])
            fp = mat[(b"ham", b"spam")] + mat[(b"ham", b"phish")]
            fn = sum(mat[(c, b"ham")] for c in (b"spam", b"phish"))
            ham_tot = sum(mat[(b"ham", c)] for c in CLASSES)
            bad_tot = n - ham_tot
            p("**%s, k = %d**\n" % (m, k))
            p("| истина \\ ответ | " + " | ".join(s(c) for c in CLASSES) + " |")
            p("|---|---|---|---|")
            for a in CLASSES:
                p("| %s | %s |" % (s(a), " | ".join(str(mat[(a, b)]) for b in CLASSES)))
            p("\nЛожноположительные (ham → spam/phish): %d из %d (%.1f%%); "
              "ложноотрицательные (spam/phish → ham): %d из %d (%.1f%%), из них phish → ham: %d.\n"
              % (fp, ham_tot, 100 * fp / ham_tot, fn, bad_tot, 100 * fn / bad_tot,
                 mat[(b"phish", b"ham")]))

    p("## 4. FP и FN в зависимости от k\n")
    p("| k | " + " | ".join("%s FP | %s FN" % (m, m) for m in METRICS) + " |")
    p("|---|" + "---|---|" * len(METRICS))
    for k in K_LIST:
        row = []
        for m in METRICS:
            mat = confusion(pred[m][k])
            row.append(str(mat[(b"ham", b"spam")] + mat[(b"ham", b"phish")]))
            row.append(str(sum(mat[(c, b"ham")] for c in (b"spam", b"phish"))))
        p("| %d | %s |" % (k, " | ".join(row)))

    p("\n## 5. Письма, которые базовое расстояние классифицирует неверно, а Жаккар — верно (k = %d)\n" % k_file)
    shown = 0
    cands = []
    for qd in range(n):
        nb = nearest["basic"][qd][:k_file]
        nj = nearest["jaccard"][qd][:k_file]
        lb = vote(nb, label_of_line)
        lj = vote(nj, label_of_line)
        true = corpus.labels[qd]
        if lb != true and lj == true:
            short = sum(len(corpus.sets[idx_of_line[ln]]) for _, ln in nb) / len(nb)
            cands.append((short, qd, nb, nj, lb, lj))
    p("Всего таких писем: %d.\n" % len(cands))
    cands.sort()
    for short, qd, nb, nj, lb, lj in cands[:3]:
        p("**Строка %d, истинная метка %s, |A| = %d слов:** «%s»\n" % (
            corpus.lines[qd], s(corpus.labels[qd]), len(corpus.sets[qd]),
            s(corpus.texts[qd]).strip()))
        for name, neigh, lab in (("базовое", nb, lb), ("Жаккар", nj, lj)):
            p("- %s → **%s**; соседи (строка, метка, слов, расстояние): %s" % (
                name, s(lab), ", ".join(
                    "%d %s %d %s" % (ln, s(label_of_line[ln]), len(corpus.sets[idx_of_line[ln]]),
                                     ("%d" % d) if name == "базовое" else ("%.3f" % d))
                    for d, ln in neigh)))
        p("")
        shown += 1


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "personal.in")
