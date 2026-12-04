# -*- coding: utf-8 -*-
"""Full integrity check before deploying."""
import sys, io, os, re
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
import dllmeta
from dll_us import iter_entries
OUT=[]; say=lambda *a: OUT.append(" ".join(str(x) for x in a))
KANA = re.compile(r'(?![\u30fb\u30fc])[\u3040-\u309f\u30a0-\u30ff]')

ORIG = r"F:\WorkSpace\Yado2\backup\Assembly-CSharp.dll.orig"
NEW  = r"F:\WorkSpace\Yado2\build\Assembly-CSharp.dll"
Mo = dllmeta.load(ORIG); Mn = dllmeta.load(NEW)
do = open(ORIG,"rb").read(); dn = open(NEW,"rb").read()
uso = do[Mo.US_OFF:Mo.US_OFF+Mo.US_SIZE]; usn = dn[Mn.US_OFF:Mn.US_OFF+Mn.US_SIZE]

eo = list(iter_entries(uso)); en = list(iter_entries(usn))
say("DLL 条目 %d -> %d   偏移一致=%s" % (len(eo), len(en), [x[0] for x in eo] == [x[0] for x in en]))
say("US 大小 %d -> %d   文件 %d -> %d" % (Mo.US_SIZE, Mn.US_SIZE, len(do), len(dn)))
say("内嵌 NUL: 原 %d  新 %d" % (
    sum(1 for off,s,p,n,t in eo if "\x00" in s),
    sum(1 for off,s,p,n,t in en if "\x00" in s)))

CRIT = ["[音楽 ","[待","[待]","[立絵 ","[選択肢","[落","[退場]","[背景","[効果音 ",
        "[声 ","[スチル","[メッセージ枠"," p=左"," p=右"," p=中"]
bad = 0
for s in CRIT:
    a = uso.count(s.encode("utf-16-le")); b2 = usn.count(s.encode("utf-16-le"))
    if a != b2:
        bad += 1
        say("  TAG MISMATCH %r %d->%d" % (s, a, b2))
say("解析标签异常: %d / %d" % (bad, len(CRIT)))

left = [s for off,s,p,n,t in en if s and KANA.search(s)]
say("仍含假名 ldstr: %d（应为文件名/解析标签）" % len(left))
open(r"F:\WorkSpace\Yado2\work\integrity.txt","w",encoding="utf-8").write("\n".join(OUT))
