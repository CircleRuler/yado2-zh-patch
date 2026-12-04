# -*- coding: utf-8 -*-
"""Verify heap integrity after rewriting the title slots in place."""
import sys, io, os, re
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
import dllmeta
from dll_us import iter_entries
from dncil.cil.body import CilMethodBody
OUT=[]; say=lambda *a: OUT.append(" ".join(str(x) for x in a))

ORIG = r"F:\WorkSpace\Yado2\backup\Assembly-CSharp.dll.orig"
NEW  = r"F:\WorkSpace\Yado2\build\Assembly-CSharp.dll"
Mo = dllmeta.load(ORIG); Mn = dllmeta.load(NEW)
do = open(ORIG,"rb").read(); dn = open(NEW,"rb").read()
uo = do[Mo.US_OFF:Mo.US_OFF+Mo.US_SIZE]; un = dn[Mn.US_OFF:Mn.US_OFF+Mn.US_SIZE]
eo = list(iter_entries(uo)); en = list(iter_entries(un))
say("条目 %d -> %d  偏移一致=%s" % (len(eo), len(en), [x[0] for x in eo]==[x[0] for x in en]))
say("US %d -> %d   文件 %d -> %d" % (len(uo), len(un), len(do), len(dn)))
say("内嵌NUL: 原%d 新%d" % (sum(1 for off,s,p,n,t in eo if "\x00" in s),
                              sum(1 for off,s,p,n,t in en if "\x00" in s)))

CRIT = ["[音楽 ","[待","[待]","[立絵 ","[選択肢","[落","[退場]","[背景","[効果音 "," p=左"," p=右"," p=中"]
bad = sum(1 for s in CRIT if uo.count(s.encode("utf-16-le")) != un.count(s.encode("utf-16-le")))
say("解析标签异常: %d / %d" % (bad, len(CRIT)))

# 所有 ldstr 可解析
tot=0; fail=0
for m in Mn.md.MethodDef.rows:
    if not m.Rva: continue
    try: body = CilMethodBody(Mn.R(Mn.rva2off(m.Rva)))
    except Exception: continue
    for ins in body.instructions:
        if getattr(ins.opcode,"name","") != "ldstr": continue
        tot += 1
        off = ins.operand.value & 0xFFFFFF
        if off >= Mn.US_SIZE: fail += 1
say("ldstr %d 个，越界 %d" % (tot, fail))

def entry(us, off):
    b = us[off]
    if b & 0x80 == 0: lh, n = 1, b
    elif b & 0xC0 == 0x80: lh, n = 2, ((b & 0x3F) << 8) | us[off+1]
    else: lh, n = 4, ((b & 0x1F) << 24) | (us[off+1] << 16) | (us[off+2] << 8) | us[off+3]
    return us[off+lh:off+lh+n-1].decode("utf-16-le","replace")

say("")
say("=== 6 个标题槽位现值 ===")
for off in (0x3634,0xa88a,0xa8a0,0xa8be,0xa8de,0xa8fc):
    say("  0x%04x %r" % (off, entry(un, off)))
open(r"F:\WorkSpace\Yado2\work\titlevfy.txt","w",encoding="utf-8").write("\n".join(OUT))
