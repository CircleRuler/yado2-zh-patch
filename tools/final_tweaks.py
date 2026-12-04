# -*- coding: utf-8 -*-
"""Finishing touches.  Run LAST, after ui_apply.py and dll_labels.py, because
those two rebuild their outputs from the original files.

  1. window title: only the ぱっち２ 結合済 literal -> 精翻完整版
  2. 无法进入 -> 不去添加  (medicine popup, resources.assets)

Title
-----
VersionManager::GetTitleStr selects one literal per patch state.  Earlier this
script re-pointed all seven ldstr operands at one shared string, which is risky:
several unrelated states would then share a single literal.  Now only the one
literal that actually appears is rewritten and no operand is touched, so the
switch keeps its shipped behaviour and every other branch stays Japanese.

    slot 0xa8fc = 31 bytes = 1-byte header + 30 bytes = 15 characters
    精翻完整版 is 5 characters, the remaining 10 units are spaces.
    The length header stays 31, so the heap layout cannot shift.
"""
import sys, os, struct
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
import dllmeta
import UnityPy

ROOT  = r"F:\WorkSpace\Yado2"
DLL   = os.path.join(ROOT, "build", "Assembly-CSharp.dll")
ASS   = os.path.join(ROOT, "build", "resources_ui.dll")

TITLE   = "冒险者之宿２ 精翻完整版1.0"
SLOT    = 0xa8fc
NEW_TXT = "不去添加"

def patch_title():
    M = dllmeta.load(DLL)
    d = bytearray(open(DLL, "rb").read())
    us = bytes(d[M.US_OFF:M.US_OFF + M.US_SIZE])
    n = us[SLOT]
    if n & 0x80:
        raise SystemExit("slot does not use a 1-byte header")
    cap = n - 1
    chars = cap // 2
    if len(TITLE) > chars:
        raise SystemExit("title %d chars > slot %d" % (len(TITLE), chars))
    body = TITLE + " " * (chars - len(TITLE))
    base = M.US_OFF + SLOT
    d[base] = n
    d[base+1:base+1+cap] = body.encode("utf-16-le")
    with open(DLL, "r+b") as f:
        f.seek(0); f.write(bytes(d)); f.truncate()
    print("title -> %r at 0x%04x (%d chars in %d-char slot, header %d unchanged)"
          % (TITLE, SLOT, len(TITLE), chars, n))

def patch_assets():
    env = UnityPy.load(ASS)
    hit = 0
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        try: raw = bytearray(obj.get_raw_data())
        except Exception: continue
        size0 = len(raw)
        k = raw.rfind(b"\x00\x00\x80\x3f")
        if k < 0 or k + 8 > len(raw):
            continue
        ln = struct.unpack_from("<I", raw, k + 4)[0]
        if not (2 <= ln <= 400) or k + 8 + ln > len(raw):
            continue
        try: s = raw[k+8:k+8+ln].decode("utf-8")
        except UnicodeDecodeError: continue
        if s not in ("无法进入", NEW_TXT, "入れない"):
            continue
        if s == NEW_TXT:
            hit += 1
            continue
        b = NEW_TXT.encode("utf-8")
        if len(b) > ln:
            raise SystemExit("text too long for slot")
        raw[k+8:k+8+len(b)] = b
        for p in range(k + 8 + len(b), k + 8 + ln):
            raw[p] = 0x20
        assert len(raw) == size0
        obj.set_raw_data(bytes(raw)); hit += 1
    data = env.files[ASS].save()
    open(ASS, "wb").write(data)
    print("medicine popup -> %r  (%d fields)" % (NEW_TXT, hit))

patch_title()
patch_assets()
