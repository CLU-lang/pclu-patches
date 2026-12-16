#!/bin/bash
# Compile one CLU source file with a PCLU oracle and run it in the current directory.
# Usage: pclu_run.sh <oracle> <file.clu> [program arguments...]
#   e.g. pclu_run.sh oracle32 hello.clu
# Equate files (*.equ) next to the source are copied along for # include.
# Tries the same compile flags as run_corpus.py, in the same order.
# Exits 125 (after printing the compiler output) if the program does not compile.
set -u
R=$(cd "$(dirname "$0")/.." && pwd)
o=$1; src=$(realpath "$2"); shift 2
[ -x "$R/$o/exe/pclu" ] || { echo "pclu_run.sh: no oracle '$o' in $R" >&2; exit 125; }
export CLUHOME=$R/$o
if [ "$o" = oracle64-oclu ]; then export HOME=$R/deps PATH=$R/deps/bin:$PATH; fi
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
cp "$src" "$w/src.clu"
# Equate files next to the source, for "# include".
for f in "$(dirname "$src")"/*.equ; do [ -f "$f" ] && cp "$f" "$w/"; done
for flags in "" "-spec src" "-merge ~CLU/lib/misc -spec src" \
             "-merge ~CLU/lib/misc -merge ~CLU/lib/useful -spec src" \
             "-merge ~CLU/lib/misc -merge ~CLU/lib/useful -merge ~CLU/lib/lowlev -spec src"; do
  rm -f "$w/src.o" "$w/prog"
  # $flags is unquoted on purpose (word splitting); pclu expands ~CLU itself.
  (cd "$w" && "$CLUHOME/exe/pclu" $flags -opt -compile src &&
     "$CLUHOME/exe/plink" -opt -o prog src.o) >> "$w/compile.log" 2>&1
  [ -x "$w/prog" ] && break
done
[ -x "$w/prog" ] || { cat "$w/compile.log" >&2; exit 125; }
"$w/prog" "$@"
