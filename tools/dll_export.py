# -*- coding: utf-8 -*-
"""Export the DLL UI strings that are actually shown to the player."""
import sys, io, os, json, re, collections
sys.path.insert(0, r"F:\\WorkSpace\\Yado2\\tools")
import ildump as M
from dll_us import iter_entries
from dncil.cil.body import CilMethodBody

ORIG = r"F:\\WorkSpace\\Yado2\\backup\\Assembly-CSharp.dll.orig"
OUT = r"F:\\WorkSpace\\Yado2\\work\\ui"

KANA = re.compile("[\\u3040-\\u309f\\u30a0-\\u30ff]")
CJK = re.compile("[\\u4e00-\\u9fff]")
# strings that are code, paths, regex or engine config - never displayed
NOISE = re.compile(r"^[\\s\\x00-\\x7f]*$")
PATHLIKE = re.compile(r"[/\\\\]")
REGEXISH = re.compile(r"[\\\\(\\)\\[\\]\\{\\}\\|\\*\\+\\?\\^\\$]")

data = open(ORIG, "rb").read()
us = data[M.US_OFF:M.US_OFF + M.US_SIZE]
entries = iter_entries(us)
cap = {s: (off, total) for off, s, p, n, total in entries}

def budget(total):
    for lh in (1, 2, 4):
        n = total - lh
        if n >= 1:
            chars = (n - 1) // 2
            v = chars * 2 + 1
            need = 1 if v < 0x80 else (2 if v < 0x4000 else 4)
            if need <= lh and v + lh <= total:
                return chars
    return 0

rows = M.md.MethodDef.rows
type_of = {}
for t in M.md.TypeDef.rows:
    for mm in t.MethodList:
        if mm.row is not None:
            type_of[str(mm.row.Name)] = str(t.TypeName)

owner = {}
for m in rows:
    if not m.Rva:
        continue
    try:
        body = CilMethodBody(M.R(M.rva2off(m.Rva)))
    except Exception:
        continue
    for ins in body.instructions:
        if getattr(ins.opcode, "name", str(ins.opcode)) != "ldstr":
            continue
        try:
            s = M.read_us(ins.operand.value)
        except Exception:
            continue
        if s:
            owner.setdefault(s, set()).add(type_of.get(str(m.Name), "?") + "::" + str(m.Name))

recs = []
skipped = collections.Counter()
for s, ow in owner.items():
    if not (KANA.search(s) or CJK.search(s)):
        skipped["no japanese"] += 1
        continue
    if s not in cap:
        skipped["not in heap"] += 1
        continue
    if PATHLIKE.search(s):
        skipped["path"] += 1
        continue
    if REGEXISH.search(s) and not KANA.search(s):
        skipped["regex"] += 1
        continue
    off, total = cap[s]
    recs.append((off, total, budget(total), sorted(ow), s))
recs.sort()

TR = chr(9)
NL = chr(10)
with open(os.path.join(OUT, "dll_strings.tsv"), "w", encoding="utf-8", newline="") as f:
    f.write(TR.join(["heap_offset","entry_bytes","budget_chars","src_len","owners","text"]) + NL)
    for off, total, bud, ow, s in recs:
        safe = s.replace(chr(9), " ").replace(chr(10), " ").replace(chr(13), " ")
        f.write(TR.join([str(off), str(total), str(bud), str(len(s)), ";".join(ow[:2]), safe]) + NL)

json.dump({s: "" for _, _, _, _, s in recs},
          open(os.path.join(OUT, "dll_table.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

print("exported:", len(recs), flush=True)
print("skipped:", dict(skipped), flush=True)
tight = [r for r in recs if r[2] < len(r[4])]
print("budget < source len:", len(tight), flush=True)
for r in tight[:6]:
    print("   ", repr(r[4]), "len", len(r[4]), "budget", r[2], flush=True)
