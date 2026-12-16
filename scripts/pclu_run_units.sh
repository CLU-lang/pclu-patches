#!/bin/bash
# Compile a CLU program that consists of several units with a PCLU oracle and run it in the
# current directory.
# Usage: pclu_run_units.sh <oracle> <case dir> [program arguments...]
#   e.g. pclu_run_units.sh oracle32 tests/units/mutual_clusters
# The case directory holds the program src.clu and the library units lib/*.clu. Equate
# files (*.equ) in both places are made available for "# include".
# All units are compiled in one session: first the specifications of all of them are taken
# ("-spec"), so that the units can use each other in any order, then they are compiled.
# Tries the same libraries as pclu_run.sh, in the same order.
# Exits 125 (after printing the compiler output) if the program does not compile.
# If CLU_RUN_SECONDS names a file, the seconds the program ran (compiling not included) are
# written to it.
set -u
R=$(cd "$(dirname "$0")/.." && pwd)
o=$1; case=$(realpath "$2"); shift 2
[ -x "$R/$o/exe/pclu" ] || { echo "pclu_run_units.sh: no oracle '$o' in $R" >&2; exit 125; }
[ -f "$case/src.clu" ] || { echo "pclu_run_units.sh: no src.clu in $case" >&2; exit 125; }
export CLUHOME=$R/$o
if [ "$o" = oracle64-oclu ]; then export HOME=$R/deps PATH=$R/deps/bin:$PATH; fi
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
names=""; objects=""
for f in "$case"/lib/*.clu; do
  [ -f "$f" ] || continue
  n=$(basename "$f" .clu)
  [ "$n" = src ] && { echo "pclu_run_units.sh: a library unit cannot be named src" >&2; exit 125; }
  cp "$f" "$w/"; names="$names $n"; objects="$objects $n.o"
done
cp "$case/src.clu" "$w/"; names="$names src"; objects="$objects src.o"
for f in "$case"/*.equ "$case"/lib/*.equ; do [ -f "$f" ] && cp "$f" "$w/"; done
for flags in "" "-merge ~CLU/lib/misc" "-merge ~CLU/lib/misc -merge ~CLU/lib/useful" \
             "-merge ~CLU/lib/misc -merge ~CLU/lib/useful -merge ~CLU/lib/lowlev"; do
  (cd "$w" && rm -f $objects prog &&
     "$CLUHOME/exe/pclu" $flags -spec $names -opt -compile $names &&
     "$CLUHOME/exe/plink" -opt -o prog $objects) >> "$w/compile.log" 2>&1
  [ -x "$w/prog" ] && break
done
[ -x "$w/prog" ] || { cat "$w/compile.log" >&2; exit 125; }
if [ -n "${CLU_RUN_SECONDS:-}" ]; then
  t0=$(date +%s.%N)
  "$w/prog" "$@"; rc=$?
  t1=$(date +%s.%N)
  echo "$t0 $t1" | awk '{ printf "%.3f\n", $2 - $1 }' > "$CLU_RUN_SECONDS"
  exit $rc
fi
"$w/prog" "$@"
