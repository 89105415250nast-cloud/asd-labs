


class _Node:
    __slots__ = ("k", "v", "l", "r", "p", "red")

    def __init__(self, k=None, v=None):
        self.k, self.v, self.red = k, v, False
        self.l = self.r = self.p = None


class RBTree:
    def __init__(self):
        nil = _Node()
        nil.l = nil.r = nil.p = nil
        self.nil = nil
        self._root = nil
        self._n = 0

    def size(self):
        return self._n

    def __len__(self):
        return self._n

    #  повороты 
    def _rotl(self, x):
        nil, y = self.nil, x.r
        x.r = y.l
        if y.l is not nil:
            y.l.p = x
        y.p = x.p
        if x.p is nil:
            self._root = y
        elif x is x.p.l:
            x.p.l = y
        else:
            x.p.r = y
        y.l = x
        x.p = y

    def _rotr(self, x):
        nil, y = self.nil, x.l
        x.l = y.r
        if y.r is not nil:
            y.r.p = x
        y.p = x.p
        if x.p is nil:
            self._root = y
        elif x is x.p.r:
            x.p.r = y
        else:
            x.p.l = y
        y.r = x
        x.p = y

    #  поиск 
    def _lookup(self, key):
        nil, cur = self.nil, self._root
        while cur is not nil:
            if key < cur.k:
                cur = cur.l
            elif key > cur.k:
                cur = cur.r
            else:
                return cur
        return nil

    def find(self, key):
        n = self._lookup(key)
        return None if n is self.nil else n.v

    #  вставка 
    def insert(self, key, value):
        nil = self.nil
        par, cur = nil, self._root
        while cur is not nil:
            par = cur
            if key < cur.k:
                cur = cur.l
            elif key > cur.k:
                cur = cur.r
            else:
                cur.v = value
                return False
        z = _Node(key, value)
        z.l = z.r = nil
        z.p = par
        z.red = True
        if par is nil:
            self._root = z
        elif key < par.k:
            par.l = z
        else:
            par.r = z
        self._n += 1
        self._insert_fix(z)
        return True

    def _insert_fix(self, z):
        while z.p.red:
            gp = z.p.p
            if z.p is gp.l:
                u = gp.r
                if u.red:                      # случай 1: перекраска
                    z.p.red = u.red = False
                    gp.red = True
                    z = gp
                else:
                    if z is z.p.r:             # случай 2 -> 3
                        z = z.p
                        self._rotl(z)
                    z.p.red = False            # случай 3
                    gp.red = True
                    self._rotr(gp)
            else:
                u = gp.l
                if u.red:
                    z.p.red = u.red = False
                    gp.red = True
                    z = gp
                else:
                    if z is z.p.l:
                        z = z.p
                        self._rotr(z)
                    z.p.red = False
                    gp.red = True
                    self._rotl(gp)
        self._root.red = False

    #  удаление 
    def _transplant(self, u, v):
        if u.p is self.nil:
            self._root = v
        elif u is u.p.l:
            u.p.l = v
        else:
            u.p.r = v
        v.p = u.p            # допустимо и для v is nil: нужен в _delete_fix

    def erase(self, key):
        nil = self.nil
        z = self._lookup(key)
        if z is nil:
            return False
        y, y_red = z, z.red
        if z.l is nil:
            x = z.r
            self._transplant(z, z.r)
        elif z.r is nil:
            x = z.l
            self._transplant(z, z.l)
        else:
            y = z.r
            while y.l is not nil:
                y = y.l
            y_red = y.red
            x = y.r
            if y.p is z:
                x.p = y
            else:
                self._transplant(y, y.r)
                y.r = z.r
                y.r.p = y
            self._transplant(z, y)
            y.l = z.l
            y.l.p = y
            y.red = z.red
        self._n -= 1
        if not y_red:
            self._delete_fix(x)
        nil.p = nil          # сентинел не должен хранить мусорный parent
        return True

    def _delete_fix(self, x):
        while x is not self._root and not x.red:
            if x is x.p.l:
                w = x.p.r
                if w.red:                                  # случай 1
                    w.red = False
                    x.p.red = True
                    self._rotl(x.p)
                    w = x.p.r
                if not w.l.red and not w.r.red:            # случай 2
                    w.red = True
                    x = x.p
                else:
                    if not w.r.red:                        # случай 3
                        w.l.red = False
                        w.red = True
                        self._rotr(w)
                        w = x.p.r
                    w.red = x.p.red                        # случай 4
                    x.p.red = False
                    w.r.red = False
                    self._rotl(x.p)
                    x = self._root
            else:
                w = x.p.l
                if w.red:
                    w.red = False
                    x.p.red = True
                    self._rotr(x.p)
                    w = x.p.l
                if not w.l.red and not w.r.red:
                    w.red = True
                    x = x.p
                else:
                    if not w.l.red:
                        w.r.red = False
                        w.red = True
                        self._rotl(w)
                        w = x.p.l
                    w.red = x.p.red
                    x.p.red = False
                    w.l.red = False
                    self._rotr(x.p)
                    x = self._root
        x.red = False

    #  обход и проверка 
    def items(self):
        nil, out, stack, cur = self.nil, [], [], self._root
        while stack or cur is not nil:
            while cur is not nil:
                stack.append(cur)
                cur = cur.l
            cur = stack.pop()
            out.append((cur.k, cur.v))
            cur = cur.r
        return out

    def height(self):
        nil = self.nil
        if self._root is nil:
            return 0
        h, level = 0, [self._root]
        while level:
            h += 1
            level = [c for n in level for c in (n.l, n.r) if c is not nil]
        return h

    def check(self):
        """Проверка инвариантов (для тестов). Бросает AssertionError."""
        nil = self.nil
        assert not nil.red
        if self._root is nil:
            assert self._n == 0
            return
        assert not self._root.red and self._root.p is nil
        # (узел, нижняя граница, верхняя граница) -> чёрная высота снизу
        bh, count = {}, 0
        stack = [(self._root, False)]
        while stack:
            n, done = stack.pop()
            if n is nil:
                bh[id(n)] = 1
                continue
            if not done:
                stack.append((n, True))
                for c in (n.l, n.r):
                    assert c is nil or c.p is n
                    stack.append((c, False))
            else:
                count += 1
                if n.red:
                    assert not n.l.red and not n.r.red
                assert bh[id(n.l)] == bh[id(n.r)]
                bh[id(n)] = bh[id(n.l)] + (0 if n.red else 1)
        assert count == self._n
        keys = [k for k, _ in self.items()]
        assert all(a < b for a, b in zip(keys, keys[1:]))
