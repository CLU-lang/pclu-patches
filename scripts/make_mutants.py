#!/usr/bin/env python3
"""Make variants of the corpus programs with exactly one change each (mutants).

Usage: make_mutants.py <corpusdir> <outdir> [--per-unit N] [--seed S]

For every compilable unit of the corpus (as run_corpus.py builds it) writes
  <outdir>/<slug>__<unit>__00.clu   the unchanged unit
  <outdir>/<slug>__<unit>__NN.clu   up to N mutants (default 20)
and <outdir>/manifest.tsv: id, slug, unit, operator, line of the change, change.

The mutants are made to find programs that one implementation rejects and the other
accepts: an undefined or wrong name, a literal or type of another kind, a different
operator, a missing or extra argument, a renamed exception, a dropped returns or
signals clause, proc and iter exchanged, cvt/up/down removed, a deleted keyword or line.
Many mutants are still valid programs; that is expected. The same seed gives the same
mutants.
"""
import argparse, os, random, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_corpus import units  # noqa: E402

TOKEN = re.compile(r"""
    (?P<ws>\s+)
  | (?P<comment>%[^\n]*)
  | (?P<string>"(?:[^"\\\n]|\\.)*")
  | (?P<char>'(?:\\[^'\n]*|[^'\\\n])')
  | (?P<real>\d+\.\d+(?:[eE][-+]?\d+)?|\d+[eE][-+]?\d+)
  | (?P<int>\d+)
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>:=|\*\*|//|\|\||<=|>=|~=|~<=|~>=|~<|~>|[-+*/<>=&|~.,;:$()\[\]{}^!@\#])
  | (?P<other>.)
""", re.X | re.S)

KEYWORDS = set("""
    and any array begin bool break cand char cluster continue cor cvt do down else elseif
    end except exit false for force has if in int is iter itertype nil null oneof others
    own proc proctype real record rep resignal return returns sequence signal signals
    string struct tag tagcase then true type up variant when where while yield
""".split())
TYPES = ["int", "string", "bool", "char", "real", "null"]
TYPE_PAIRS = {"array": "sequence", "sequence": "array", "record": "struct", "struct": "record",
              "oneof": "variant", "variant": "oneof"}
BINOPS = ["+", "-", "*", "/", "//", "**", "||", "=", "~=", "<", "<=", ">", ">=", "&", "|"]
LITERALS = {"int": ['"s"', "'c'", "true", "1.5"], "string": ["1", "'c'", "true"],
            "char": ["1", '"s"'], "real": ["1", '"s"'], "bool": ["0", '"s"', "nil"]}
UNDEFINED, BAD_SIGNAL = "zz_undefined", "zz_signal"


def tokenize(src):
    toks = []
    for m in TOKEN.finditer(src):
        kind = m.lastgroup
        if kind in ("ws", "comment"):
            continue
        text = m.group()
        if kind == "name" and text.lower() in KEYWORDS:
            kind = "keyword"
        toks.append((kind, text, m.start(), m.end()))
    return toks


def matching(toks, i):
    """Index of the parenthesis that closes toks[i], or None."""
    depth = 0
    for j in range(i, len(toks)):
        t = toks[j][1]
        if t in "([{":
            depth += 1
        elif t in ")]}":
            depth -= 1
            if depth == 0:
                return j if t == ")" else None
    return None


def candidates(src, toks):
    """All possible single changes: operator -> [(start, end, replacement)]."""
    c = {}
    add = lambda op, s, e, r: c.setdefault(op, []).append((s, e, r))
    names = sorted({t[1] for t in toks if t[0] == "name"})
    low = lambda i: toks[i][1].lower() if 0 <= i < len(toks) else ""
    for i, (kind, text, s, e) in enumerate(toks):
        prev, nxt = low(i - 1), low(i + 1)
        if kind == "name":
            add("undefined_op" if prev == "$" else "undefined_name", s, e, UNDEFINED)
            others = [n for n in names if n != text]
            if others:
                add("other_name", s, e, random.choice(others))
            if prev in ("signal", "resignal", "exit", "when") or (prev == "(" and low(i - 2) == "signals"):
                add("exception_name", s, e, BAD_SIGNAL)
        elif kind in ("int", "string", "char", "real"):
            add("literal", s, e, random.choice(LITERALS[kind]))
        elif kind == "keyword":
            k = text.lower()
            if k in ("true", "false"):
                add("literal", s, e, random.choice(LITERALS["bool"]))
            if k in TYPES:
                add("type", s, e, random.choice([t for t in TYPES if t != k]))
            if k in TYPE_PAIRS:
                add("type", s, e, TYPE_PAIRS[k])
            if k in ("proc", "iter"):
                add("proc_iter", s, e, "iter" if k == "proc" else "proc")
            if k in ("return", "yield"):
                add("return_yield", s, e, "yield" if k == "return" else "return")
            if k == "cvt":
                add("cvt", s, e, "rep")
            if k in ("up", "down") and nxt == "(":
                add("cvt", s, e, "")
            if k in ("end", "do", "then"):
                add("keyword_deleted", s, e, "")
            if k in ("returns", "signals", "return") and nxt == "(":
                j = matching(toks, i + 1)
                if j is not None:
                    start = s if k != "return" else toks[i + 1][2]
                    add("clause_deleted", start, toks[j][3], "")
        elif kind == "op" and text in BINOPS:
            add("operator", s, e, random.choice([o for o in BINOPS if o != text]))
        if text == "(" and i > 0 and (toks[i - 1][0] == "name" or toks[i - 1][1] in ("]", ")")):
            j = matching(toks, i)
            if j is None:
                continue
            commas, depth = [], 0
            for k in range(i + 1, j):
                t = toks[k][1]
                if t in "([{":
                    depth += 1
                elif t in ")]}":
                    depth -= 1
                elif t == "," and depth == 0:
                    commas.append(k)
            if j > i + 1:
                if commas:  # delete one argument together with one comma
                    a = random.randrange(len(commas) + 1)
                    if a == 0:
                        add("argument_deleted", toks[i + 1][2], toks[commas[0] + 1][2], "")
                    else:
                        end = commas[a] if a < len(commas) else j
                        add("argument_deleted", toks[commas[a - 1]][2], toks[end][2], "")
                else:
                    add("argument_deleted", toks[i + 1][2], toks[j][2], "")
                add("argument_added", toks[j][2], toks[j][2], ", 0")
            else:
                add("argument_added", toks[j][2], toks[j][2], "0")
    lines, pos = [], 0
    for line in src.split("\n"):
        if line.strip() and not line.strip().startswith("%"):
            lines.append((pos, pos + len(line)))
        pos += len(line) + 1
    for s, e in lines:
        add("line_deleted", s, e, "")
    return c


def mutate(src, per_unit, rng_seed):
    random.seed(rng_seed)
    toks = tokenize(src)
    cands = candidates(src, toks)
    ops = sorted(cands)
    rng = random.Random(rng_seed)
    out, seen, tries = [], {src}, 0
    while len(out) < per_unit and tries < per_unit * 20 and ops:
        tries += 1
        op = ops[len(out) % len(ops)] if tries <= per_unit else rng.choice(ops)
        s, e, r = rng.choice(cands[op])
        new = src[:s] + r + src[e:]
        if new in seen:
            continue
        seen.add(new)
        line = src.count("\n", 0, s) + 1
        change = (src[s:e].replace("\n", " ")[:40] or "''") + " -> " + (r or "''")
        out.append((op, line, change, new))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corpus")
    ap.add_argument("out")
    ap.add_argument("--per-unit", type=int, default=20)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rosetta = os.path.join(a.corpus, "rosetta")
    os.makedirs(a.out, exist_ok=True)
    rows, n = [], 0
    for slug in sorted(os.listdir(rosetta)):
        if not os.path.isdir(os.path.join(rosetta, slug)):
            continue
        us, _ = units(os.path.join(rosetta, slug))
        for unit, src in us:
            base = f"{slug}__{unit}"
            open(os.path.join(a.out, base + "__00.clu"), "w", encoding="utf-8").write(src)
            rows.append((base + "__00", slug, unit, "original", "-", "-"))
            seed = a.seed * 1000003 + sum(ord(ch) * (k + 1) for k, ch in enumerate(base))
            for k, (op, line, change, new) in enumerate(mutate(src, a.per_unit, seed), 1):
                mid = f"{base}__{k:02d}"
                open(os.path.join(a.out, mid + ".clu"), "w", encoding="utf-8").write(new)
                rows.append((mid, slug, unit, op, str(line), change.replace("\t", " ")))
                n += 1
    with open(os.path.join(a.out, "manifest.tsv"), "w", encoding="utf-8") as f:
        f.write("id\tslug\tunit\toperator\tline\tchange\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    print(f"{len(rows) - n} units, {n} mutants in {a.out}")


if __name__ == "__main__":
    main()
