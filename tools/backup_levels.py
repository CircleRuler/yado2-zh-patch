# -*- coding: utf-8 -*-
"""Back up the level files that were never touched, then deploy all of them."""
import sys, io, os, shutil, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

GAME = r"D:\BaiduNetdiskDownload\littleGame\冒険者の宿２本体20231110\Yado2_Data"
BACK = r"F:\WorkSpace\Yado2\backup"
BUILD = r"F:\WorkSpace\Yado2\build"

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

for name in ("level0","level1","level7","level8","level9","level10"):
    src = os.path.join(GAME, name)
    dst = os.path.join(BACK, name + ".orig")
    if os.path.exists(dst):
        print("%-8s backup exists  %s" % (name, md5(dst)))
        continue
    shutil.copy2(src, dst)
    print("%-8s backed up      %s  (%d bytes)" % (name, md5(dst), os.path.getsize(dst)))
