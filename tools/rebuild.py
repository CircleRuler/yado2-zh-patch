# -*- coding: utf-8 -*-
"""Assemble the final patch from mt_out.tsv + repairs.json.

  1. take the repaired text where one exists
  2. restore irregular ⟦n⟧ tags
  3. re-insert [落] / 「」 / [待] by rule
  4. glossary names 日文 -> 中文
  5. remove leftover kana (onomatopoeia the model could not render)
  6. strip punctuation the Japanese source never had
  7. emit final_table.json and final_choices.json
"""
import sys, io, os, json, re, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
from structmask import restore_struct
from postfix import apply_all
from kana_fix import fix_kana, has_kana
from guo_fix import fix_guo

JA = r"F:\WorkSpace\Yado2\work\ja"
TOKEN = re.compile('\u27e6\\s*(\\d+)\\s*\u27e7')
SPURIOUS = '“”‘’《》〈〉'

def main():
    meta = json.load(open(os.path.join(JA, 'meta.json'), encoding='utf-8'))
    gloss = json.load(open(os.path.join(JA, 'glossary.json'), encoding='utf-8'))
    units = {str(u['id']): u for u in json.load(open(os.path.join(JA, 'units.json'), encoding='utf-8'))}
    repairs = json.load(open(os.path.join(JA, 'repairs.json'), encoding='utf-8'))
    terms = sorted(((k, v) for k, v in gloss.items() if not k.startswith('_')),
                   key=lambda x: -len(x[0]))

    out = {}
    with open(os.path.join(JA, 'mt_out.tsv'), encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) >= 3 and p[0] != 'id':
                out[p[0]] = (p[1], p[2])

    def restore(rid, tr):
        info = meta.get(rid) or {}
        table = info.get('tags') or []
        def rep(m):
            i = int(m.group(1))
            if i >= len(table): return m.group(0)
            it = table[i]
            return gloss.get(it[1], it[1]) if isinstance(it, list) else it
        tr = TOKEN.sub(rep, tr)
        if info.get('kind') != 'choice':
            tr = restore_struct(tr, info)
        for jp, cn in terms:
            if jp in tr:
                tr = tr.replace(jp, cn)
        return tr

    lines, choices = {}, {}
    stats = collections.Counter()
    kana_fixed = 0
    for rid, (tr, st) in out.items():
        u = units.get(rid)
        if not u: continue
        text = repairs[rid][0] if rid in repairs else tr
        stats[st] += 1
        final = restore(rid, text)
        final, _ = apply_all(final)
        # repair 果->结 damage left by the old TRAD/SIMP mapping (see guo_fix.py)
        final, _ = fix_guo(final)
        if has_kana(final):
            final = fix_kana(final)
            kana_fixed += 1
        for ch in SPURIOUS:
            if ch in final and ch not in u['ja']:
                final = final.replace(ch, '')
        if u['kind'] == 'line':
            lines.setdefault(u['script'], []).append([u['ja'], final])
        else:
            choices[u['ja']] = final

    json.dump(lines, open(os.path.join(JA, 'final_table.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump(choices, open(os.path.join(JA, 'final_choices.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print("source status:", dict(stats))
    print("kana cleaned  :", kana_fixed)
    print("line rows:", sum(len(v) for v in lines.values()), "scripts:", len(lines))
    print("choices  :", len(choices))

if __name__ == '__main__':
    main()
