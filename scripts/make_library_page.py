#!/usr/bin/env python3
"""Print the wiki text of the Rosetta Code pages of a library in libraries/.

Usage: make_library_page.py [--source] <name>

Without --source, print the category page Category:CLU <name>, which is
libraries/<name>/about.wiki. With --source, print its discussion page
(Category talk:CLU <name>), which holds the source, libraries/<name>/<name>.clu,
in a syntaxhighlight block.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    args = sys.argv[1:]
    source_page = args[:1] == ["--source"]
    if source_page:
        args = args[1:]
    if len(args) != 1:
        sys.exit(__doc__)
    name = args[0]
    lib = os.path.join(ROOT, "libraries", name)
    if not source_page:
        sys.stdout.write(open(os.path.join(lib, "about.wiki"), encoding="utf-8").read())
        return
    source = open(os.path.join(lib, name + ".clu"), encoding="utf-8").read()
    sys.stdout.write("===Source code===\nSave this as <code>" + name + ".clu</code>.\n"
                     "<syntaxhighlight lang=\"clu\">\n" + source.rstrip("\n")
                     + "\n</syntaxhighlight>\n")


if __name__ == "__main__":
    main()
