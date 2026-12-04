# -*- coding: utf-8 -*-
"""Apply ALL UI translations.

  resources_final.dll        + TMP table   -> build/resources_ui.dll
  backup/Assembly-CSharp.dll.orig + #US table -> build/Assembly-CSharp.dll

TMP fields: text is the object's LAST field,
    ... 00 00 80 3f | int32 len | UTF-8 | padding
and the padding MUST be spaces (0x20), never NUL: the length header keeps its
original value, so a NUL inside the character range becomes part of the string
and TextMeshPro stops drawing at it -- that silently ate every text appended to
the same label, e.g. the item count line.

Two detectors are needed because the serialiser aligns to 4 bytes:
  pass 1  int32 prefix == byte length AND a trailing NUL
  pass 2  text is the last field (<=8 NULs to the end of the object)

#US heap: entries are addressed by TEXT and written in place, padding with
spaces for the same reason.  The length header is never touched, so every
ldstr offset stays valid and the file size never changes.
"""
import sys, io, os, re, json, struct
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
import UnityPy
import dllmeta
from dll_us import iter_entries

ROOT = r"F:\WorkSpace\Yado2"
UI   = os.path.join(ROOT, "work", "ui")
SRC  = os.path.join(ROOT, "build", "resources_final.dll")
OUT  = os.path.join(ROOT, "build", "resources_ui.dll")
ORIGD = os.path.join(ROOT, "backup", "Assembly-CSharp.dll.orig")
OUTD  = os.path.join(ROOT, "build", "Assembly-CSharp.dll")

# ---------------------------------------------------------------- tables
def load_tmp():
    t = {}
    p = os.path.join(UI, "tmp_out.tsv")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            c = line.rstrip("\n").split("\t")
            if len(c) >= 3 and c[0] != "src" and c[2] == "ok":
                t[c[0]] = c[1]
    for name in ("tmp_fixes.json", "tmp_fixes2.json", "tmp_new.json",
                 "tmp_new2.json", "tmp_new3.json"):
        q = os.path.join(UI, name)
        if os.path.exists(q):
            t.update(json.load(open(q, encoding="utf-8")))
    return t

def load_dll():
    t = {}
    for name in ("dll_safe.json", "dll_new.json", "dll_fix3.json"):
        q = os.path.join(UI, name)
        if os.path.exists(q):
            t.update(json.load(open(q, encoding="utf-8")))
    return t

# ---------------------------------------------------------------- TMP
def patch_tmp():
    table = load_tmp()
    env = UnityPy.load(SRC)
    hit, toobig, changed = {}, [], 0
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        try: raw = bytearray(obj.get_raw_data())
        except Exception: continue
        size0 = len(raw)
        touched = False

        # pass 1
        for jp, cn in table.items():
            if not cn or jp == cn: continue
            a = jp.encode("utf-8"); b = cn.encode("utf-8")
            if len(b) > len(a):
                if a in raw: toobig.append((jp, len(a), len(b)))
                continue
            i = raw.find(a)
            while i >= 0:
                e = i + len(a)
                if (e < len(raw) and raw[e] == 0 and i >= 4
                        and struct.unpack_from("<I", raw, i-4)[0] == len(a)):
                    raw[i:e] = b + b"\x20" * (len(a) - len(b))
                    hit[jp] = hit.get(jp, 0) + 1; touched = True
                i = raw.find(a, i + 1)

        # pass 2
        n = len(raw)
        cand = []
        for i in range(4, n):
            ln = struct.unpack_from("<I", raw, i-4)[0]
            if ln < 2 or ln > 1200 or i + ln > n: continue
            rem = n - (i + ln)
            if rem > 8 or any(raw[i+ln:i+ln+rem]): continue
            try: s = raw[i:i+ln].decode("utf-8")
            except UnicodeDecodeError: continue
            cand.append((i, ln, s))
        if len(cand) == 1:
            i, ln, s = cand[0]
            cn = table.get(s)
            if cn and cn != s:
                b = cn.encode("utf-8")
                if len(b) > ln: toobig.append((s, ln, len(b)))
                else:
                    raw[i:i+ln] = b + b"\x20" * (ln - len(b))
                    hit[s] = hit.get(s, 0) + 1; touched = True

        if touched:
            assert len(raw) == size0
            obj.set_raw_data(bytes(raw)); changed += 1

    data = env.files[SRC].save()
    open(OUT, "wb").write(data)
    missing = [k for k in table if k not in hit]
    print("TMP  objects=%d table=%d applied=%d notFound=%d tooLong=%d out=%d" % (
        changed, len(table), len(hit), len(missing), len(toobig), len(data)))

# ---------------------------------------------------------------- DLL
def patch_dll():
    table = load_dll()
    M = dllmeta.load(ORIGD)
    d = bytearray(open(ORIGD, "rb").read())
    us = bytes(d[M.US_OFF:M.US_OFF + M.US_SIZE])
    cap = {s: (off, p, n) for off, s, p, n, t in iter_entries(us)}
    applied = 0; skipped = []
    for jp, cn in table.items():
        if jp not in cap: continue
        off, p, n = cap[jp]
        lh = p - off
        char_bytes = n - 1
        raw = cn.encode("utf-16-le")
        if len(raw) > char_bytes:
            skipped.append((jp, cn)); continue
        base = M.US_OFF + p
        d[base:base+len(raw)] = raw
        for k in range(base + len(raw), base + char_bytes, 2):
            d[k] = 0x20; d[k+1] = 0x00
        d[base + char_bytes] = 0
        applied += 1
    assert len(d) == len(open(ORIGD, "rb").read())
    with open(OUTD, "r+b") as f:
        f.seek(0); f.write(bytes(d)); f.truncate()
    print("DLL  table=%d applied=%d tooLong=%d out=%d" % (
        len(table), applied, len(skipped), len(d)))

patch_tmp()
patch_dll()
