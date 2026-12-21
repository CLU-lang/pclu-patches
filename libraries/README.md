# CLU libraries

Libraries of CLU code that several Rosetta Code solutions share. Each library
is one CLU source file; it runs the same with a 32-bit and with a 64-bit
`int`, on PCLU (`oracle32`, `oracle64-jon`) and on the JVM implementation.

| Library | Cluster | Contents | Requires | Test |
|---|---|---|---|---|
| CLU word32 | `word32` | unsigned 32-bit words: arithmetic modulo 2^32, bitwise operations, shifts, rotations, unsigned comparisons, hexadecimal and byte conversions | – | `tests/units/word32_ops` (1972 cases against Python) |
| CLU digest | `digest` | SHA-256, RIPEMD-160, the padding of the MD4 family, hexadecimal output of bytes | CLU word32 | `tests/units/digest_vectors` (81 messages against `hashlib`) |

## Layout

    libraries/<name>/<name>.clu    the library
    libraries/<name>/<name>.spc    its interface, written by the JVM implementation
                                   ("--interface"); PCLU takes it with -spec
    libraries/<name>/requires.txt  the libraries it uses, one per line
    libraries/<name>/about.wiki    the text of its Rosetta Code page

A program names the libraries it uses in `libs.txt`, one per line, next to its
source (`solutions/<task>/libs.txt`, `tests/units/<case>/libs.txt`). The
scripts add their sources, and those of the libraries they require, as library
units (`lib/`); the golden cases hold a copy in `<case>/main/lib/`.

## Use

With PCLU, take the specifications of all units first, then compile them in
the same session and link (the bitwise operations of CLU word32 come from the
useful library):

    pclu -merge '~CLU/lib/useful' -spec word32 digest prog -opt -compile word32 digest prog
    plink -opt -o prog word32.o digest.o prog.o

With the JVM implementation:

    clu --lib libraries/word32 --lib libraries/digest prog.clu

`clu --check --lib word32.spc prog.clu` checks a program against the
interface alone. The `.spc` files are written for a 32-bit `int`; for a 64-bit
`int` write them again with `--int-bits=64`.

## Rosetta Code pages

Both libraries are published on Rosetta Code, as `Category:CLU word32` and
`Category:CLU digest`. The category page describes the library; its source is
on the discussion page (`Category talk:CLU word32`, `Category talk:CLU
digest`). Solutions name them with `{{libheader|CLU word32}}` and
`{{libheader|CLU digest}}`.

`scripts/make_library_page.py <name>` prints the wiki text of the category
page (`about.wiki`); `scripts/make_library_page.py --source <name>` prints the
discussion page with the source.
