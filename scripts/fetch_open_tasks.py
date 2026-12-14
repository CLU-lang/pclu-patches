#!/usr/bin/env python3
"""Fetch the Rosetta Code tasks that have no CLU solution yet.

Usage: fetch_open_tasks.py <pagedir> <tsv> [--delay SECONDS]

The task list is Category:Programming_Tasks minus Category:CLU (draft tasks
are not included). For each task, <pagedir>/<slug>/ receives page.wiki (the
wikitext) and meta.json (title, revision id, categories). The pages are
fetched in batches through the MediaWiki API; a page already present in
<pagedir> is not fetched again.

<tsv> gets one line per task with the figures that classify_tasks.py uses:
the categories, the languages with a solution, the number of code lines of
the Java, C and Python solutions, and whether any solution shows output.
"""
import json, os, re, sys, time, urllib.parse
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_rosetta import API, category_members, get, slug  # noqa: E402

BATCH = 10
HEADER = re.compile(r"^==\s*\{\{\s*header\s*\|\s*([^}|]+?)\s*(?:\|[^}]*)?\}\}.*$", re.M | re.I)
CODE = re.compile(r"<(syntaxhighlight|lang)\b[^>]*>(.*?)</\1\s*>", re.S | re.I)
PRE = re.compile(r"<pre\b", re.I)
REFERENCES = ("Java", "C", "Python")


def sections(wiki):
    """The task description and a map from language name to its section."""
    heads = list(HEADER.finditer(wiki))
    intro = wiki[: heads[0].start()] if heads else wiki
    out = {}
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(wiki)
        out.setdefault(h.group(1).strip(), wiki[h.end(): end])
    return intro, out


def code_lines(section):
    n = 0
    for _, body in CODE.findall(section):
        n += sum(1 for line in body.split("\n") if line.strip())
    return n


def fetch_batch(titles):
    """Revision id, wikitext and categories of each title."""
    pages, cont = {}, {}
    while True:
        q = {"action": "query", "prop": "revisions|categories", "rvprop": "ids|content",
             "rvslots": "main", "cllimit": "max", "titles": "|".join(titles),
             "format": "json", "formatversion": "2", **cont}
        d = json.loads(get(API + "?" + urllib.parse.urlencode(q)))
        for p in d["query"]["pages"]:
            e = pages.setdefault(p["title"], {"categories": []})
            if "revisions" in p:
                r = p["revisions"][0]
                e["revid"] = r["revid"]
                e["wiki"] = r["slots"]["main"]["content"]
            e["categories"] += [c["title"].split(":", 1)[1] for c in p.get("categories", [])]
        if "continue" not in d:
            return pages
        cont = d["continue"]


def main():
    pagedir, tsv = sys.argv[1], sys.argv[2]
    delay = float(sys.argv[sys.argv.index("--delay") + 1]) if "--delay" in sys.argv else 2.0
    tasks = set(category_members("Category:Programming_Tasks"))
    clu = set(category_members("Category:CLU"))
    open_tasks = sorted(tasks - clu)
    print(f"{len(tasks)} tasks, {len(tasks & clu)} with CLU, {len(open_tasks)} open", flush=True)
    todo = [t for t in open_tasks if not os.path.exists(os.path.join(pagedir, slug(t), "meta.json"))]
    for i in range(0, len(todo), BATCH):
        batch = todo[i: i + BATCH]
        for t, e in fetch_batch(batch).items():
            if "wiki" not in e:
                print(f"missing: {t}", flush=True)
                continue
            d = os.path.join(pagedir, slug(t))
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, "page.wiki"), "w", encoding="utf-8").write(e["wiki"])
            json.dump({"title": t, "revid": e["revid"], "categories": sorted(set(e["categories"]))},
                      open(os.path.join(d, "meta.json"), "w", encoding="utf-8"), indent=1)
        print(f"{min(i + BATCH, len(todo))}/{len(todo)} fetched", flush=True)
        time.sleep(delay)
    with open(tsv, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# Rosetta Code tasks without a CLU solution, fetched {date.today().isoformat()}\n")
        f.write("title\tslug\trevid\tlanguages\tjava_lines\tc_lines\tpython_lines"
                "\thas_output\tintro_chars\tcategories\n")
        for t in open_tasks:
            d = os.path.join(pagedir, slug(t))
            meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
            intro, secs = sections(open(os.path.join(d, "page.wiki"), encoding="utf-8").read())
            lines = [code_lines(secs.get(lang, "")) for lang in REFERENCES]
            has_output = any(PRE.search(s) for s in secs.values())
            f.write("\t".join([t, slug(t), str(meta["revid"]), str(len(secs)), *map(str, lines),
                               "yes" if has_output else "no", str(len(intro)),
                               ";".join(meta["categories"])]) + "\n")
    print(f"wrote {tsv}", flush=True)


if __name__ == "__main__":
    main()
