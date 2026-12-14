% CLU interface 1
% int-bits: 32
% interface-hash: sha256:ef76cdbb172a94d3c37c0d95a378b37eec7cdee0daf795b5e262cca3355bfec6

digest = cluster is sha256, ripemd160, pad, hex, string_bytes
    rep = any
    sha256 = proc (msg: array[int]) returns (array[int])
        end sha256
    ripemd160 = proc (msg: array[int]) returns (array[int])
        end ripemd160
    pad = proc (msg: array[int], big_endian: bool) returns (array[int])
        end pad
    hex = proc (b: array[int]) returns (string)
        end hex
    string_bytes = proc (s: string) returns (array[int])
        end string_bytes
    end digest
