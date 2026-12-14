#!/usr/bin/env python3
"""Print the wiki text of the Rosetta Code page of a library in libraries/.

Usage: make_library_page.py <name>

The page is libraries/<name>/about.wiki followed by the source,
libraries/<name>/<name>.clu, in a syntaxhighlight block.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    lib = os.path.join(ROOT, "libraries", sys.argv[1])
    about = open(os.path.join(lib, "about.wiki"), encoding="utf-8").read()
    source = open(os.path.join(lib, sys.argv[1] + ".clu"), encoding="utf-8").read()
    sys.stdout.write(about.rstrip("\n") + "\n<syntaxhighlight lang=\"clu\">\n" + source.rstrip("\n")
                     + "\n</syntaxhighlight>\n")


if __name__ == "__main__":
    main()
