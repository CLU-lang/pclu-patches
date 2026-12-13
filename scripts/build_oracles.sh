#!/bin/bash
# Builds three frozen PCLU "oracles" in the repository root:
#   oracle32        jon2allen/pclu master          (32-bit, -m32, gnu89)  <- semantic reference
#   oracle64-jon    jon2allen/pclu 64_bit_branch   (LP64)
#   oracle64-oclu   OpenCLU/pclu default           (LP64, gcc15 needs gnu17 + relaxed errors)
# Usage: build_oracles.sh [name...]   (default: all)
set -u
R=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$R/logs" "$R/deps"
cd "$R" || exit 1

# cc wrapper for OpenCLU (gcc 15 defaults to C23; the code base is C99-era)
mkdir -p "$R/deps/bin"
for c in cc gcc; do
  printf '#!/bin/sh\nexec /usr/bin/gcc -std=gnu17 -Wno-error=implicit-function-declaration -Wno-error=incompatible-pointer-types -Wno-error=int-conversion "$@"\n' > "$R/deps/bin/$c"
  chmod +x "$R/deps/bin/$c"
done

build_oracle32() {
  rm -rf oracle32 && git clone -q -b master https://github.com/jon2allen/pclu oracle32 || return 1
  # Local branch "oracle": use SSE2 instead of x87 floating point. With x87 excess
  # precision, _unparse_real (float mant; mant < 0.1) mis-scales e.g. 1.0, so that
  # f_form(1.0, 2, 3) yields "0.000". 64-bit builds use SSE and are unaffected.
  ( cd oracle32 && git checkout -q -b oracle &&
    files=$(git ls-files | grep -E '(^Makefile$|Makefile\.linux$|cc(opt|dbg)\.cmd\.linux$|^exe/plink$)') &&
    sed -i 's/-m32\b/-m32 -msse2 -mfpmath=sse/g' $files &&
    git -c user.name=oracle-build -c user.email=oracle@localhost commit -q -am "oracle: build 32-bit with -msse2 -mfpmath=sse (avoid x87 excess precision)" ) || return 1
  (cd oracle32 && export CLUHOME=$PWD && make all) > logs/oracle32.log 2>&1
}
build_oracle64_jon() {
  rm -rf oracle64-jon && git clone -q -b 64_bit_branch https://github.com/jon2allen/pclu oracle64-jon || return 1
  (cd oracle64-jon && export CLUHOME=$PWD && make all) > logs/oracle64-jon.log 2>&1
}
build_oracle64_oclu() {
  # OpenCLU expects libatomic_ops + gc 8.2.12 in $HOME/local; we use $R/deps as HOME for it.
  export HOME_OCLU="$R/deps"
  if [ ! -f "$HOME_OCLU/local/lib/libgc.a" ]; then
    ( set -e; mkdir -p "$HOME_OCLU/src"; cd "$HOME_OCLU/src"
      wget -q -nc https://github.com/bdwgc/libatomic_ops/releases/download/v7.10.0/libatomic_ops-7.10.0.tar.gz
      wget -q -nc https://github.com/bdwgc/bdwgc/releases/download/v8.2.12/gc-8.2.12.tar.gz
      tar xf libatomic_ops-7.10.0.tar.gz; tar xf gc-8.2.12.tar.gz
      (cd libatomic_ops-7.10.0 && ./configure -q --prefix="$HOME_OCLU/local" && make -s && make -s install)
      (cd gc-8.2.12 && ./configure -q --enable-static=yes --enable-shared=no --enable-threads=no --prefix="$HOME_OCLU/local" && make -s && make -s install)
    ) > logs/deps.log 2>&1 || return 1
  fi
  rm -rf oracle64-oclu && git clone -q https://github.com/OpenCLU/pclu oracle64-oclu || return 1
  (cd oracle64-oclu && export CLUHOME=$PWD HOME="$HOME_OCLU" PATH="$R/deps/bin:$PATH" && make && make test) > logs/oracle64-oclu.log 2>&1
}

targets=${*:-"oracle32 oracle64-jon oracle64-oclu"}
for t in $targets; do
  f=build_${t//-/_}
  ( $f ); rc=$?
  echo "$t: build exit $rc"
done

# record what was built
{
  echo "# PCLU oracles, built $(date -u +%Y-%m-%dT%H:%MZ) on $(. /etc/os-release; echo $PRETTY_NAME), $(gcc --version | head -n 1)"
  for d in oracle32 oracle64-jon oracle64-oclu; do
    [ -d "$d/.git" ] && echo "$d  $(git -C $d remote get-url origin)  $(git -C $d rev-parse --abbrev-ref HEAD)  $(git -C $d rev-parse HEAD)  upstream-base: $(git -C $d rev-parse origin/HEAD 2>/dev/null)  pclu: $(file -b $d/exe/pclu 2>/dev/null | cut -d, -f1)"
  done
} > ORACLES.txt
cat ORACLES.txt
