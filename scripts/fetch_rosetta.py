#!/usr/bin/env python3
"""Fetch all Rosetta Code CLU solutions into a local corpus.

Layout:  <out>/<slug>/task.txt          task title + URL
         <out>/<slug>/section.wiki      raw wikitext of the CLU section
         <out>/<slug>/prog<N>.clu        code blocks in order
         <out>/<slug>/expected<N>.txt    <pre> output blocks in order
         <out>/index.json                summary
Usage:   fetch_rosetta.py <outdir> [--delay SECONDS]
"""
import html, json, os, re, sys, time, urllib.parse, urllib.request

API = "https://rosettacode.org/w/api.php"
RAW = "https://rosettacode.org/w/index.php?action=raw&title="
UA = "clu-corpus-fetch/0.1 (personal research script)"


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def category_members(cat):
    titles, cont = [], {}
    while True:
        q = {"action": "query", "list": "categorymembers", "cmtitle": cat,
             "cmlimit": "500", "cmnamespace": "0", "format": "json", **cont}
        d = json.loads(get(API + "?" + urllib.parse.urlencode(q)))
        titles += [m["title"] for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            return titles
        cont = d["continue"]


HDR = re.compile(r"^==\s*\{\{\s*header\s*\|\s*CLU\s*\}\}\s*==\s*$", re.M | re.I)
NEXT_L2 = re.compile(r"^==[^=].*==\s*$", re.M)
CODE = re.compile(r"<(syntaxhighlight|lang)\b([^>]*)>(.*?)</\1\s*>", re.S | re.I)
PRE = re.compile(r"<pre\b[^>]*>(.*?)</pre\s*>", re.S | re.I)


def clu_section(wiki):
    m = HDR.search(wiki)
    if not m:
        return None
    n = NEXT_L2.search(wiki, m.end())
    return wiki[m.end(): n.start() if n else len(wiki)]


def slug(title):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", title).strip("_")


def main():
    out = sys.argv[1]
    delay = float(sys.argv[sys.argv.index("--delay") + 1]) if "--delay" in sys.argv else 1.0
    os.makedirs(out, exist_ok=True)
    titles = category_members("Category:CLU")
    print(f"{len(titles)} pages in Category:CLU", flush=True)
    index = []
    for i, t in enumerate(titles, 1):
        d = os.path.join(out, slug(t))
        sec_file = os.path.join(d, "section.wiki")
        if os.path.exists(sec_file):  # resumable
            sec = open(sec_file, encoding="utf-8").read()
        else:
            try:
                wiki = get(RAW + urllib.parse.quote(t.replace(" ", "_")))
            except Exception as e:  # noqa: BLE001
                print(f"[{i}] FETCH-ERROR {t}: {e}", flush=True)
                index.append({"title": t, "error": str(e)})
                continue
            time.sleep(delay)
            sec = clu_section(wiki)
            if sec is None:
                print(f"[{i}] no CLU header: {t}", flush=True)
                index.append({"title": t, "error": "no CLU section"})
                continue
            os.makedirs(d, exist_ok=True)
            open(sec_file, "w", encoding="utf-8").write(sec)
            open(os.path.join(d, "task.txt"), "w", encoding="utf-8").write(
                f"{t}\nhttps://rosettacode.org/wiki/{urllib.parse.quote(t.replace(' ', '_'))}\n")
        codes = [c[2].strip("\n") + "\n" for c in CODE.findall(sec)
                 if "clu" in c[1].lower() or c[0].lower() == "lang"]
        outs = [html.unescape(p).strip("\n") + "\n" for p in PRE.findall(sec)]
        for k, c in enumerate(codes, 1):
            open(os.path.join(d, f"prog{k}.clu"), "w", encoding="utf-8").write(c)
        for k, o in enumerate(outs, 1):
            open(os.path.join(d, f"expected{k}.txt"), "w", encoding="utf-8").write(o)
        index.append({"title": t, "slug": slug(t), "programs": len(codes), "outputs": len(outs),
                      "mentions_merge": bool(re.search(r"merge|misc\.lib|bigint", sec, re.I))})
        print(f"[{i}/{len(titles)}] {t}: {len(codes)} prog, {len(outs)} out", flush=True)
    json.dump(index, open(os.path.join(out, "index.json"), "w"), indent=1)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
