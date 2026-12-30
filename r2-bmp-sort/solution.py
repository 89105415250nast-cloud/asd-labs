
import struct
import sys
import time

class Fail(Exception):
    def __init__(self, code, msg):
        Exception.__init__(self, msg)
        self.code = code
        self.msg = msg

def read_file(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        raise Fail(1, "не удалось открыть файл: " + path)
#просто информация о пикселях
def parse_bmp(b):
    if len(b) == 0:
        raise Fail(1, "BMP-файл пуст")
    if b[:2] != b"BM":
        raise Fail(1, "это не BMP: невер ная сигнатура (ожидалось 'BM')")
    if len(b) < 54: #заголовок
        raise Fail(1, "BMP усечён: файл короче заголовков")
    off = struct.unpack_from("<I", b, 10)[0]
    bisize = struct.unpack_from("<I", b, 14)[0]
    if bisize < 40 or 14 + bisize > len(b):
        raise Fail(1, "BMP усечён или неподдерживаемый заголовок: biSize=%d" % bisize)
    w, h = struct.unpack_from("<ii", b, 18)
    bpp = struct.unpack_from("<H", b, 28)[0]
    comp = struct.unpack_from("<I", b, 30)[0]
    if bpp != 24:
        raise Fail(1, "неподдерживаемая глубина цвета: biBitCount=%d (нужно 24)" % bpp)
    if comp != 0:
        raise Fail(1, "неподдерживаемое сжатие: biCompression=%d (нужно 0)" % comp)
    if w <= 0 or h == 0:
        raise Fail(1, "некорректные размеры изображения: %dx%d" % (w, h))
    h = abs(h)
    stride = ((w * 3 + 3) // 4) * 4 # каждая строка должна быть кратна 4 байтам, иначе пустые байты, здесь мы их пропускаем
    if off < 14 + bisize or off > len(b):
        raise Fail(1, "некорректное bfOffBits=%d" % off)
    if h > (len(b) - off) // stride:
        raise Fail(1, "BMP усечён: пиксельных данных меньше, чем нужно")
    return off, w, h, stride

def parse_keys(raw):
    if raw.startswith(b"\xef\xbb\xbf"): # убираем невидимый символ
        raw = raw[3:]
    try:
        tokens = raw.decode("ascii").split()
    except UnicodeDecodeError:
        raise Fail(1, "файл ключей: недопустимые символы")
    if not tokens:
        raise Fail(1, "файл ключей пуст")
    try:
        vals = [int(t) for t in tokens]
    except ValueError:
        raise Fail(1, "файл ключей: найдено нечисловое значение")
    if vals[0] < 0 or len(vals) - 1 != vals[0]: # проверка реального числа ключей и заявленного
        raise Fail(1, "файл ключей повреждён: N=%d, а значений %d" % (vals[0], len(vals) - 1))
    return vals[1:]

def binary_insertion_sort(k, p):
    # сортировка , деление пополам и сравнение, потом рассматриваем половину и тд
    n = len(k)
    for i in range(1, n):
        cur = k[i]
        lo = 0
        hi = i
        while lo < hi:
            mid = (lo + hi) // 2
            if k[mid] <= cur: # равные ключи не меняют порядок относительно друг друга
                lo = mid + 1
            else:
                hi = mid
        if lo != i:
            k.insert(lo, k.pop(i))
            p.insert(lo, p.pop(i))

def run(argv): #запуск
    a = {}
    i = 0
    while i < len(argv):
        if argv[i] in ("--bmp", "--keys", "--out", "--bench") and i + 1 < len(argv):
            a[argv[i]] = argv[i + 1]
            i += 2
        else:
            raise Fail(2, "неверный параметр: " + argv[i])
    if "--bmp" not in a or "--keys" not in a or "--out" not in a:
        raise Fail(2, "использование: restore.py --bmp F.bmp --keys K.txt --out OUT.bmp [--bench R]")
    reps = 1
    if "--bench" in a:
        if not a["--bench"].isdigit() or int(a["--bench"]) < 1:
            raise Fail(2, "--bench требует целое число >= 1")
        reps = int(a["--bench"])

    t0 = time.perf_counter()
    data = read_file(a["--bmp"])
    off, w, h, stride = parse_bmp(data)
    pix = []
    for r in range(h):
        row = data[off + r * stride: off + r * stride + 3 * w]
        pix.extend([row[j:j + 3] for j in range(0, 3 * w, 3)])
    key = parse_keys(read_file(a["--keys"]))
    read_ms = (time.perf_counter() - t0) * 1000
    if len(key) != w * h:
        raise Fail(1, "число ключей (%d) не совпадает с числом пикселей (%d)" % (len(key), w * h))

    # замеры
    times = []
    times_lib = []
    result = None
    result_lib = None

    for r in range(reps):
        k = key[:]
        p = pix[:]
        t = time.perf_counter()
        binary_insertion_sort(k, p)
        times.append((time.perf_counter() - t) * 1000)
        if r == 0:
            result = p

        # библиотекой
        t_lib = time.perf_counter()
        indices = list(range(len(key)))
        indices.sort(key=key.__getitem__)
        sorted_pix_lib = [pix[i] for i in indices]
        times_lib.append((time.perf_counter() - t_lib) * 1000)
        if r == 0:
            result_lib = sorted_pix_lib

    # Проверка, что результаты совпали
    if result != result_lib:
        raise Fail(1, "Результаты вашей и библиотечной сортировки не совпали!")

    times.sort()
    times_lib.sort()
    m = len(times)
    med = times[m // 2] if m % 2 else (times[m // 2 - 1] + times[m // 2]) / 2
    med_lib = times_lib[m // 2] if m % 2 else (times_lib[m // 2 - 1] + times_lib[m // 2]) / 2
    

    t = time.perf_counter()
    out = bytearray(data)
    for r in range(h):
        out[off + r * stride: off + r * stride + 3 * w] = b"".join(result[r * w:(r + 1) * w])
    try:
        with open(a["--out"], "wb") as f:
            f.write(out)
    except OSError:
        raise Fail(1, "не удалось записать файл: " + a["--out"])
    write_ms = (time.perf_counter() - t) * 1000

    print("n=%d (%dx%d)" % (w * h, w, h))
    print("read_ms=%.3f" % read_ms)
    
    if reps > 1 or "--bench" in a:
        print("your_sort_ms_median=%.3f min=%.3f max=%.3f" % (med, times[0], times[-1]))
        print("lib_sort_ms_median =%.3f min=%.3f max=%.3f" % (med_lib, times_lib[0], times_lib[-1]))
        print("speedup = %.2f раз" % (med / med_lib))
    else:
        print("your_sort_ms = %.3f" % med)
        print("lib_sort_ms  = %.3f" % med_lib)
        print("speedup = %.2f раз" % (med / med_lib))

    print("write_ms=%.3f" % write_ms)
    return 0

def main():
    try:
        return run(sys.argv[1:])
    except Fail as f:
        sys.stderr.write("restore: ошибка: %s\n" % f.msg)
        return f.code
    except MemoryError:
        sys.stderr.write("restore: ошибка: не хватает памяти\n")
        return 1
    except Exception as e:
        sys.stderr.write("restore: ошибка: %s\n" % e)
        return 1

if __name__ == "__main__":
    sys.exit(main())