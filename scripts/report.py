#!/usr/bin/env python3
"""Summarize results.json from run_corpus.py into summary.md and classification.tsv.
Usage: report.py <rundir>"""
import collections, json, os, re, sys

rundir = sys.argv[1]
data = json.load(open(os.path.join(rundir, "results.json")))
exp, res = data["expected"], data["results"]
by = collections.defaultdict(dict)  # (slug, unit) -> oracle -> result
for r in res:
    by[(r["slug"], r["unit"])][r["oracle"]] = r
oracles = sorted({r["oracle"] for r in res})


def ws(s):
    return " ".join(s.split())


def page_match(slug, unit, out):
    """True: exact; "ws": equal modulo whitespace (the wiki turns tabs into spaces); False."""
    outs = exp[slug]["outputs"]
    if not outs:
        return None
    units = exp[slug]["units"]
    cands = [outs[units.index(unit)]] if len(outs) == len(units) else outs
    if any(out == o for o in cands):
        return True
    if any(ws(out) == ws(o) for o in cands):
        return "ws"
    return False


def status(r):
    if not r["compiled"]:
        return "compile-fail"
    if r["rc"] == "timeout":
        return "timeout"
    if r["rc"] != 0:
        return f"exit{r['rc']}"
    return "ok"


rows, counts = [], collections.Counter()
for (slug, unit), per in sorted(by.items()):
    row = {"slug": slug, "unit": unit}
    for o in oracles:
        r = per.get(o)
        st = status(r) if r else "-"
        pm = page_match(slug, unit, r.get("stdout")) if r and r["compiled"] else None
        row[o] = st + ("" if pm is None else {True: "/page=", "ws": "/page~", False: "/page!="}[pm]) + (f"/{r['variant']}" if r and r.get("variant") not in (None, "plain") else "")
        counts[(o, st)] += 1
        if pm is not None:
            counts[(o, {True: "page-match", "ws": "page-ws", False: "page-mismatch"}[pm])] += 1
    outs = {o: per[o].get("stdout") for o in oracles if o in per and per[o]["compiled"]}
    row["reads_input"] = any(per[o]["reads_input"] for o in per)
    row["nondet"] = any(per[o].get("nondeterministic") for o in per)
    o32 = outs.get("oracle32")
    row["32vs64"] = "" if o32 is None else ",".join(
        ("=" if outs[o] == o32 else "≠") + o.replace("oracle", "") for o in outs if o != "oracle32")
    j, c = outs.get("oracle64-jon"), outs.get("oracle64-oclu")
    row["jon_vs_oclu"] = "" if j is None or c is None else ("=" if j == c else "≠")
    rows.append(row)

with open(os.path.join(rundir, "classification.tsv"), "w") as f:
    cols = ["slug", "unit"] + oracles + ["32vs64", "jon_vs_oclu", "reads_input", "nondet"]
    f.write("\t".join(cols) + "\n")
    for r in rows:
        f.write("\t".join(str(r[c]) for c in cols) + "\n")

n = len(rows)
L = [f"# Rosetta Code CLU corpus vs. PCLU oracles\n", f"Tasks: {len(exp)}, program units: {n}\n",
     "| oracle | compiled | ran ok | timeout | non-zero exit | = page | = page modulo whitespace | differs from page |",
     "|---|---|---|---|---|---|---|---|"]
for o in oracles:
    comp = sum(v for (oo, s), v in counts.items() if oo == o and not s.startswith("page") and s != "compile-fail")
    L.append(f"| {o} | {comp}/{n} | {counts[(o,'ok')]} | {counts[(o,'timeout')]} | "
             f"{sum(v for (oo,s),v in counts.items() if oo==o and s.startswith('exit'))} | "
             f"{counts[(o,'page-match')]} | {counts[(o,'page-ws')]} | {counts[(o,'page-mismatch')]} |")
diff32 = [r for r in rows if "≠" in r["32vs64"]]
L += ["", f"## Output of 32-bit differs from a 64-bit oracle ({len(diff32)})", ""]
L += [f"- {r['slug']}/{r['unit']}: 32={r['oracle32']}  {r['32vs64']}" + ("  (nondeterministic)" if r["nondet"] else "") for r in diff32]
c32only = [r for r in rows if r.get("oracle32") == "compile-fail" and any(not r.get(o, "").startswith("compile-fail") for o in oracles if o != "oracle32")]
L += ["", f"## Compiles on 64-bit but not on 32-bit ({len(c32only)})", ""] + [f"- {r['slug']}/{r['unit']}" for r in c32only]
jd = [r for r in rows if r["jon_vs_oclu"] == "≠"]
L += ["", f"## The two 64-bit oracles disagree ({len(jd)})", ""] + [
    f"- {r['slug']}/{r['unit']}" + ("  (nondeterministic)" if r["nondet"] else "") for r in jd]
agree_bad = [r for r in rows if r["jon_vs_oclu"] == "=" and "≠" not in r["32vs64"]
             and all("page!=" in r.get(o, "") for o in oracles)]
L += ["", f"## All oracles agree, but differ from the page output ({len(agree_bad)})", ""]
L += [f"- {r['slug']}/{r['unit']}: {r['oracle32']}" + (" (reads input)" if r["reads_input"] else "")
      + (" (nondeterministic)" if r["nondet"] else "") for r in agree_bad]
var = collections.Counter(r.get("variant") for r in res if r["oracle"] == "oracle32")
L += ["", "## Compile variant needed (oracle32)", ""] + [f"- {k}: {v}" for k, v in var.most_common()]
cf = [r for r in rows if all(r.get(o, "").startswith("compile-fail") for o in oracles)]
L += ["", f"## Compiles nowhere ({len(cf)})", ""] + [f"- {r['slug']}/{r['unit']}" for r in cf]
open(os.path.join(rundir, "summary.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L[:12]))
