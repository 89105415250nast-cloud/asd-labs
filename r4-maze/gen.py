#!/usr/bin/env python3
"""Генератор лабиринтов для лаб. 4.
  python3 gen.py maze W H SEED LOOPS ORDER out.txt   # идеальный лабиринт W x H ячеек + петли
  python3 gen.py snake W H ORDER out.txt              # один длинный коридор (худший случай для стека DFS)
  python3 gen.py room  W H ORDER out.txt              # пустая комната (широкий фронт BFS ~ 2n)
  python3 gen.py htree K ORDER out.txt                # Н-дерево: 4^K листьев на одном расстоянии (худший случай очереди BFS)
Размер поля в клетках: (2H+1) строк x (2W+1) столбцов (как у personal.in 57x31 при 28x15 ячеек).
Коды: 4 стена, 2 проход, 10 старт, 9 выход.
"""
import random
import sys

WALL, FREE, START, EXIT = 4, 2, 10, 9


def write(path, order, g):
    with open(path, 'w') as f:
        f.write('ORDER ' + order + '\n')
        for row in g:
            f.write(' '.join(map(str, row)) + '\n')


def maze(w, h, seed, loops):
    rnd = random.Random(seed)
    H, W = 2 * h + 1, 2 * w + 1
    g = [[WALL] * W for _ in range(H)]
    seen = [[False] * w for _ in range(h)]
    seen[0][0] = True
    g[1][1] = FREE
    stack = [(0, 0)]
    while stack:                                  # recursive backtracker без рекурсии
        r, c = stack[-1]
        nb = [(r + dr, c + dc) for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
              if 0 <= r + dr < h and 0 <= c + dc < w and not seen[r + dr][c + dc]]
        if not nb:
            stack.pop()
            continue
        nr, nc = rnd.choice(nb)
        seen[nr][nc] = True
        g[2 * nr + 1][2 * nc + 1] = FREE
        g[r + nr + 1][c + nc + 1] = FREE          # стена между ячейками
        stack.append((nr, nc))
    # петли: убираем долю loops от оставшихся внутренних стен между ячейками
    walls = [(2 * r + 1, 2 * c + 2) for r in range(h) for c in range(w - 1)] + \
            [(2 * r + 2, 2 * c + 1) for r in range(h - 1) for c in range(w)]
    walls = [p for p in walls if g[p[0]][p[1]] == WALL]
    for r, c in rnd.sample(walls, int(round(loops * len(walls)))):
        g[r][c] = FREE
    g[1][1] = START
    g[H - 2][W - 2] = EXIT
    return g


def snake(w, h):
    H, W = 2 * h + 1, 2 * w + 1
    g = [[WALL] * W for _ in range(H)]
    for r in range(1, H, 2):
        for c in range(1, W - 1):
            g[r][c] = FREE
    for k, r in enumerate(range(2, H - 1, 2)):
        g[r][W - 2 if k % 2 == 0 else 1] = FREE
    g[1][1] = START
    # выход — конец коридора
    last = H - 2
    g[last][W - 2 if (h - 1) % 2 == 0 else 1] = EXIT
    return g


def room(w, h):
    H, W = 2 * h + 1, 2 * w + 1
    g = [[WALL] * W for _ in range(H)]
    for r in range(1, H - 1):
        for c in range(1, W - 1):
            g[r][c] = FREE
    g[1][1] = START
    g[H - 2][W - 2] = EXIT
    return g


def htree(k):
    """Н-дерево: корень в центре, 4**k листьев на одинаковом расстоянии от старта.
    Самая широкая волна BFS: в момент достижения листьев в очереди ~ вся «крона»."""
    E = 2 ** (k + 1) - 2
    side = 2 * E + 3
    g = [[WALL] * side for _ in range(side)]
    cc = E + 1

    def draw(r, c, a):
        for x in range(c - a, c + a + 1):
            g[r][x] = FREE
        for y in range(r - a, r + a + 1):
            g[y][c - a] = FREE
            g[y][c + a] = FREE
        if a > 2:
            for dr in (-a, a):
                for dc in (-a, a):
                    draw(r + dr, c + dc, a // 2)

    draw(cc, cc, 2 ** k)
    g[cc][cc] = START
    g[1][1] = EXIT
    return g


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'maze':
        w, h, seed, loops, order, out = int(a[1]), int(a[2]), int(a[3]), float(a[4]), a[5], a[6]
        write(out, order, maze(w, h, seed, loops))
    elif a[0] == 'snake':
        write(a[4], a[3], snake(int(a[1]), int(a[2])))
    elif a[0] == 'room':
        write(a[4], a[3], room(int(a[1]), int(a[2])))
    elif a[0] == 'htree':
        write(a[3], a[2], htree(int(a[1])))
    else:
        sys.exit(__doc__)
