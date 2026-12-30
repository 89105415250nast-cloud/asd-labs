
import random

P61 = (1 << 61) - 1


def poly31_random_init(seed):
    """Очевидный вариант: случайное начальное значение h вместо 0.
    Атаку НЕ ломает: h = h0*31^L + poly31(s), а у ключей одной длины L
    добавка одинакова, значит равные хеши остаются равными."""
    h0 = random.Random(seed).getrandbits(32)

    def h(key):
        x = h0
        for b in key:
            x = (x * 31 + b) & 0xFFFFFFFF
        return x
    return h


def poly_random_base(seed):
    """Настоящая рандомизация: случайное основание B по модулю 2^61-1.
    Блоки "Aa" и "BB" равны только если 65*B+97 = 66*B+66, то есть B = 31,
    а B теперь секретное, поэтому коллизии ломаются."""
    base = random.Random(seed).randrange(256, P61 - 1)

    def h(key):
        x = 0
        for b in key:
            x = (x * base + b) % P61
        return x
    return h
