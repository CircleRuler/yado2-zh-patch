# -*- coding: utf-8 -*-
"""Byte-level in-place HUD patch for level2 / level3.

Every target string is exactly the same byte length in Japanese and in
Chinese (2 CJK chars + one ASCII space, 3 bytes each = 7 bytes), so the
replacement never changes an object size, never changes a file offset and
never changes the total file size.  No UnityPy, no re-serialisation.
"""
import sys, io, os, struct
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ORIG  = r"F:\WorkSpace\Yado2\backup"
BUILD = r"F:\WorkSpace\Yado2\build"

TABLE = {
    "資 金": "资 金",
    "戦 力": "战 力",
    "評 判": "评 价",
    "客 室": "客 房",
    "料 理": "料 理",
    "情 報": "情 报",
}

def patch(name):
    src = os.path.join(ORIG, name + ".orig")
    raw = bytearray(open(src, "rb").read())
    orig_size = len(raw)
    applied = []
    for jp, cn in TABLE.items():
        a = jp.encode("utf-8")
        b = cn.encode("utf-8")
        assert len(a) == len(b), (jp, len(a), len(b))
        idx = raw.find(a)
        while idx >= 0:
            # 必须是独立 NUL 结尾字符串：前一 int32 长度 == 字节长，后面紧跟 0
            n = struct.unpack_from("<I", raw, idx - 4)[0] if idx >= 4 else -1
            assert n == len(a), (jp, idx, n)
            assert raw[idx + len(a)] == 0, (jp, idx)
            raw[idx:idx + len(a)] = b
            applied.append((jp, cn, idx))
            idx = raw.find(a, idx + 1)
    assert len(raw) == orig_size, "size changed!"
    out = os.path.join(BUILD, name)
    open(out, "wb").write(bytes(raw))
    return orig_size, applied

for name in ("level2", "level3"):
    size, applied = patch(name)
    print("%s: %d bytes (unchanged), %d strings" % (name, size, len(applied)))
    for jp, cn, off in applied:
        print("   @%5d  %s -> %s" % (off, jp, cn))
