#!/usr/bin/env python3
"""Draw candidate tasks in a fixed random order.

Usage: draw_tasks.py <candidates.tsv> <selection.tsv> [--show N --pagedir DIR]

The candidates of classify_tasks.py are shuffled with the fixed seed SEED.
selection.tsv records the decision on each drawn task, in draw order:
"accepted", or "rejected:<reason>" with a note. The first rejected or
accepted tasks are therefore a uniform random sample of the candidates that
pass the judgment.

Without --show the script prints how far the selection has come. With
--show N it prints the next N undecided tasks in draw order, with the start
of their description, to be judged by hand.
"""
import os, random, re, sys

SEED = 20261214


def order(candidates):
    rows = [line.split("\t") for line in open(candidates, encoding="utf-8").read().split("\n")[2:] if line]
    titles = sorted(r[0] for r in rows if r[3] == "candidate")
    random.Random(SEED).shuffle(titles)
    return titles


def decisions(selection):
    if not os.path.exists(selection):
        return {}
    out = {}
    for line in open(selection, encoding="utf-8").read().split("\n"):
        if line and not line.startswith("#") and not line.startswith("title\t"):
            f = line.split("\t")
            out[f[0]] = f[1]
    return out


def intro_text(pagedir, title):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fetch_open_tasks import sections
    from fetch_rosetta import slug
    intro, _ = sections(open(os.path.join(pagedir, slug(title), "page.wiki"), encoding="utf-8").read())
    intro = re.sub(r"\{\{[^{}]*\}\}|<[^>]+>|\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''?", lambda m: m.group(1) or "", intro)
    return re.sub(r"\s+", " ", intro).strip()


def main():
    candidates, selection = sys.argv[1], sys.argv[2]
    titles = order(candidates)
    done = decisions(selection)
    accepted = sum(1 for t in titles if done.get(t) == "accepted")
    print(f"{len(titles)} candidates, {len(done)} drawn, {accepted} accepted")
    if "--show" in sys.argv:
        n = int(sys.argv[sys.argv.index("--show") + 1])
        pagedir = sys.argv[sys.argv.index("--pagedir") + 1]
        for t in [t for t in titles if t not in done][:n]:
            print(f"\n## {titles.index(t) + 1}. {t}\n{intro_text(pagedir, t)[:700]}")


if __name__ == "__main__":
    main()
