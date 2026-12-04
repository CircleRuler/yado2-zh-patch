# -*- coding: utf-8 -*-
"""Gallery labels must also be padded with spaces, not NUL, for the same
reason as everywhere else: a NUL inside the character range is part of the
string and stops TextMeshPro from drawing anything after it.

Written by heap offset because the table keys for these entries do not match
the raw heap text.
"""
import sys, io, os
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
import dllmeta
from dll_us import iter_entries

DLL = r"F:\WorkSpace\Yado2\build\Assembly-CSharp.dll"

LABELS = [
    (0xadb0, "调戏1"), (0xadb8, "调戏2"),
    (0xae16, "伺候1"), (0xae1e, "伺候2"),
    (0x48f2, "插入1"), (0x492e, "插入2"), (0xae26, "插入3"), (0xae2e, "插入4"),
    (0xadc0, "野合1"), (0xadc8, "野合2"), (0xae36, "野合3"),
    (0xadd0, "店内奉1"), (0xaddc, "店内奉2"), (0xade8, "店内奉3"),
    (0xadf4, "店内奉4"), (0xae3e, "店内奉5"), (0xae4a, "店内奉6"),
    (0x4a84, "卖春1"), (0x4ac0, "卖春2"), (0x4afc, "卖春3"),
    (0xae00, "卖春4"), (0xae56, "卖春5"), (0xae5e, "卖春6"),
    (0xae66, "纯爱1"), (0xae76, "纯爱2"),
]

M = dllmeta.load(DLL)
d = bytearray(open(DLL, "rb").read())
us = bytes(d[M.US_OFF:M.US_OFF + M.US_SIZE])

applied, failed = 0, []
for off, cn in LABELS:
    b = us[off]
    if b & 0x80 == 0:   lh, n = 1, b
    elif b & 0xC0 == 0x80: lh, n = 2, ((b & 0x3F) << 8) | us[off+1]
    else: lh, n = 4, ((b & 0x1F) << 24) | (us[off+1] << 16) | (us[off+2] << 8) | us[off+3]
    cap = n - 1
    raw = cn.encode("utf-16-le")
    if len(raw) > cap:
        failed.append((off, cn, len(raw), cap)); continue
    base = M.US_OFF + off + lh
    d[base:base+len(raw)] = raw
    for k in range(base + len(raw), base + cap, 2):
        d[base + k - base] = 0x20
        d[k + 1] = 0x00
    applied += 1

with open(DLL, "r+b") as f:
    f.seek(0); f.write(bytes(d)); f.truncate()

# 复核
us2 = bytes(d[M.US_OFF:M.US_OFF + M.US_SIZE])
bad = 0
for off, cn in LABELS:
    b = us2[off]
    if b & 0x80 == 0:   lh, n = 1, b
    elif b & 0xC0 == 0x80: lh, n = 2, ((b & 0x3F) << 8) | us2[off+1]
    else: lh, n = 4, ((b & 0x1F) << 24) | (us2[off+1] << 16) | (us2[off+2] << 8) | us2[off+3]
    s = us2[off+lh:off+lh+n-1].decode("utf-16-le", "replace")
    if "\x00" in s:
        bad += 1
print("labels applied=%d  still-with-NUL=%d  failed=%d" % (applied, bad, len(failed)))
for f in failed:
    print("   FAIL", f)
print("file size %d (unchanged)" % len(d))
