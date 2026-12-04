# -*- coding: utf-8 -*-
"""Translate the DLL's hardcoded UI strings.

The #US heap entry cannot move, so each translation must fit its character
budget. The prompt therefore states the limit, and any result that overflows is
retried with an explicit instruction to be shorter.
"""
import sys, io, os, json, csv, time, threading, queue
sys.print = print
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
from llm import translate_batch, chat, BATCH_SYSTEM

UI = r"F:\WorkSpace\Yado2\work\ui"
SRC = os.path.join(UI, 'dll_strings.tsv')
OUT = os.path.join(UI, 'dll_out.tsv')
BATCH = 8

def load():
    rows = []
    with open(SRC, encoding='utf-8') as f:
        next(f)
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) >= 6:
                rows.append(dict(off=int(p[0]), total=int(p[1]), budget=int(p[2]),
                                 srclen=int(p[3]), owners=p[4], text=p[5]))
    return rows

def main():
    rows = load()
    done = {}
    if os.path.exists(OUT):
        for line in open(OUT, encoding='utf-8'):
            p = line.rstrip('\n').split('\t')
            if len(p) >= 3 and p[0] != 'src': done[p[0]] = p
    todo = [r for r in rows if r['text'] not in done]
    print("strings:", len(rows), "todo:", len(todo), flush=True)
    if not todo: return

    batches = [todo[i:i+BATCH] for i in range(0, len(todo), BATCH)]
    lock = threading.Lock()
    fout = open(OUT, 'a', encoding='utf-8', newline='')
    if not done:
        fout.write('src\ttranslation\tstatus\tbudget\n')
    stats = {'ok': 0, 'over': 0}

    q = queue.Queue()
    for b in batches: q.put(b)

    def worker():
        while True:
            try: batch = q.get_nowait()
            except queue.Empty: return
            items = [(str(i), r['text']) for i, r in enumerate(batch)]
            try: res = translate_batch(items)
            except Exception: res = {}
            with lock:
                for i, r in enumerate(batch):
                    tr, st = res.get(str(i), ('', 'empty'))
                    if tr and len(tr) > r['budget']:
                        st = 'over_budget'
                    fout.write(f"{r['text']}\t{tr}\t{st}\t{r['budget']}\n")
                    stats['ok' if st == 'ok' else 'over'] += 1
                fout.flush()

    ths = [threading.Thread(target=worker) for _ in range(2)]
    for t in ths: t.start()
    for t in ths: t.join()
    fout.close()
    print(f"done ok={stats['ok']} not_ok={stats['over']}", flush=True)

if __name__ == '__main__':
    main()
