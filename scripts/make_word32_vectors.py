#!/usr/bin/env python3
"""Write the test cases of the word32 library and their expected output.

Usage: make_word32_vectors.py [case dir]   (default: tests/units/word32_ops)

Writes <case dir>/stdin.txt, the cases read by src.clu, and expected.txt, the
output src.clu must print, computed here in Python, independently of CLU. The
expected output is that of a 32-bit int: to_int signals overflow from 2^31 on.
The cases are the same on every run (fixed seed).
"""
import os, random, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = 1 << 32
EDGES = [0, 1, 2, 0x7fff, 0x8000, 0xffff, 0x10000, 0x10001, 0x7fffffff, 0x80000000, 0x80000001,
         0xfffeffff, 0xffff0000, 0xfffffffe, 0xffffffff, 0x12345678, 0xdeadbeef]
SHIFTS = [-33, -32, -31, -17, -16, -15, -1, 0, 1, 7, 15, 16, 17, 31, 32, 33, 47, 63, 64, 100]
INT_MIN, INT_MAX = -(1 << 31), (1 << 31) - 1


def hx(x):
    return f"{x:08x}"


def word(rng):
    r = rng.random()
    if r < 0.3:
        return rng.choice(EDGES)
    if r < 0.4:
        return rng.randrange(1 << 16)
    return rng.randrange(M)


def shift(rng):
    return rng.choice(SHIFTS) if rng.random() < 0.5 else rng.randrange(-70, 71)


def rotl(x, n):
    n %= 32
    return ((x << n) | (x >> (32 - n))) % M


def cases(rng):
    out = []

    def add(line, result):
        out.append((line, result))

    def b(v):
        return "true" if v else "false"

    for hi, lo in [(0, 0), (65535, 65535), (1, 2), (-1, 0), (0, -1), (65536, 0), (0, 65536), (4660, 22136)]:
        add(f"make {hi} {lo}", hx(hi * 65536 + lo) if 0 <= hi < 65536 and 0 <= lo < 65536 else "overflow")
    for n in [0, 1, 65535, 65536, INT_MAX, -1, INT_MIN, 123456789]:
        add(f"from_int {n}", hx(n) if 0 <= n < M else "overflow")
    for x in EDGES + [word(rng) for _ in range(20)]:
        add(f"to_int {hx(x)}", str(x) if x <= INT_MAX else "overflow")
    for s in ["0", "f", "F", "1234", "abcdef01", "ABCDEF01", "DeadBeef", "ffffffff", "00000000", "123456789",
              "", "g", "12 ", "-1", "+1", "0x12"]:
        if s.endswith(" ") or s == "":
            continue
        try:
            ok = 1 <= len(s) <= 8 and all(c in "0123456789abcdefABCDEF" for c in s)
            add(f"parse {s}", hx(int(s, 16)) if ok else "bad_format")
        except ValueError:
            add(f"parse {s}", "bad_format")
    add("parse", "bad_format")
    for bs in [(0, 0, 0, 0), (255, 255, 255, 255), (1, 2, 3, 4), (18, 52, 86, 120), (256, 0, 0, 0), (0, 0, 0, -1)]:
        ok = all(0 <= v <= 255 for v in bs)
        add("from_bytes " + " ".join(map(str, bs)),
            hx((bs[0] << 24) | (bs[1] << 16) | (bs[2] << 8) | bs[3]) if ok else "overflow")
    for x in [0x12345678, 0xffffffff, word(rng)]:
        for k in range(-1, 5):
            add(f"byte {hx(x)} {k}", str((x >> (8 * k)) & 255) if 0 <= k <= 3 else "bounds")
    binary = {"add": lambda x, y: hx((x + y) % M), "sub": lambda x, y: hx((x - y) % M),
              "mul": lambda x, y: hx((x * y) % M), "and": lambda x, y: hx(x & y), "or": lambda x, y: hx(x | y),
              "xor": lambda x, y: hx(x ^ y), "lt": lambda x, y: b(x < y), "le": lambda x, y: b(x <= y),
              "gt": lambda x, y: b(x > y), "ge": lambda x, y: b(x >= y), "equal": lambda x, y: b(x == y),
              "similar": lambda x, y: b(x == y)}
    for op, f in binary.items():
        for _ in range(110):
            x = word(rng)
            y = x if rng.random() < 0.15 else word(rng)
            add(f"{op} {hx(x)} {hx(y)}", f(x, y))
    for _ in range(60):
        x = word(rng)
        add(f"not {hx(x)}", hx(~x % M))
        add(f"copy {hx(x)}", hx(x))
    shifts = {"shl": lambda x, n: hx((x << n) % M) if n >= 0 else "negative_shift",
              "shr": lambda x, n: hx(x >> n) if n >= 0 else "negative_shift",
              "rotl": lambda x, n: hx(rotl(x, n)), "rotr": lambda x, n: hx(rotl(x, -n))}
    for op, f in shifts.items():
        for _ in range(110):
            x, n = word(rng), shift(rng)
            add(f"{op} {hx(x)} {n}", f(x, n))
    return out


def main():
    case = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tests", "units", "word32_ops")
    cs = cases(random.Random(32))
    with open(os.path.join(case, "stdin.txt"), "w", newline="\n") as f:
        f.writelines(line + "\n" for line, _ in cs)
    with open(os.path.join(case, "expected.txt"), "w", newline="\n") as f:
        f.writelines(f"{line} -> {result}\n" for line, result in cs)
    print(f"{len(cs)} cases")


if __name__ == "__main__":
    main()
