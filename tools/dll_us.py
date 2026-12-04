# -*- coding: utf-8 -*-
"""Read and rewrite the #US (user string) heap of Assembly-CSharp.dll.

ECMA-335 #US entry layout:  compressed-length | UTF-16 chars | terminal byte
The length counts the chars plus that terminal byte, so an entry of n bytes
holds (n-1) char bytes, i.e. (n-1)//2 code units.

An ldstr token stores the entry's byte offset in its low 24 bits, so rewriting a
string *in place* keeps every token valid as long as the new text is not longer
than the old entry.
"""
import struct

def read_entry(us, off):
    b = us[off]
    if b & 0x80 == 0: n, p = b, off + 1
    elif b & 0xC0 == 0x80: n, p = ((b & 0x3F) << 8) | us[off+1], off + 2
    else: n, p = ((b & 0x1F) << 24) | (us[off+1] << 16) | (us[off+2] << 8) | us[off+3], off + 4
    if n == 0:
        return '', p, n, off + 4 - off
    chars_len = n - 1
    s = us[p:p+chars_len].decode('utf-16-le', 'replace')
    return s, p, n, (p - off) + n

def iter_entries(us):
    i = 1
    out = []
    while i < len(us):
        try:
            s, p, n, total = read_entry(us, i)
        except Exception:
            break
        out.append((i, s, p, n, total))
        if total <= 0:
            break
        i += total
    return out

def enc_len(nbytes):
    if nbytes < 0x80: return 1
    if nbytes < 0x4000: return 2
    return 4

def encode_entry(text, allow_shorten_pad=True):
    raw = text.encode('utf-16-le')
    n = len(raw) + 1                      # chars + terminal byte
    return enc_len(n), n, raw
