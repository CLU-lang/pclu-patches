#!/bin/bash
# Builds three frozen PCLU "oracles" in the repository root:
#   oracle32        jon2allen/pclu master          (32-bit, -m32, gnu89)  <- semantic reference
#   oracle64-jon    jon2allen/pclu 64_bit_branch   (LP64)  <- 64-bit reference
#   oracle64-oclu   OpenCLU/pclu default           (LP64, gcc15 needs gnu17 + relaxed errors)
# The sources are cloned from mirrors of these repositories in the CLU-lang
# organization (see clone_mirror below); the originals stay reachable as "upstream".
# Usage: build_oracles.sh [name...]   (default: all)
set -u
# Other work may share this machine: cap memory and run at low priority.
ulimit -v 4000000
renice -n 10 $$ > /dev/null
R=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$R/logs" "$R/deps"
cd "$R" || exit 1

# cc wrapper for OpenCLU (gcc 15 defaults to C23; the code base is C99-era)
mkdir -p "$R/deps/bin"
for c in cc gcc; do
  printf '#!/bin/sh\nexec /usr/bin/gcc -std=gnu17 -Wno-error=implicit-function-declaration -Wno-error=incompatible-pointer-types -Wno-error=int-conversion "$@"\n' > "$R/deps/bin/$c"
  chmod +x "$R/deps/bin/$c"
done

# clone_mirror DIR MIRROR BRANCH UPSTREAM: replaces DIR with a clone of BRANCH from the
# mirror CLU-lang/MIRROR and adds UPSTREAM, the original repository, as the remote
# "upstream" (BRANCH only). Cloning needs no credentials. A credential helper for
# pushing to the mirror, if any, is taken from $GIT_CREDENTIAL or else from the
# checkout being replaced, and it is set in the new checkout only.
clone_mirror() {
  local d=$1 m=$2 b=$3 u=$4 helper cred=()
  helper=${GIT_CREDENTIAL:-$(git -C "$d" config --local --get credential.helper 2>/dev/null)}
  [ -n "$helper" ] && cred=(-c "credential.helper=$helper")
  rm -rf "$d" && git clone -q "${cred[@]}" -b "$b" "https://github.com/CLU-lang/$m" "$d" &&
    git -C "$d" remote add -t "$b" upstream "$u"
}

build_oracle32() {
  clone_mirror oracle32 pclu-mirror-jon2allen master https://github.com/jon2allen/pclu || return 1
  # Local branch "oracle" = master + oracle-patches/oracle32/*.patch: SSE2 instead of
  # x87 floating point, int arithmetic as specified by the CLU reference manual, bit
  # operations that work as documented, and fixes of the library and the compiler
  # (see docs/pclu-notes.md). The patches are based on master 8951bc7.
  ( cd oracle32 && git checkout -q -b oracle 8951bc71cab3ca5dcf3f4ab66d19de4f26afb1b2 &&
    git -c user.name=oracle-build -c user.email=oracle@localhost am -q "$R"/oracle-patches/oracle32/*.patch ) || return 1
  (cd oracle32 && export CLUHOME=$PWD && make all) > logs/oracle32.log 2>&1
}
build_oracle64_jon() {
  clone_mirror oracle64-jon pclu-mirror-jon2allen 64_bit_branch https://github.com/jon2allen/pclu || return 1
  # Local branch "oracle" = 64_bit_branch 8d10308 + oracle-patches/oracle64-jon/*.patch:
  # the patches of oracle32 except the 32-bit build flags, ported to the 64-bit branch.
  ( cd oracle64-jon && git checkout -q -b oracle 8d1030837cb17d1c440c1b32cf2f6d4cf51f5a1a &&
    git -c user.name=oracle-build -c user.email=oracle@localhost am -q "$R"/oracle-patches/oracle64-jon/*.patch ) || return 1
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
  clone_mirror oracle64-oclu pclu-mirror-openclu default https://github.com/OpenCLU/pclu || return 1
  # Local branch "oracle" = default 5211b19 + oracle-patches/oracle64-oclu/*.patch: the
  # patches of oracle32 except the 32-bit build flags, rewritten for OpenCLU's sources,
  # plus the 64-bit range for leastint, maxint and sqrtmax.
  ( cd oracle64-oclu && git checkout -q -b oracle 5211b19eab2aa77698a26ec5d95ccfbd3f0206bc &&
    git -c user.name=oracle-build -c user.email=oracle@localhost am -q "$R"/oracle-patches/oracle64-oclu/*.patch ) || return 1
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
  # upstream-base: the upstream commit the local patches (if any) are based on
  for d in oracle32:master oracle64-jon:64_bit_branch oracle64-oclu:HEAD; do
    b=${d#*:}; d=${d%%:*}
    [ -d "$d/.git" ] && echo "$d  $(git -C $d remote get-url origin)  $(git -C $d rev-parse --abbrev-ref HEAD)  $(git -C $d rev-parse HEAD)  upstream-base: $(git -C $d merge-base HEAD origin/$b 2>/dev/null)  pclu: $(file -b $d/exe/pclu 2>/dev/null | cut -d, -f1)"
  done
} > ORACLES.txt
cat ORACLES.txt
