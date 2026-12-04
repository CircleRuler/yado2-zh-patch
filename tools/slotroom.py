# -*- coding: utf-8 -*-
"""Verify the current title and how much room is left in the slot."""
import sys, os
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
import dllmeta

BUILD = r"F:\WorkSpace\Yado2\build\Assembly-CSharp.dll"
SLOT  = 0xa8fc
M = dllmeta.load(BUILD)
d = open(BUILD, "rb").read()
us = d[M.US_OFF:M.US_OFF + M.US_SIZE]

b = us[SLOT]
lh = 1 if (b & 0x80) == 0 else (2 if (b & 0xC0) == 0x80 else 4)
n = us[SLOT:]
n = b if lh == 1 else (((b & 0x3F) << 8) | us[SLOT+1] if lh == 2 else None)
cap = n - 1
chars = cap // 2
cur = us[SLOT+lh:SLOT+lh+cap].decode("utf-16-le", "replace")

print("当前标题 = %r" % cur)
print("槽位 0x%04x: 长度头=%d, 字符区=%d字节=%d字" % (SLOT, n, cap, chars))
print("已用 %d 字, 空余 %d 字" % (len(cur.rstrip()), chars - len(cur.rstrip())))
print()
print("候选（都不改长度头、不改 ldstr）：")
for c in ["精翻完整版1.0", "冒险者之宿２精翻完整版1.0",
          "冒险者之宿２ 精翻完整版1.0", "冒险者之宿２精翻完整版"]:
    used = len(c)
    print("  %s %2d字/%2dB  余%d字  %r" % (
        "OK  " if used <= chars else "超  ", used, used*2, chars-used, c))
