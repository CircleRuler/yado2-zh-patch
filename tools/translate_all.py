# -*- coding: utf-8 -*-
"""Translate every prepared unit, batched and resumable.

Measured on qwen3.5-uncensored:9b Q4_K_M:
  single line  0.83 s/line
  batch of 10  0.35 s/line   <- used here

Batching also improves coherence: Japanese omits the subject, and neighbouring
lines disambiguate who is speaking.
"""
import sys, io, os, time, threading, queue, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
from llm import translate_batch

JA = r"F:\WorkSpace\Yado2\work\ja"
SRC = os.path.join(JA, 'mt_source.tsv')
OUT = os.path.join(JA, 'mt_out.tsv')
BATCH = 10
WORKERS = 3

def load_done():
    done = {}
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            for line in f:
                p = line.rstrip('\n').split('\t')
                if len(p) >= 3 and p[0] != 'id':
                    done[p[0]] = (p[1], p[2])
    return done

def load_units():
    units = []
    with open(SRC, encoding='utf-8') as f:
        next(f)
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 5: continue
            units.append(dict(id=p[0], script=p[1], line=p[2], kind=p[3], masked=p[4]))
    return units

def main():
    units = load_units()
    done = load_done()
    todo = [u for u in units if u['id'] not in done]
    print(f"units={len(units)} done={len(done)} todo={len(todo)}", flush=True)
    if not todo: return
    batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)]
    print(f"batches={len(batches)}", flush=True)

    lock = threading.Lock()
    fout = open(OUT, 'a', encoding='utf-8', newline='')
    if not done:
        fout.write('id\ttranslation\tstatus\n')

    q = queue.Queue()
    for b in batches: q.put(b)
    stats = {'ok': 0, 'bad': 0}
    t0 = time.time()

    def worker():
        while True:
            try: batch = q.get()
            except queue.Empty: return
            items = [(u['id'], u['masked']) for u in batch]
            try:
                res = translate_batch(items)
            except Exception:
                res = {}
            with lock:
                for u in batch:
                    tr, st = res.get(u['id'], ('', 'empty'))
                    fout.write(f"{u['id']}\t{tr}\t{st}\n")
                    stats['ok' if st == 'ok' else 'bad'] += 1
                fout.flush()
                n = stats['ok'] + stats['bad']
                if n % 500 < BATCH:
                    el = time.time() - t0
                    rate = n / el if el else 0
                    print(f"  {n}/{len(todo)} ok={stats['ok']} bad={stats['bad']} "
                          f"{rate:.1f}/s eta {(len(todo)-n)/max(rate,0.01)/60:.1f}min", flush=True)

    threads = [threading.Thread(target=worker) for _ in range(WORKERS)]
    for t in threads: t.start()
    for t in threads: t.join()
    fout.close()
    print(f"finished ok={stats['ok']} bad={stats['bad']} in {(time.time()-t0)/60:.1f}min", flush=True)

if __name__ == '__main__':
    main()
