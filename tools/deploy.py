# -*- coding: utf-8 -*-
"""Unified deploy tool for the Yado2 Chinese translation mod.

Every modified game file is managed together, so a restore can never leave one
behind (an earlier partial restore produced a bogus "scenario only" test).

    deploy.py state | verify | restore | all | <name>
"""
import sys, os, io, shutil, hashlib, argparse
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

GAME   = r"D:\BaiduNetdiskDownload\littleGame\冒険者の宿２本体20231110"
DATA   = os.path.join(GAME, "Yado2_Data")
ROOT   = r"F:\WorkSpace\Yado2"
BACKUP = os.path.join(ROOT, "backup")
BUILD  = os.path.join(ROOT, "build")

LEVELS = ["level0", "level1", "level2", "level3", "level7", "level8", "level9", "level10"]

ITEMS = [
    ("assets", os.path.join(DATA, "resources.assets"),
                os.path.join(BACKUP, "resources.assets.orig"),
                os.path.join(BUILD,  "resources_ui.dll")),
    ("dll",    os.path.join(DATA, "Managed", "Assembly-CSharp.dll"),
                os.path.join(BACKUP, "Assembly-CSharp.dll.orig"),
                os.path.join(BUILD,  "Assembly-CSharp.dll")),
]
for lv in LEVELS:
    ITEMS.append((lv, os.path.join(DATA, lv),
                      os.path.join(BACKUP, lv + ".orig"),
                      os.path.join(BUILD, lv)))

def md5(p):
    if not os.path.exists(p):
        return "-"
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def state_of(target, orig, built):
    t, o, b = md5(target), md5(orig), md5(built)
    if o == "-" or b == "-":
        st = "NOT BUILT" if b == "-" else "NO BACKUP"
    elif t == o and t == b:
        st = "ORIGINAL (identical)"
    elif t == o:
        st = "ORIGINAL"
    elif t == b:
        st = "PATCHED"
    else:
        st = "UNKNOWN"
    return st, t, o, b

def cmd_state():
    print("%-8s %-20s %-34s %s" % ("file", "state", "md5(target)", "size"))
    for name, tgt, orig, built in ITEMS:
        st, t, o, b = state_of(tgt, orig, built)
        sz = os.path.getsize(tgt) if os.path.exists(tgt) else -1
        print("%-8s %-20s %s %d" % (name, st, t, sz))
        if st == "UNKNOWN":
            print("         orig=%s build=%s" % (o, b))

def cmd_restore():
    for name, tgt, orig, built in ITEMS:
        if not os.path.exists(orig):
            print("skip %-8s (no backup)" % name); continue
        shutil.copy2(orig, tgt)
        ok = md5(tgt) == md5(orig)
        print("restore %-8s %s %s" % (name, "OK " if ok else "FAIL", md5(tgt)))
        if not ok:
            raise SystemExit("restore failed: " + name)

def deploy_one(name, tgt, orig, built):
    if not os.path.exists(built):
        print("SKIP %-8s (no build)" % name); return
    shutil.copy2(built, tgt)
    t, b = md5(tgt), md5(built)
    print("deploy  %-8s %s %s %d bytes" % (
        name, "OK " if t == b else "FAIL", t, os.path.getsize(tgt)))
    if t != b:
        raise SystemExit("deploy failed: " + name)

def cmd_verify():
    bad = 0
    for name, tgt, orig, built in ITEMS:
        st, t, o, b = state_of(tgt, orig, built)
        if st in ("UNKNOWN", "NOT BUILT", "NO BACKUP"):
            print("FAIL %-8s %s" % (name, st)); bad += 1
        else:
            print("ok   %-8s %s" % (name, st))
    if bad:
        raise SystemExit("%d file(s) inconsistent" % bad)
    print("all %d files consistent" % len(ITEMS))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action")
    a = ap.parse_args()
    if a.action == "state":
        cmd_state()
    elif a.action == "restore":
        cmd_restore(); print(); cmd_state()
    elif a.action == "verify":
        cmd_verify()
    else:
        for name, tgt, orig, built in ITEMS:
            if a.action in ("all", name):
                deploy_one(name, tgt, orig, built)
        print(); cmd_state()

if __name__ == "__main__":
    main()
