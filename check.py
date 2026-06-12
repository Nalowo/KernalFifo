#!/usr/bin/env python3
"""
test_kernel_fifo.py — тест модуля kernel_fifo.ko через module_param_cb.

Проверяет /sys/module/kernel_fifo/parameters/: enqueue, dequeue, peek, size,
available, is_empty, is_full, clear; FIFO-порядок; инвариант size+available;
заполнение до полноты; граничные случаи (пустая/полная очередь).

Учитывает, что kfifo округляет ёмкость вверх до степени двойки, поэтому
реальная вместимость определяется динамически (а не равна max_size).

Запуск (нужен root — пишем в параметры):
    sudo ./test_kernel_fifo.py                                  # уже загружен
    sudo ./test_kernel_fifo.py --ko ./kernel_fifo.ko --max-size 100
    sudo ./test_kernel_fifo.py --ko ./kernel_fifo.ko --keep --dmesg

Код возврата: 0 — все тесты прошли, 1 — есть провалы.
"""

import argparse
import os
import subprocess
import sys

PARAMS = "/sys/module/kernel_fifo/parameters"

# ---- вывод -----------------------------------------------------------------

class C:
    G = "\033[32m"; R = "\033[31m"; Y = "\033[33m"; B = "\033[34m"; X = "\033[0m"

def _c(color, s):
    return s if not sys.stdout.isatty() else f"{color}{s}{C.X}"

# ---- доступ к параметрам ---------------------------------------------------

def param(name):
    return os.path.join(PARAMS, name)

def read(name):
    with open(param(name), "r") as f:
        return f.read().strip()

def write(name, value):
    """Записать в параметр. Возбуждает OSError, если ядро вернуло ошибку
    (например -ENOSPC при enqueue в полную очередь)."""
    with open(param(name), "w") as f:
        f.write(str(value))

def try_write(name, value):
    """Записать, вернув (ok, errno). Для проверки enqueue в полную очередь."""
    try:
        write(name, value)
        return True, None
    except OSError as e:
        return False, e.errno

def read_int_or_err(name):
    raw = read(name)
    try:
        return int(raw), None
    except ValueError:
        return None, raw

# ---- движок тестов ---------------------------------------------------------

class Runner:
    def __init__(self):
        self.passed = 0
        self.failed = 0

    def check(self, name, cond, detail=""):
        if cond:
            self.passed += 1
            print(f"  {_c(C.G, 'PASS')}  {name}")
        else:
            self.failed += 1
            print(f"  {_c(C.R, 'FAIL')}  {name}" + (f"  ({detail})" if detail else ""))

    def section(self, title):
        print(_c(C.B, f"\n[{title}]"))

    def summary(self):
        total = self.passed + self.failed
        print(_c(C.B, "\n" + "=" * 48))
        status = _c(C.G, "ALL PASSED") if self.failed == 0 else _c(C.R, "FAILURES")
        print(f"  {status}: {self.passed}/{total} прошли, {self.failed} провалов")
        return self.failed == 0

# ---- помощники -------------------------------------------------------------

def reset():
    write("clear", 1)

def capacity():
    """Ёмкость в элементах = available при пустой очереди."""
    reset()
    return int(read("available"))

# ---- тесты -----------------------------------------------------------------

def test_initial_empty(r):
    r.section("Начальное состояние (после clear)")
    reset()
    r.check("size == 0", read("size") == "0", f"got {read('size')!r}")
    r.check("is_empty == 1", read("is_empty") == "1", f"got {read('is_empty')!r}")
    r.check("is_full == 0", read("is_full") == "0", f"got {read('is_full')!r}")
    val, _ = read_int_or_err("dequeue")
    r.check("dequeue на пустой → не число", val is None, f"got {val!r}")
    val, _ = read_int_or_err("peek")
    r.check("peek на пустой → не число", val is None, f"got {val!r}")

def test_enqueue_size_peek(r):
    r.section("enqueue / size / peek")
    reset()
    for v in (10, 20, 30):
        write("enqueue", v)
    r.check("size == 3", read("size") == "3", f"got {read('size')!r}")
    r.check("is_empty == 0", read("is_empty") == "0", f"got {read('is_empty')!r}")

    val, err = read_int_or_err("peek")
    # FIFO: голова — ПЕРВЫЙ добавленный (10), а не последний
    r.check("peek возвращает голову (10, FIFO)", val == 10, f"got {val!r} / {err!r}")
    r.check("peek не меняет size (== 3)", read("size") == "3", f"got {read('size')!r}")

def test_fifo_order(r):
    r.section("FIFO-порядок (dequeue в порядке добавления)")
    reset()
    seq = [1, 2, 3, 4, 5]
    for v in seq:
        write("enqueue", v)

    out = []
    for _ in seq:
        val, err = read_int_or_err("dequeue")
        if val is None:
            r.check("dequeue вернул число", False, f"err {err!r}")
            return
        out.append(val)

    r.check("порядок dequeue == порядку enqueue", out == seq,
            f"enqueued {seq}, dequeued {out}")
    r.check("после слива size == 0", read("size") == "0", f"got {read('size')!r}")
    r.check("после слива is_empty == 1", read("is_empty") == "1", f"got {read('is_empty')!r}")

def test_size_available_invariant(r, cap):
    r.section("Инвариант size + available == ёмкость")
    reset()
    ok = True
    for i in range(1, min(cap, 10) + 1):
        write("enqueue", i)
        s = int(read("size"))
        a = int(read("available"))
        if s != i or s + a != cap:
            ok = False
            r.check("size+available держит ёмкость", False,
                    f"после {i} enqueue: size={s} avail={a} cap={cap}")
            break
    if ok:
        r.check("size+available держит ёмкость", True)

def test_fill_and_full(r, cap):
    r.section(f"Заполнение до полноты (ёмкость {cap})")
    reset()
    for i in range(cap):
        ok, errno = try_write("enqueue", i)
        if not ok:
            r.check("enqueue не падает до заполнения", False,
                    f"сбой на {i}/{cap}, errno={errno}")
            return
    r.check("is_full == 1 при заполнении", read("is_full") == "1", f"got {read('is_full')!r}")
    r.check(f"size == ёмкость ({cap})", read("size") == str(cap), f"got {read('size')!r}")
    r.check("available == 0", read("available") == "0", f"got {read('available')!r}")

    # enqueue в полную очередь должен быть отвергнут
    ok, errno = try_write("enqueue", 999)
    r.check("enqueue в полную → отказ (OSError)", not ok, f"запись прошла, errno={errno}")

def test_clear(r):
    r.section("clear очищает очередь")
    reset()
    for v in range(5):
        write("enqueue", v)
    write("clear", 1)
    r.check("size == 0 после clear", read("size") == "0", f"got {read('size')!r}")
    r.check("is_empty == 1 после clear", read("is_empty") == "1", f"got {read('is_empty')!r}")
    r.check("is_full == 0 после clear", read("is_full") == "0", f"got {read('is_full')!r}")

def test_negative(r):
    r.section("Отрицательные значения")
    reset()
    write("enqueue", -42)
    val, err = read_int_or_err("peek")
    r.check("peek == -42", val == -42, f"got {val!r} / {err!r}")
    val, err = read_int_or_err("dequeue")
    r.check("dequeue == -42", val == -42, f"got {val!r} / {err!r}")

def test_stress(r, cap):
    r.section(f"Нагрузка: заполнить и слить {cap} элементов")
    reset()
    for v in range(cap):
        ok, errno = try_write("enqueue", v)
        if not ok:
            r.check("заполнение прошло", False, f"сбой на {v}, errno={errno}")
            return
    good = True
    for expected in range(cap):
        val, err = read_int_or_err("dequeue")
        if val != expected:
            good = False
            r.check("целостность FIFO под нагрузкой", False,
                    f"ожидал {expected}, получил {val!r}")
            break
    if good:
        r.check("целостность FIFO под нагрузкой", True)
    r.check("size == 0 в конце", read("size") == "0", f"got {read('size')!r}")

# ---- загрузка/выгрузка -----------------------------------------------------

def insmod(ko, max_size):
    print(_c(C.Y, f"insmod {ko} max_size={max_size}"))
    subprocess.run(["insmod", ko, f"max_size={max_size}"], check=True)

def rmmod(name="kernel_fifo"):
    print(_c(C.Y, f"rmmod {name}"))
    subprocess.run(["rmmod", name], check=True)

def dmesg_tail(n=15):
    try:
        out = subprocess.run(["dmesg"], capture_output=True, text=True, check=True).stdout
        print(_c(C.B, "\n--- dmesg (хвост) ---"))
        print("\n".join(out.strip().splitlines()[-n:]))
    except Exception:
        pass

# ---- main ------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Тест модуля kernel_fifo.ko")
    ap.add_argument("--ko", help="путь к kernel_fifo.ko: сделать insmod перед тестами")
    ap.add_argument("--max-size", type=int, default=100, help="ёмкость при insmod (default 100)")
    ap.add_argument("--keep", action="store_true", help="не выгружать модуль после тестов")
    ap.add_argument("--dmesg", action="store_true", help="показать хвост dmesg в конце")
    args = ap.parse_args()

    if os.geteuid() != 0:
        print(_c(C.R, "Нужны права root (запись в параметры). Запусти через sudo."))
        return 2

    loaded_here = False
    if args.ko:
        if not os.path.exists(args.ko):
            print(_c(C.R, f"Файл не найден: {args.ko}"))
            return 2
        try:
            insmod(args.ko, args.max_size)
            loaded_here = True
        except subprocess.CalledProcessError as e:
            print(_c(C.R, f"insmod не удался: {e}"))
            return 2

    if not os.path.isdir(PARAMS):
        print(_c(C.R, f"Нет {PARAMS} — модуль не загружен? Загрузи или передай --ko."))
        if loaded_here:
            rmmod()
        return 2

    r = Runner()
    try:
        cap = capacity()
        print(_c(C.Y, f"Определена ёмкость: {cap} элементов "
                      f"(запрошено {args.max_size}; разница — округление kfifo до степени двойки)"))

        test_initial_empty(r)
        test_enqueue_size_peek(r)
        test_fifo_order(r)
        test_size_available_invariant(r, cap)
        test_fill_and_full(r, cap)
        test_clear(r)
        test_negative(r)
        test_stress(r, cap)
        reset()
    finally:
        if args.dmesg:
            dmesg_tail()
        if loaded_here and not args.keep:
            try:
                rmmod()
            except subprocess.CalledProcessError as e:
                print(_c(C.R, f"rmmod не удался: {e}"))

    return 0 if r.summary() else 1


if __name__ == "__main__":
    sys.exit(main())