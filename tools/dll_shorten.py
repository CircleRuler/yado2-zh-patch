# -*- coding: utf-8 -*-
"""Second pass: shorten translations that overflow their character budget.

The #US heap entry cannot move, so the translation must fit. Asking the model
again with the exact limit works better than truncating, which produces broken
words.
"""
import sys, io, os, time, threading, queue
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
from llm import chat

UI = r"F:\WorkSpace\Yado2\work\ui"
SRC = os.path.join(UI, "dll_out.tsv")

SYS = (
    "把中文译文压缩到指定字数以内，保留原意。只输出压缩后的译文，不要解释。"
)

def shorten(src, tr, budget):
    prompt = "日文原文：" + src + chr(10) + "现有译文：" + tr + chr(10) + \
             "请把译文压缩到 " + str(budget) + " 个字以内，保留核心意思，只输出译文。"
    out = chat(prompt, system=SYS, num_predict=64).strip()
    out = out.splitlines()[0].strip() if out.strip() else ""
    return out

def main():
    rows = []
    with open(SRC, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip(chr(10)).split(chr(9))
            if len(p) >= 4 and p[0] != "src":
                rows.append(p)
    bad = [r for r in rows if r[2] != "ok"]
    print("to shorten:", len(bad), flush=True)

    result = {}
    lock = threading.Lock()
    q = queue.Queue()
    for r in bad:
        q.put(r)
    done = [0]

    def worker():
        while True:
            try:
                r = q.get_nowait()
            except queue.Empty:
                return
            src, tr, st, bud = r[0], r[1], r[2], int(r[3])
            try:
                short = shorten(src, tr, bud)
            except Exception:
                short = ""
            with lock:
                result[src] = (short, bud)
                done[0] += 1
                if done[0] % 20 == 0:
                    print("  ", done[0], "/", len(bad), flush=True)

    ths = [threading.Thread(target=worker) for _ in range(2)]
    for t in ths: t.start()
    for t in ths: t.join()

    ok = 0
    with open(os.path.join(UI, "dll_short.tsv"), "w", encoding="utf-8", newline="") as f:
        f.write(chr(9).join(["src", "short", "budget", "fits"]) + chr(10))
        for src, (short, bud) in result.items():
            fits = "1" if short and len(short) <= bud else "0"
            if fits == "1":
                ok += 1
            f.write(chr(9).join([src, short, str(bud), fits]) + chr(10))
    print("shortened ok:", ok, "/", len(result), flush=True)

if __name__ == "__main__":
    main()
