#!/usr/bin/env python3
"""Make random CLU programs for differential testing of an implementation against an oracle.

Usage: make_random_programs.py <outdir> [--programs N] [--cases K] [--bits 32|64] [--seed S]

Writes <outdir>/rand_NNN/main/src.clu (N programs, default 100), the layout of
make_lib_tests.py and check_impl.py. Each program runs K cases (default 200). A case
computes one random expression of type int, bool, string, char or real, built from the
operations of these types, sequences and arrays, and prints the value, or the name of the
exception it signals:

    begin
        stream$putl(po, "17 " || int$unparse(<expression>))
        end except others (s: string): stream$putl(po, "17 signal " || s) end

The programs are type-correct and always terminate. The leaves of the expressions are
variables with random initial values, so that the expressions are computed when the program
runs: PCLU computes operators of constants when compiling and rejects a program in which one
signals.
Left out are the operations in which PCLU is known to be wrong and the implementation
deliberately differs (sqrt, exp, log, sin, cos, tan), and everything that depends on the
clock or on chance. The same seed gives the same programs.
"""
import argparse, os, random

INT32 = [0, 1, 2, 3, -1, -2, 7, 10, 13, 100, 255, 256, 1000, 46340, 46341, 65535, 65536,
         2147483647, -2147483647, 1073741824, -1073741824, 999999999]
INT64 = INT32 + [4294967296, -4294967296, 3037000499, 3037000500, 9223372036854775807,
                 -9223372036854775807, 4611686018427387904, 1000000000000000000]
REALS = ["0.0", "1.0", "0.5", "2.5", "1.5", "3.14159", "100.0", "1.0e10", "1.0e-10", "123456.789",
         "0.1", "7.0", "1.0e30", "2.0e-30", "65536.0"]
STRINGS = ['""', '"a"', '"abc"', '"Hello, World"', '"x y z"', '"12345"', '"-42"', '"0"', '"a\\tb"',
           '"\\"q\\""', '"\\\\"', '"aaa"', '"abcabc"']
CHARS = ["'a'", "'z'", "'A'", "'0'", "' '", "'\\n'", "'b'", "'\\\\'", "'~'"]


class Gen:
    def __init__(self, rng, bits):
        self.r = rng
        self.bits = bits
        self.ints = INT64 if bits == 64 else INT32

    def int_literal(self):
        v = self.r.choice(self.ints)
        if v == -(2 ** (self.bits - 1)) + 1 and self.r.random() < 0.3:
            return f"({v} - 1)"  # the least int, which has no literal
        return f"({v})" if v < 0 else str(v)

    def leaf(self, t):
        """A variable: PCLU computes operators of constants when compiling (and rejects the
        program if one signals), so operands are variables with random initial values."""
        if t == "int":
            return self.r.choice(["i1", "i2", "i3", "i4", "i5", "i6", "big", "small"])
        if t == "bool":
            return self.r.choice(["yes", "no"])
        if t == "string":
            return self.r.choice(["s1", "s2", "s3", "s4"])
        if t == "char":
            return self.r.choice(["c1", "c2", "c3"])
        if t == "real":
            return self.r.choice(["r1", "r2", "r3", "r4"])
        raise ValueError(t)

    def small(self):
        return str(self.r.choice([0, 1, 2, 3, 5, 10, 31, 32, 62, 63, 64, -1, -3]))

    def gen(self, t, d):
        if d <= 0 or self.r.random() < 0.2:
            return self.leaf(t)
        g = lambda tt: self.gen(tt, d - 1)
        c = self.r.randrange(100)
        if t == "int":
            if c < 35:
                op = self.r.choice(["+", "-", "*", "/", "//", "+", "-", "*"])
                return f"({g('int')} {op} {g('int')})"
            if c < 42:
                return f"({g('int')} ** {self.small()})"
            if c < 50:
                return f"int${self.r.choice(['min', 'max'])}({g('int')}, {g('int')})"
            if c < 55:
                return self.r.choice([f"int$abs({g('int')})", f"-({g('int')})"])
            if c < 62:
                return self.r.choice([f"string$size({g('string')})", f"char$c2i({g('char')})"])
            if c < 67:
                return self.r.choice([f"string$indexc({g('char')}, {g('string')})",
                                      f"string$indexs({g('string')}, {g('string')})"])
            if c < 74:
                return self.r.choice([f"real$r2i({g('real')})", f"real$trunc({g('real')})",
                                      f"real$exponent({g('real')})"])
            if c < 80:
                return self.r.choice([f"int$parse({g('string')})", f"int$parse(int$unparse({g('int')}))"])
            if c < 90:
                return (f"sequence[int]$fetch(sequence[int]$[{g('int')}, {g('int')}, {g('int')}], "
                        f"{g('int')})")
            low = self.r.choice(["1", "0", "-5", g("int")])
            op = self.r.choice(["low", "high", "size"])
            return f"array[int]${op}(array[int]$[{low}: {g('int')}, {g('int')}])"
        if t == "bool":
            if c < 45:
                tt = self.r.choice(["int", "int", "string", "char", "real"])
                op = self.r.choice(["<", "<=", "=", "~=", ">=", ">"])
                return f"({g(tt)} {op} {g(tt)})"
            if c < 60:
                return f"~({g('bool')})"
            if c < 85:
                op = self.r.choice(["&", "|", "cand", "cor"])
                return f"({g('bool')} {op} {g('bool')})"
            return f"string$empty({g('string')})"
        if t == "string":
            if c < 25:
                return f"({g('string')} || {g('string')})"
            if c < 40:
                return f"string$substr({g('string')}, {g('int')}, {g('int')})"
            if c < 50:
                return f"string$rest({g('string')}, {g('int')})"
            if c < 60:
                return self.r.choice([f"string$c2s({g('char')})", f"string$append({g('string')}, {g('char')})"])
            if c < 70:
                return f"int$unparse({g('int')})"
            if c < 80:
                return f"real$unparse({g('real')})"
            f = self.r.choice(["f_form", "e_form", "g_form"])
            return f"{f}({g('real')}, {self.r.choice(['0', '1', '2', '5', '10'])}, {self.r.choice(['0', '1', '3', '6'])})"
        if t == "char":
            if c < 50:
                return f"string$fetch({g('string')}, {g('int')})"
            if c < 80:
                return f"char$i2c({g('int')})"
            return f"string$fetch(int$unparse({g('int')}), 1)"
        if t == "real":
            if c < 45:
                op = self.r.choice(["+", "-", "*", "/"])
                return f"({g('real')} {op} {g('real')})"
            if c < 60:
                return f"real$i2r({g('int')})"
            if c < 70:
                return self.r.choice([f"real$abs({g('real')})", f"-({g('real')})", f"real$mantissa({g('real')})"])
            if c < 80:
                return f"real${self.r.choice(['min', 'max'])}({g('real')}, {g('real')})"
            if c < 88:
                return f"({g('real')} ** {self.r.choice(['0.5', '2.0', '3.0', '-1.0', '0.0'])})"
            text = self.r.choice(['"1.5"', '"-2.25e3"', '"abc"', '"1e40"', '"7"', g("string")])
            return "real$parse(" + text + ")"
        raise ValueError(t)

    def render(self, t, e):
        return {"int": f"int$unparse({e})", "bool": f"b2s({e})", "string": e,
                "char": f"string$c2s({e})", "real": f"real$unparse({e})"}[t]


def program(rng, bits, cases):
    g = Gen(rng, bits)
    lines = ["% A random program for differential testing (scripts/make_random_programs.py).",
             "start_up = proc ()",
             "    po: stream := stream$primary_output()"]
    for v in ["i1", "i2", "i3", "i4", "i5", "i6"]:
        lines.append(f"    {v}: int := {g.int_literal()}")
    big = 2 ** (bits - 1) - 1
    lines.append(f"    big: int := {big}")
    lines.append(f"    small: int := -{big} - 1")
    lines.append("    yes: bool := true")
    lines.append("    no: bool := false")
    for v in ["s1", "s2", "s3", "s4"]:
        lines.append(f"    {v}: string := {rng.choice(STRINGS)}")
    for v in ["c1", "c2", "c3"]:
        lines.append(f"    {v}: char := {rng.choice(CHARS)}")
    for v in ["r1", "r2", "r3", "r4"]:
        lines.append(f"    {v}: real := {rng.choice(REALS)}")
    for k in range(1, cases + 1):
        t = rng.choice(["int", "int", "int", "bool", "string", "string", "char", "real", "real"])
        e = g.gen(t, rng.choice([1, 2, 2, 3, 3, 4]))
        lines.append("    begin")
        lines.append(f'        stream$putl(po, "{k} " || {g.render(t, e)})')
        lines.append(f'        end except others (s: string): stream$putl(po, "{k} signal " || s) end')
    lines.append("    end start_up")
    lines.append("")
    lines.append("b2s = proc (b: bool) returns (string)")
    lines.append('    if b then return("true") else return("false") end')
    lines.append("    end b2s")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--programs", type=int, default=100)
    ap.add_argument("--cases", type=int, default=200)
    ap.add_argument("--bits", type=int, choices=(32, 64), default=32)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    for n in range(1, a.programs + 1):
        rng = random.Random(a.seed * 1000003 + n * 7919 + a.bits)
        d = os.path.join(a.out, f"rand_{n:03d}", "main")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "src.clu"), "w", encoding="utf-8", newline="\n") as f:
            f.write(program(rng, a.bits, a.cases))
    print(f"{a.programs} programs with {a.cases} cases each in {a.out}")


if __name__ == "__main__":
    main()
