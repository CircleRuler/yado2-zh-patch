# -*- coding: utf-8 -*-
"""Translate only the DLL strings that are DISPLAY text.

The scenario parser matches literal keywords such as "[音楽 ", "[待", "[選択肢",
" p=左", "退場". Translating those makes every tag in every scenario stop
matching, and the story stalls at the first tag it cannot parse.

So a string is skipped when it looks like a parser keyword rather than prose:
  * starts with "[" (a tag opener)
  * starts with a space (an attribute fragment such as " p=左")
  * starts with a bare keyword stem (立絵/退場/背景/声/音楽/効果音/選択肢/待/落)
  * is a file name or a path fragment
  * contains no spaces and no punctuation at all and is very short
"""
import sys, io, os, re, json
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
import ildump as M
from dll_us import iter_entries

UI = r"F:\WorkSpace\Yado2\work\ui"
KANA = re.compile("[\\u3040-\\u309f\\u30a0-\\u30ff]")
CJK = re.compile("[\\u4e00-\\u9fff]")

STEMS = ("立絵", "退場", "背景", "声", "音楽", "効果音", "選択肢", "待", "落",
         "スチル", "ループ声", "ループ効果音", "無背景", "jump", "cm", "er")

def is_keyword(s):
    if not s:
        return True
    if s[0] in "[ \u3000":          # tag opener or attribute fragment
        return True
    if s.startswith(STEMS):
        return True
    if s.endswith(".ogg") or s.endswith(".txt") or s.endswith(".png") or s.endswith(".dat"):
        return True
    if "/" in s or "\\" in s:
        return True
    # pure ascii/punctuation keywords only: f= , true , 50_ap ...
    # (\w would also match Japanese, which is exactly what we must keep)
    if re.fullmatch(r"[A-Za-z0-9_.= ]{1,8}", s):
        return True
    return False

def main():
    data = open(r"F:\WorkSpace\Yado2\backup\Assembly-CSharp.dll.orig", "rb").read()
    us = data[M.US_OFF:M.US_OFF + M.US_SIZE]
    entries = iter_entries(us)
    cap = {s: (off, total) for off, s, p, n, total in entries}

    raw_table = {}
    for line in open(os.path.join(UI, "dll_final2.tsv"), encoding="utf-8"):
        p = line.rstrip(chr(10)).split(chr(9))
        if len(p) >= 4 and p[0] != "src" and p[2] == "ok":
            raw_table[p[0]] = p[1]
    raw_table["Hシーン"] = "H场景"
    raw_table["エンディング"] = "结局"

    keep, drop = {}, {}
    for jp, cn in raw_table.items():
        if is_keyword(jp):
            drop[jp] = cn
        else:
            keep[jp] = cn

    json.dump(keep, open(os.path.join(UI, "dll_safe.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(drop, open(os.path.join(UI, "dll_dropped.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    io.open(os.path.join(UI, "_split.txt"), "w", encoding="utf-8").write(chr(10).join([
        "keep (display text): %d" % len(keep),
        "drop (parser / file): %d" % len(drop),
        "",
        "--- dropped sample ---",
] + [repr(x) for x in list(drop)[:30]]))
    print("keep", len(keep), "drop", len(drop))

if __name__ == "__main__":
    main()
