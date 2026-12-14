#!/usr/bin/env python3
"""Sort the open Rosetta Code tasks into candidates and excluded tasks.

Usage: classify_tasks.py <pagedir> <open.tsv> <candidates.tsv>

<pagedir> and <open.tsv> come from fetch_open_tasks.py. Each task gets the
status "candidate" or "excluded:<reason>", with a short detail. The first
matching reason wins, in this order:

  platform      the task needs graphics, a GUI, sound, networking, threads,
                terminal control, image files, hardware or operating system
                services: by task category, or because the Java, C and Python
                solutions all use such a library
  interactive   the task is a game (a program that reads standard input is
                fine: the test case can supply the input)
  trivial       in "Basic language learning" or "Simple", or the larger of the
                Java and C solutions has fewer than MIN_LINES code lines
  no-reference  no solution in Java, C or Python to port
  no-output     no solution on the page shows any output

Candidates are judged by hand when they are drawn (draw_tasks.py).
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_open_tasks import CODE, sections  # noqa: E402

MIN_LINES = 40

PLATFORM_CATEGORIES = {
    "Networking and Web Interaction", "GUI", "Raster graphics operations", "Terminal control",
    "Concurrency", "Hardware", "Image processing", "Graphics algorithms", "Temporal media",
    "Programming environment operations", "File System Operations", "Fractals",
}
TRIVIAL_CATEGORIES = {"Basic language learning", "Simple"}
INTERACTIVE_CATEGORIES = {"Games"}

# Libraries whose use marks a solution as platform dependent.
PLATFORM_CODE = {
    "Java": re.compile(r"java\.awt|javax\.swing|javafx|javax\.sound|javax\.imageio|"
                       r"java\.util\.concurrent|\bnew Thread\b|\bextends Thread\b|Graphics2D|"
                       r"BufferedImage|HttpClient|\bSocket\b|java\.nio\.file\.WatchService"),
    "C": re.compile(r"#\s*include\s*<(SDL|GL/|X11/|curses|ncurses|pthread|sys/socket|netinet|"
                    r"windows\.h|gtk|cairo|png\.h|jpeglib|alsa|termios|conio|curl)", re.I),
    "Python": re.compile(r"\bimport\s+(tkinter|Tkinter|turtle|pygame|PIL|socket|threading|"
                         r"multiprocessing|requests|matplotlib|curses|asyncio|wave|"
                         r"cv2|ctypes)|\bfrom\s+(tkinter|Tkinter|turtle|PIL|PyQt\d|"
                         r"matplotlib|multiprocessing|threading)\b"),
}


def uses(lang, section, patterns):
    code = "\n".join(body for _, body in CODE.findall(section))
    return bool(code) and bool(patterns[lang].search(code))


def classify(row, wiki):
    cats = set(row["categories"].split(";"))
    _, secs = sections(wiki)
    refs = [lang for lang in ("Java", "C", "Python") if lang in secs and CODE.search(secs[lang])]
    hit = cats & PLATFORM_CATEGORIES
    if hit:
        return "excluded:platform", "category " + ", ".join(sorted(hit))
    if refs and all(uses(lang, secs[lang], PLATFORM_CODE) for lang in refs):
        return "excluded:platform", "every reference uses a platform library"
    hit = cats & INTERACTIVE_CATEGORIES
    if hit:
        return "excluded:interactive", "category " + ", ".join(sorted(hit))
    hit = cats & TRIVIAL_CATEGORIES
    if hit:
        return "excluded:trivial", "category " + ", ".join(sorted(hit))
    size = max(int(row["java_lines"]), int(row["c_lines"]))
    if not refs:
        return "excluded:no-reference", "no Java, C or Python solution"
    if size < MIN_LINES and (int(row["java_lines"]) or int(row["c_lines"])):
        return "excluded:trivial", f"largest Java/C solution has {size} code lines"
    if size == 0 and int(row["python_lines"]) < MIN_LINES:
        return "excluded:trivial", f"Python solution has {row['python_lines']} code lines"
    if row["has_output"] != "yes":
        return "excluded:no-output", "no solution shows output"
    return "candidate", f"Java {row['java_lines']}, C {row['c_lines']}, Python {row['python_lines']} lines"


def main():
    pagedir, src, dst = sys.argv[1:4]
    lines = open(src, encoding="utf-8").read().split("\n")
    head = lines[1].split("\t")
    counts = {}
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(lines[0] + "\n")
        f.write("title\tslug\trevid\tstatus\tdetail\n")
        for line in lines[2:]:
            if not line:
                continue
            row = dict(zip(head, line.split("\t")))
            wiki = open(os.path.join(pagedir, row["slug"], "page.wiki"), encoding="utf-8").read()
            status, detail = classify(row, wiki)
            counts[status] = counts.get(status, 0) + 1
            f.write("\t".join([row["title"], row["slug"], row["revid"], status, detail]) + "\n")
    for k in sorted(counts):
        print(f"{counts[k]:5d} {k}")


if __name__ == "__main__":
    main()
