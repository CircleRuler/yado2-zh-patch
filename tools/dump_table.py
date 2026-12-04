# -*- coding: utf-8 -*-
"""Export all #US translations as a readable side-by-side list."""
import sys, io, os, json
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
import dllmeta
from dll_us import iter_entries

ROOT = r"F:\WorkSpace\Yado2"
UI   = os.path.join(ROOT, "work", "ui")
ORIG = os.path.join(ROOT, "backup", "Assembly-CSharp.dll.orig")

table = {}
for name in ("dll_safe.json", "dll_new.json", "dll_fix3.json"):
    q = os.path.join(UI, name)
    if os.path.exists(q):
        table.update(json.load(open(q, encoding="utf-8")))

M = dllmeta.load(ORIG)
d = open(ORIG, "rb").read()
us = d[M.US_OFF:M.US_OFF + M.US_SIZE]
cap = {s: (off, p, n) for off, s, p, n, t in iter_entries(us)}

lines = []
lines.append("Yado2 UI 译文总表  （共 %d 条）" % len(table))
lines.append("=" * 100)
lines.append("%-4s %-6s %-2s %-46s %s" % ("#", "偏移", "容", "日文原文", "简体中文"))
lines.append("-" * 100)
n = 0
missing = []
for jp, cn in table.items():
    if jp not in cap:
        missing.append(jp); continue
    off, p, ln = cap[jp]
    chars = (ln - 1) // 2
    n += 1
    sj = jp.replace("\n", "\\n").replace("\t", " ")
    sc = cn.replace("\n", "\\n").replace("\t", " ")
    flag = "" if len(cn) <= chars else "  <<超长"
    lines.append("%-4d 0x%04x %-2d %-46s %s%s" % (n, off, chars, sj[:46], sc, flag))
lines.append("-" * 100)
lines.append("合计 %d 条；不在堆中 %d 条" % (n, len(missing)))
for m in missing:
    lines.append("   [不在堆] %r" % m)

out = os.path.join(ROOT, "UI译文总表.txt")
open(out, "w", encoding="utf-8").write("\n".join(lines))
print("wrote %s  (%d entries)" % (out, n))
