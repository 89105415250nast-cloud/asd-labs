#!/usr/bin/env python3
"""Замеры для лаб. 4. Запуск:  python3 bench.py [каталог_результатов]
 1) время DFS и BFS отдельно от чтения файла: 8 запусков, первый прогревочный,
    медиана / min / max по остальным 7; размеры 8..512 ячеек (поле (2n+1)^2 клеток)
 2) график t(N) и нормировка t/N
 3) худший случай по памяти: максимальная глубина стека DFS и длина очереди BFS
    на змейке, пустой комнате и случайном лабиринте
 4) пиковая память процесса на bench-лабиринтах (для оценки масштабирования)
Результаты: results.json, bench_time.png, bench_norm.png, bench_mem.png
"""
import json
import os
import statistics
import subprocess
import sys
import time
from collections import deque

import gen
import solution as S

OUT = sys.argv[1] if len(sys.argv) > 1 else 'results'
SIZES = [8, 16, 32, 64, 128, 256, 512]
ORDER = 'LURD'
REPS = 7


def bench_file(n):
    return os.path.join(OUT, 'bench', f'{n}x{n}.txt')


def make_bench():
    os.makedirs(os.path.join(OUT, 'bench'), exist_ok=True)
    for n in SIZES:
        if not os.path.exists(bench_file(n)):
            gen.write(bench_file(n), ORDER, gen.maze(n, n, 1000 + n, 0.05))


def timing():
    rows = []
    for n in SIZES:
        t0 = time.perf_counter()
        order, grid, s, e = S.parse(bench_file(n))
        t_read = time.perf_counter() - t0
        N = len(grid) * len(grid[0])
        res = {'n': n, 'N': N, 'read': t_read}
        for name, fn in (('dfs', S.dfs), ('bfs', S.bfs)):
            fn(grid, order, s, e)                       # прогрев
            ts = []
            for _ in range(REPS):
                t0 = time.perf_counter()
                m, cnt, _ = fn(grid, order, s, e)
                ts.append(time.perf_counter() - t0)
            res[name] = {'med': statistics.median(ts), 'min': min(ts), 'max': max(ts),
                         'len': len(m), 'seen': cnt}
        rows.append(res)
        print(f"n={n:4d} N={N:8d} read={t_read:.4f}s "
              f"DFS med={res['dfs']['med']:.5f} [{res['dfs']['min']:.5f};{res['dfs']['max']:.5f}] "
              f"BFS med={res['bfs']['med']:.5f} [{res['bfs']['min']:.5f};{res['bfs']['max']:.5f}]",
              flush=True)
    return rows


# ---------- инструментированные обходы ----------
def dfs_depth(grid, order, s, e):
    h, w = len(grid), len(grid[0])
    seen = [[False] * w for _ in range(h)]
    seen[s[0]][s[1]] = True
    stack = [(s[0], s[1], 0)]
    mx = 1
    while stack:
        r, c, i = stack[-1]
        if i == 4:
            stack.pop()
            continue
        stack[-1] = (r, c, i + 1)
        d = order[i]
        nr, nc = r + S.DR[d], c + S.DC[d]
        if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != S.WALL and not seen[nr][nc]:
            seen[nr][nc] = True
            if (nr, nc) == e:
                return mx + 1
            stack.append((nr, nc, 0))
            mx = max(mx, len(stack))
    return mx


def bfs_queue(grid, order, s, e):
    h, w = len(grid), len(grid[0])
    seen = [[False] * w for _ in range(h)]
    seen[s[0]][s[1]] = True
    q = deque([s])
    mx = 1
    while q:
        r, c = q.popleft()
        if (r, c) == e:
            break
        for d in order:
            nr, nc = r + S.DR[d], c + S.DC[d]
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != S.WALL and not seen[nr][nc]:
                seen[nr][nc] = True
                q.append((nr, nc))
        mx = max(mx, len(q))
    return mx


def find(grid):
    s = e = None
    for r, row in enumerate(grid):
        for c, v in enumerate(row):
            if v == S.START:
                s = (r, c)
            elif v == S.EXIT:
                e = (r, c)
    return s, e


def memory_shapes():
    rows = []
    for n in (8, 16, 32, 64, 128, 256):
        for name, g in (('snake', gen.snake(n, n)), ('room', gen.room(n, n)),
                        ('maze', gen.maze(n, n, 1000 + n, 0.05))):
            s, e = find(g)
            free = sum(v != S.WALL for row in g for v in row)
            rows.append({'shape': name, 'n': n, 'free': free,
                         'stack': dfs_depth(g, ORDER, s, e),
                         'queue': bfs_queue(g, ORDER, s, e)})
    for k in range(2, 8):
        g = gen.htree(k)
        s, e = find(g)
        free = sum(v != S.WALL for row in g for v in row)
        rows.append({'shape': 'htree', 'n': k, 'free': free,
                     'stack': dfs_depth(g, ORDER, s, e), 'queue': bfs_queue(g, ORDER, s, e)})
    for r in rows:
        print(f"{r['shape']:6s} n={r['n']:4d} свободных={r['free']:7d} "
              f"глубина DFS={r['stack']:7d} очередь BFS={r['queue']:6d}")
    return rows


CHILD = r'''
import sys
sys.path.insert(0, %r)
import solution as S
def hwm():
    for l in open('/proc/self/status'):
        if l.startswith('VmHWM'):
            return int(l.split()[1])
base = hwm()
order, g, s, e = S.parse(sys.argv[1])
after_read = hwm()
S.dfs(g, order, s, e)
after_dfs = hwm()
S.bfs(g, order, s, e)
after_bfs = hwm()
print(base, after_read, after_dfs, after_bfs)
'''


def peak_memory():
    here = os.path.dirname(os.path.abspath(__file__))
    rows = []
    for n in SIZES:
        p = subprocess.run([sys.executable, '-c', CHILD % here, bench_file(n)],
                           capture_output=True, text=True)
        b, r, d, f = map(int, p.stdout.split())
        N = (2 * n + 1) ** 2
        rows.append({'n': n, 'N': N, 'file_mb': os.path.getsize(bench_file(n)) / 2**20,
                     'base_mb': b / 1024, 'read_mb': r / 1024, 'dfs_mb': d / 1024,
                     'bfs_mb': f / 1024, 'bytes_per_cell': (f - b) * 1024 / N})
        print(f"n={n:4d} N={N:8d} файл={rows[-1]['file_mb']:.2f}МБ пик: после чтения={r/1024:.0f}МБ "
              f"после DFS={d/1024:.0f}МБ после BFS={f/1024:.0f}МБ ({rows[-1]['bytes_per_cell']:.0f} Б/клетку)")
    return rows


def plots(rows, mem):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    N = [r['N'] for r in rows]
    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=150)
    for key, col, lab in (('dfs', '#c0392b', 'DFS'), ('bfs', '#2c6fbb', 'BFS')):
        med = [r[key]['med'] for r in rows]
        lo = [r[key]['med'] - r[key]['min'] for r in rows]
        hi = [r[key]['max'] - r[key]['med'] for r in rows]
        ax.errorbar(N, med, yerr=[lo, hi], marker='o', color=col, label=lab, capsize=3)
    ax.plot(N, [rows[0]['dfs']['med'] * x / N[0] for x in N], '--', color='gray', label='линейный рост (эталон)')
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('число клеток поля N')
    ax.set_ylabel('время обхода, с (медиана, min–max)')
    ax.set_title('Время обходов от размера поля (log–log)')
    ax.grid(True, which='both', alpha=.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'bench_time.png'))
    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=150)
    for key, col, lab in (('dfs', '#c0392b', 'DFS'), ('bfs', '#2c6fbb', 'BFS')):
        ax.plot(N, [r[key]['med'] / r['N'] * 1e6 for r in rows], marker='o', color=col, label=lab)
    ax.set_xscale('log')
    ax.set_ylim(0, None)
    ax.set_xlabel('число клеток поля N')
    ax.set_ylabel('t(N)/N, мкс на клетку')
    ax.set_title('Нормировка t(N)/f(N), f(N)=N')
    ax.grid(True, alpha=.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'bench_norm.png'))
    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=150)
    for shape, col in (('snake', '#c0392b'), ('room', '#2c6fbb'), ('maze', '#2a9d5c'), ('htree', '#8e44ad')):
        pts = [r for r in mem if r['shape'] == shape]
        ax.plot([p['free'] for p in pts], [p['stack'] for p in pts], '-o', color=col, label=f'{shape}: стек DFS')
        ax.plot([p['free'] for p in pts], [p['queue'] for p in pts], '--s', color=col, label=f'{shape}: очередь BFS')
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('число свободных клеток')
    ax.set_ylabel('максимум структуры, элементов')
    ax.set_title('Глубина стека DFS и длина очереди BFS')
    ax.grid(True, which='both', alpha=.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'bench_mem.png'))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    make_bench()
    print('== время ==')
    rows = timing()
    print('== худший случай по памяти ==')
    mem = memory_shapes()
    print('== пиковая память процесса ==')
    pm = peak_memory()
    plots(rows, mem)
    with open(os.path.join(OUT, 'results.json'), 'w') as f:
        json.dump({'timing': rows, 'shapes': mem, 'peak': pm}, f, ensure_ascii=False, indent=1)
