#!/usr/bin/env python3
"""Лаб. 4, повышенный уровень. Выбраны два пункта:
  1) явный стек: DFS без рекурсии (solution.dfs) совпадает с рекурсивным (solution.dfs_rec);
     оценка предельного размера лабиринта для обеих версий;
  2) A*: сравнение BFS, Дейкстры (на собственной куче) и A* с манхэттенской эвристикой.


"""
import os
import random
import subprocess
import sys
import time

import solution as S
from solution import WALL, FREE, START, EXIT, DR, DC


# ---------- двоичная куча (минимум); при желании замените на heap.py из работы 3 ----------
class MinHeap:
    def __init__(self):
        self.a = []

    def __len__(self):
        return len(self.a)

    def push(self, x):
        a = self.a
        a.append(x)
        i = len(a) - 1
        while i > 0:
            p = (i - 1) >> 1
            if a[p] <= a[i]:
                break
            a[p], a[i] = a[i], a[p]
            i = p

    def pop(self):
        a = self.a
        top = a[0]
        last = a.pop()
        if a:
            a[0] = last
            i, n = 0, len(a)
            while True:
                l = 2 * i + 1
                if l >= n:
                    break
                m = l + 1 if l + 1 < n and a[l + 1] < a[l] else l
                if a[i] <= a[m]:
                    break
                a[i], a[m] = a[m], a[i]
                i = m
        return top


def manhattan(r, c, e):
    return abs(r - e[0]) + abs(c - e[1])


def best_first(grid, order, s, e, cost, use_h):
    """Дейкстра (use_h=False) или A* (use_h=True) на куче.
    Просмотренной считается клетка, извлечённая из кучи (закрытая) — в момент извлечения
    её стоимость окончательна. Возвращает (ходы | None, число закрытых клеток, стоимость пути)."""
    h, w = len(grid), len(grid[0])
    INF = float('inf')
    dist = [[INF] * w for _ in range(h)]
    par = [[None] * w for _ in range(h)]
    closed = [[False] * w for _ in range(h)]
    dist[s[0]][s[1]] = 0
    heap = MinHeap()
    tie = 0                                   # счётчик порядка вставки: детерминированные ничьи
    heap.push((manhattan(*s, e) if use_h else 0, tie, s[0], s[1]))
    n = 0
    while len(heap):
        _, _, r, c = heap.pop()
        if closed[r][c]:
            continue                          # устаревшая запись (ленивое удаление)
        closed[r][c] = True
        n += 1
        if (r, c) == e:
            moves = []
            while (r, c) != s:
                pr, pc, d = par[r][c]
                moves.append(d)
                r, c = pr, pc
            moves.reverse()
            return moves, n, dist[e[0]][e[1]]
        for d in order:
            nr, nc = r + DR[d], c + DC[d]
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != WALL and not closed[nr][nc]:
                nd = dist[r][c] + cost[nr][nc]
                if nd < dist[nr][nc]:
                    dist[nr][nc] = nd
                    par[nr][nc] = (r, c, d)
                    tie += 1
                    heap.push((nd + (manhattan(nr, nc, e) if use_h else 0), tie, nr, nc))
    return None, n, None


def path_cost(moves, s, cost):
    r, c = s
    tot = 0
    for d in moves:
        r += DR[d]
        c += DC[d]
        tot += cost[r][c]
    return tot


def unit_costs(grid):
    return [[1] * len(grid[0]) for _ in grid]


def random_costs(grid, seed, maxc):
    rnd = random.Random(seed)
    return [[rnd.randint(1, maxc) for _ in row] for row in grid]


def read_costs(path):
    with open(path) as f:
        return [[int(x) for x in l.split()] for l in f if l.strip()]


# ---------- 1. стек == рекурсия ----------
def check_equal(trials=300):
    import itertools
    sys.setrecursionlimit(100000)
    rnd = random.Random(2)
    bad = total = 0
    for _ in range(trials):
        h, w = rnd.randint(3, 16), rnd.randint(3, 16)
        g = [[WALL if rnd.random() < .3 else FREE for _ in range(w)] for _ in range(h)]
        cells = [(r, c) for r in range(h) for c in range(w)]
        s, e = rnd.sample(cells, 2)
        g[s[0]][s[1]] = START
        g[e[0]][e[1]] = EXIT
        for o in map(''.join, itertools.permutations('UDLR')):
            a, ac, _ = S.dfs(g, o, s, e)
            b, bc = S.dfs_rec(g, o, s, e)
            total += 1
            bad += (a != b or ac != bc)
    print(f'сравнено {total} запусков (лабиринт x порядок), расхождений: {bad}')
    return bad


# ---------- предельный размер ----------
CHILD = r'''
import sys, time
sys.path.insert(0, %r)
import solution as S, gen
mode, n, lim = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
g = gen.snake(n, n)
s = e = None
for r, row in enumerate(g):
    for c, v in enumerate(row):
        if v == 10: s = (r, c)
        if v == 9: e = (r, c)
sys.setrecursionlimit(lim)
t = time.perf_counter()
if mode == 'rec':
    m, cnt = S.dfs_rec(g, 'LURD', s, e)
else:
    m, cnt, _ = S.dfs(g, 'LURD', s, e)
dt = time.perf_counter() - t
try:
    import resource
    mem = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
except ImportError:          # Windows: модуля resource нет
    mem = 'н/д'
print('OK', len(m), cnt, round(dt, 3), mem)
'''


def run_child(mode, n, lim, timeout=300):
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        p = subprocess.run([sys.executable, '-c', CHILD % here, mode, str(n), str(lim)],
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 'TIMEOUT'
    if p.returncode == 0 and p.stdout.startswith('OK'):
        return p.stdout.strip()
    err = (p.stderr.strip().splitlines() or ['crash rc=%d' % p.returncode])[-1]
    return 'FAIL: ' + err[:80]


def limits():
    print('змейка n x n ячеек: клеток ~2n^2, глубина DFS ~ числу клеток пути')
    print(f'{"версия":34s} {"n":>5s}  результат (путь, просм., сек, МБ)')
    for n in (10, 20, 22, 25, 50, 100, 500, 1000, 1500):
        print(f'{"рекурсия, лимит по умолчанию 1000":34s} {n:5d}  {run_child("rec", n, 1000)}')
    for n in (100, 500, 1000, 1500, 2000):
        print(f'{"рекурсия, лимит 10^9":34s} {n:5d}  {run_child("rec", n, 10**9)}')
    for n in (100, 500, 1000, 1500, 2000):
        print(f'{"явный стек":34s} {n:5d}  {run_child("stack", n, 1000)}')


def compare(path, costs_arg):
    order, grid, s, e = S.parse(path)
    if costs_arg and costs_arg[0] == '--costs':
        cost = read_costs(costs_arg[1])
    elif costs_arg and costs_arg[0] == '--random-costs':
        cost = random_costs(grid, int(costs_arg[1]), int(costs_arg[2]))
    else:
        cost = unit_costs(grid)
    bm, bc, _ = S.bfs(grid, order, s, e)
    dm, dn, dcost = best_first(grid, order, s, e, cost, False)
    am, an, acost = best_first(grid, order, s, e, cost, True)
    print(f'{"алгоритм":10s} {"ходов":>6s} {"стоимость":>10s} {"просмотрено":>12s}')
    print(f'{"BFS":10s} {len(bm):6d} {path_cost(bm, s, cost):10d} {bc:12d}')
    print(f'{"Дейкстра":10s} {len(dm):6d} {dcost:10d} {dn:12d}')
    print(f'{"A*":10s} {len(am):6d} {acost:10d} {an:12d}')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == 'equal':
        sys.exit(1 if check_equal() else 0)
    elif a[0] == 'limits':
        limits()
    elif a[0] == 'compare':
        compare(a[1], a[2:])
    else:
        sys.exit(__doc__)
