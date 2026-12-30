
import re
import sys
import time
from collections import deque

WALL, FREE, START, EXIT = 4, 2, 10, 9
DR = {'U': -1, 'D': 1, 'L': 0, 'R': 0}
DC = {'U': 0, 'D': 0, 'L': -1, 'R': 1}


class ParseError(ValueError):
    
    def __init__(self, line, code):
        super().__init__(f'ERROR {line} {code}')
        self.line, self.code = line, code


_SPLIT = re.compile(r'[ \t\r\v\f]+')
_CODES = {'4': WALL, '2': FREE, '10': START, '9': EXIT}


def parse(path):
    
    try:
        with open(path, 'rb') as f:
            raw = f.read()
    except OSError:
        raise ParseError(1, 'bad_header')
    text = raw.decode('utf-8', errors='replace')
    lines = text.split('\n')
    if text.endswith('\n') or text == '':
        lines.pop()
    nlines = len(lines)                       # число строк файла
    header = None
    grid, width = [], None
    start = exit_ = None
    for i, line in enumerate(lines, 1):
        toks = [t for t in _SPLIT.split(line) if t]
        if not toks:
            continue
        if header is None:                    # первая непустая строка
            if len(toks) != 2 or toks[0] != 'ORDER' or sorted(toks[1]) != list('DLRU'):
                raise ParseError(i, 'bad_header')
            header = toks[1]
            continue
        if width is None:
            width = len(toks)
        elif len(toks) != width:
            raise ParseError(i, 'bad_row')
        row = []
        r = len(grid)
        for c, t in enumerate(toks):
            v = _CODES.get(t)
            if v is None:
                raise ParseError(i, 'bad_row')
            if v == START:
                if start is not None:
                    raise ParseError(i, 'bad_markers')
                start = (r, c)
            elif v == EXIT:
                if exit_ is not None:
                    raise ParseError(i, 'bad_markers')
                exit_ = (r, c)
            row.append(v)
        grid.append(row)
    if header is None:
        raise ParseError(nlines + 1, 'bad_header')
    if start is None or exit_ is None:
        raise ParseError(nlines + 1, 'bad_markers')
    return header, grid, start, exit_


def dfs(grid, order, s, e):
    """Итеративный DFS с явным стеком (индекс следующего соседа на клетку);
    порядок посещения совпадает с рекурсивным. Клетка 'просмотрена' при входе."""
    h, w = len(grid), len(grid[0])
    seen = [[False] * w for _ in range(h)]
    seen[s[0]][s[1]] = True
    cnt = 1
    stack = [(s[0], s[1], 0)]
    moves = []
    if s == e:
        return [], cnt, seen
    while stack:
        r, c, i = stack[-1]
        if i == 4:
            stack.pop()
            if moves:
                moves.pop()
            continue
        stack[-1] = (r, c, i + 1)
        d = order[i]
        nr, nc = r + DR[d], c + DC[d]
        if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != WALL and not seen[nr][nc]:
            seen[nr][nc] = True
            cnt += 1
            moves.append(d)
            if (nr, nc) == e:
                return moves, cnt, seen
            stack.append((nr, nc, 0))
    return None, cnt, seen


def dfs_rec(grid, order, s, e):
    """Рекурсивный DFS (эталон для сверки с версией на явном стеке).
    Лимит рекурсии вызывающий задаёт сам: sys.setrecursionlimit(...)."""
    h, w = len(grid), len(grid[0])
    seen = [[False] * w for _ in range(h)]
    cnt = [0]
    path = []

    def go(r, c):
        seen[r][c] = True
        cnt[0] += 1
        if (r, c) == e:
            return True
        for d in order:
            nr, nc = r + DR[d], c + DC[d]
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != WALL and not seen[nr][nc]:
                path.append(d)
                if go(nr, nc):
                    return True
                path.pop()
        return False

    ok = go(*s)
    return (path if ok else None), cnt[0]


def bfs(grid, order, s, e):
    
    h, w = len(grid), len(grid[0])
    par = [[None] * w for _ in range(h)]
    seen = [[False] * w for _ in range(h)]
    seen[s[0]][s[1]] = True
    cnt = 0
    q = deque([s])
    found = False
    while q:
        r, c = q.popleft()
        cnt += 1
        if (r, c) == e:
            found = True
            break
        for d in order:
            nr, nc = r + DR[d], c + DC[d]
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != WALL and not seen[nr][nc]:
                seen[nr][nc] = True
                par[nr][nc] = (r, c, d)
                q.append((nr, nc))
    if not found:
        return None, cnt, seen
    moves = []
    r, c = e
    while (r, c) != s:
        pr, pc, d = par[r][c]
        moves.append(d)
        r, c = pr, pc
    moves.reverse()
    return moves, cnt, seen


def fmt(name, moves, cnt):
    if moves is None:
        return f'{name} NO {cnt}'
    return f'{name} {len(moves)} {cnt} {"".join(moves)}'.rstrip()


# ---------- рисование BMP (24 бит, без библиотек) ----------
def draw_bmp(path, grid, s, e, dpath, bpath, cell=12):
    h, w = len(grid), len(grid[0])
    img = [[(255, 255, 255)] * (w * cell) for _ in range(h * cell)]

    def fill(r, c, col, pad=0):
        for y in range(r * cell + pad, (r + 1) * cell - pad):
            for x in range(c * cell + pad, (c + 1) * cell - pad):
                img[y][x] = col

    for r in range(h):
        for c in range(w):
            if grid[r][c] == WALL:
                fill(r, c, (30, 30, 30))

    def trace(moves, col, pad):
        if not moves:
            return
        r, c = s
        fill(r, c, col, pad)
        for d in moves:
            r += DR[d]
            c += DC[d]
            fill(r, c, col, pad)

    trace(bpath, (60, 120, 255), 2)   # BFS — синий
    trace(dpath, (230, 50, 50), 4)    # DFS — красный (поверх, поуже)
    fill(*s, (0, 170, 0))
    fill(*e, (255, 170, 0))
    W, H = w * cell, h * cell
    pad = (4 - (W * 3) % 4) % 4
    data = bytearray()
    for y in range(H - 1, -1, -1):
        for x in range(W):
            b, g, r_ = img[y][x][2], img[y][x][1], img[y][x][0]
            data += bytes((b, g, r_))
        data += b'\0' * pad
    hdr = b'BM' + (54 + len(data)).to_bytes(4, 'little') + b'\0\0\0\0' + (54).to_bytes(4, 'little')
    dib = ((40).to_bytes(4, 'little') + W.to_bytes(4, 'little') + H.to_bytes(4, 'little') +
           (1).to_bytes(2, 'little') + (24).to_bytes(2, 'little') + b'\0' * 24)
    with open(path, 'wb') as f:
        f.write(hdr + dib + data)


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('--')]
    draw = None
    if '--draw' in argv:
        i = argv.index('--draw')
        draw = argv[i + 1] if i + 1 < len(argv) else 'maze.bmp'
        args = [a for a in args if a != draw]
    bench = '--bench' in argv
    if len(args) != 2:
        print('usage: solution лабиринт.txt ответ.txt [--draw out.bmp] [--bench]', file=sys.stderr)
        return 2
    try:
        order, grid, s, e = parse(args[0])
    except ParseError as ex:
        with open(args[1], 'w') as f:
            f.write(f'ERROR {ex.line} {ex.code}\n')
        return 0
    t0 = time.perf_counter()
    dm, dc, _ = dfs(grid, order, s, e)
    t1 = time.perf_counter()
    bm, bc, _ = bfs(grid, order, s, e)
    t2 = time.perf_counter()
    with open(args[1], 'w') as f:
        f.write(fmt('DFS', dm, dc) + '\n' + fmt('BFS', bm, bc) + '\n')
    if bench:
        n = len(grid) * len(grid[0])
        print(f'cells={n} dfs={t1 - t0:.6f}s bfs={t2 - t1:.6f}s')
    if draw:
        draw_bmp(draw, grid, s, e, dm, bm)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
