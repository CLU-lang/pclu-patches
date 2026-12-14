% CLU interface 1
% int-bits: 32
% interface-hash: sha256:60b290a0d9ebac4b317feebd6a09d7b72144cf923e1bbd4e466918500c5917e7

word32 = cluster is make, from_int, to_int, parse, unparse, from_bytes, byte, add, sub, mul, and, or, xor, not, shl, shr, rotl, rotr, lt, le, gt, ge, equal, similar, copy
    rep = any
    make = proc (hi: int, lo: int) returns (cvt) signals (overflow)
        end make
    from_int = proc (n: int) returns (cvt) signals (overflow)
        end from_int
    to_int = proc (w: cvt) returns (int) signals (overflow)
        end to_int
    parse = proc (s: string) returns (cvt) signals (bad_format)
        end parse
    unparse = proc (w: cvt) returns (string)
        end unparse
    from_bytes = proc (b3: int, b2: int, b1: int, b0: int) returns (cvt) signals (overflow)
        end from_bytes
    byte = proc (w: cvt, k: int) returns (int) signals (bounds)
        end byte
    add = proc (a: cvt, b: cvt) returns (cvt)
        end add
    sub = proc (a: cvt, b: cvt) returns (cvt)
        end sub
    mul = proc (a: cvt, b: cvt) returns (cvt)
        end mul
    and = proc (a: cvt, b: cvt) returns (cvt)
        end and
    or = proc (a: cvt, b: cvt) returns (cvt)
        end or
    xor = proc (a: cvt, b: cvt) returns (cvt)
        end xor
    not = proc (a: cvt) returns (cvt)
        end not
    shl = proc (a: cvt, n: int) returns (cvt) signals (negative_shift)
        end shl
    shr = proc (a: cvt, n: int) returns (cvt) signals (negative_shift)
        end shr
    rotl = proc (a: cvt, n: int) returns (cvt)
        end rotl
    rotr = proc (a: cvt, n: int) returns (cvt)
        end rotr
    lt = proc (a: cvt, b: cvt) returns (bool)
        end lt
    le = proc (a: cvt, b: cvt) returns (bool)
        end le
    gt = proc (a: cvt, b: cvt) returns (bool)
        end gt
    ge = proc (a: cvt, b: cvt) returns (bool)
        end ge
    equal = proc (a: cvt, b: cvt) returns (bool)
        end equal
    similar = proc (a: cvt, b: cvt) returns (bool)
        end similar
    copy = proc (a: cvt) returns (cvt)
        end copy
    end word32
