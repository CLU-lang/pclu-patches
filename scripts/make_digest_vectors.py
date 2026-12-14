#!/usr/bin/env python3
"""Write the test messages of the digest library and the expected output.

Usage: make_digest_vectors.py [case dir]   (default: tests/units/digest_vectors)

Writes <case dir>/stdin.txt, one message per line, and expected.txt, the
output src.clu must print, computed here with hashlib, independently of CLU.
The messages are the test vectors of FIPS 180-2 and of RIPEMD-160, messages of
every length around the padding boundaries, and random printable messages
(fixed seed).
"""
import hashlib, os, random, string, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def messages(rng):
    ms = ["", "a", "abc", "message digest", "abcdefghijklmnopqrstuvwxyz", "Rosetta code", "Rosetta Code",
          "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
          "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789", "1234567890" * 8,
          "abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmnhijklmnoijklmnopjklmnopqklmnopqrlmnopqrsmnopqrst"
          "nopqrstu"]
    pattern = "The quick brown fox jumps over the lazy dog. "
    for n in list(range(52, 74)) + list(range(116, 132)) + [183, 184, 191, 192, 255, 256, 300]:
        ms.append((pattern * 8)[:n])
    letters = string.ascii_letters + string.digits + string.punctuation + " "
    for _ in range(25):
        ms.append("".join(rng.choice(letters) for _ in range(rng.randrange(1, 200))).strip())
    return ms


def lines(m):
    b = m.encode("ascii")
    out = [f"{len(b)} sha256 {hashlib.sha256(b).hexdigest()}",
           f"{len(b)} ripemd160 {hashlib.new('ripemd160', b).hexdigest()}"]
    for big in (True, False):
        padded_size = (len(b) + 8) // 64 * 64 + 64
        length = (8 * len(b)).to_bytes(8, "big" if big else "little")
        out.append(f"{len(b)} pad {padded_size} {length.hex()}")
    return out


def main():
    case = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tests", "units", "digest_vectors")
    ms = messages(random.Random(160))
    with open(os.path.join(case, "stdin.txt"), "w", newline="\n") as f:
        f.writelines(m + "\n" for m in ms)
    with open(os.path.join(case, "expected.txt"), "w", newline="\n") as f:
        f.writelines(line + "\n" for m in ms for line in lines(m))
    print(f"{len(ms)} messages")


if __name__ == "__main__":
    main()
