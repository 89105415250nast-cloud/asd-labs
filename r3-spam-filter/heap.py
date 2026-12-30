


class BinaryHeap:
    def __init__(self, less=None, items=None):
        self._less = less if less is not None else (lambda a, b: a < b)
        self._a = list(items) if items is not None else []
        for i in range(len(self._a) // 2 - 1, -1, -1):
            self._sift_down(i)

    def __len__(self):
        return len(self._a)

    def peek(self):
        return self._a[0]

    def push(self, x):
        a = self._a
        a.append(x)
        self._sift_up(len(a) - 1)

    def pop(self):
        a = self._a
        top = a[0]
        last = a.pop()
        if a:
            a[0] = last
            self._sift_down(0)
        return top

    def replace_top(self, x):
        """Заменить вершину и просеять вниз (без лишнего pop+push)."""
        top = self._a[0]
        self._a[0] = x
        self._sift_down(0)
        return top

    def _sift_up(self, i):
        a, less = self._a, self._less
        x = a[i]
        while i > 0:
            p = (i - 1) >> 1
            if less(x, a[p]):
                a[i] = a[p]
                i = p
            else:
                break
        a[i] = x

    def _sift_down(self, i):
        a, less = self._a, self._less
        n = len(a)
        x = a[i]
        while True:
            c = 2 * i + 1
            if c >= n:
                break
            if c + 1 < n and less(a[c + 1], a[c]):
                c += 1
            if less(a[c], x):
                a[i] = a[c]
                i = c
            else:
                break
        a[i] = x


def _greater(a, b):
    return a > b


def k_smallest_heap(cands, k):
    """k наименьших за O(n log k): max-куча из k лучших, вершина — худший из лучших."""
    if k <= 0:
        return []
    it = iter(cands)
    first = []
    for x in it:
        first.append(x)
        if len(first) == k:
            break
    h = BinaryHeap(less=_greater, items=first)
    if len(h) == k:
        for x in it:
            if x < h.peek():
                h.replace_top(x)
    out = [h.pop() for _ in range(len(h))]  # по убыванию
    out.reverse()
    return out


def heap_sort(items):
    """Сортировка по возрастанию собственной кучей (для упорядочивания k найденных)."""
    h = BinaryHeap(items=items)
    return [h.pop() for _ in range(len(h))]
