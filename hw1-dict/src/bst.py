


class _Node:
    __slots__ = ("k", "v", "l", "r")

    def __init__(self, k, v):
        self.k, self.v, self.l, self.r = k, v, None, None


class BST:
    def __init__(self):
        self._root = None
        self._n = 0

    def size(self):
        return self._n

    def __len__(self):
        return self._n

    def insert(self, key, value):
        if self._root is None:
            self._root = _Node(key, value)
            self._n = 1
            return True
        cur = self._root
        while True:
            if key < cur.k:
                if cur.l is None:
                    cur.l = _Node(key, value)
                    break
                cur = cur.l
            elif key > cur.k:
                if cur.r is None:
                    cur.r = _Node(key, value)
                    break
                cur = cur.r
            else:
                cur.v = value
                return False
        self._n += 1
        return True

    def find(self, key):
        cur = self._root
        while cur is not None:
            if key < cur.k:
                cur = cur.l
            elif key > cur.k:
                cur = cur.r
            else:
                return cur.v
        return None

    def erase(self, key):
        parent, cur = None, self._root
        while cur is not None and cur.k != key:
            parent = cur
            cur = cur.l if key < cur.k else cur.r
        if cur is None:
            return False
        if cur.l is not None and cur.r is not None:
            # два сына: заменяем содержимое на преемника (минимум правого
            # поддерева; у него нет левого сына) и удаляем преемника
            sp, s = cur, cur.r
            while s.l is not None:
                sp, s = s, s.l
            cur.k, cur.v = s.k, s.v
            parent, cur = sp, s
        child = cur.l if cur.l is not None else cur.r
        if parent is None:
            self._root = child
        elif parent.l is cur:
            parent.l = child
        else:
            parent.r = child
        self._n -= 1
        return True

    def items(self):
        out, stack, cur = [], [], self._root
        while stack or cur is not None:
            while cur is not None:
                stack.append(cur)
                cur = cur.l
            cur = stack.pop()
            out.append((cur.k, cur.v))
            cur = cur.r
        return out

    def height(self):
        if self._root is None:
            return 0
        h, level = 0, [self._root]
        while level:
            h += 1
            level = [c for n in level for c in (n.l, n.r) if c is not None]
        return h
