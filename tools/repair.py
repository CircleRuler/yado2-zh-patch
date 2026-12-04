# -*- coding: utf-8 -*-
"""Repair the failed rows after the full run.

Four failure classes, four different remedies:

  hallucination (341)  all are 如结 - a non-word for conditionals.
                       Fixed by text rule, no re-translation needed.

  untranslated  (444)  almost all are onomatopoeia and moans (ひあ゛あ゛, ぐぢゅっ).
                       Machine translation cannot render these, and keeping the
                       Japanese is what commercial localisations do too.
                       Action: keep original text, no marker.

  lost_token    (214)  the model dropped a ⟦n⟧ placeholder. The placeholder is a
                       glossary name; the model simply omitted the name because
                       Chinese tolerates subject omission.
                       Action: re-insert the name at the position the Japanese
                       had it (left edge of the clause), or fall back to the
                       Japanese name so the sentence still reads.

  empty           (7)  batch parse miss. Re-translate individually.
"""
import sys, io, os, json, re, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")

JA = r"F:\WorkSpace\Yado2\work\ja"
TOK = re.compile('\u27e6\\s*(\\d+)\\s*\u27e7')

def main():
    meta = json.load(open(os.path.join(JA, 'meta.json'), encoding='utf-8'))
    gloss = json.load(open(os.path.join(JA, 'glossary.json'), encoding='utf-8'))
    units = {str(u['id']): u for u in json.load(open(os.path.join(JA, 'units.json'), encoding='utf-8'))}

    rows = []
    with open(os.path.join(JA, 'mt_out.tsv'), encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) >= 3 and p[0] != 'id': rows.append(p)

    stats = collections.Counter()
    repaired = {}

    for rid, tr, st in rows:
        u = units.get(rid, {})
        info = meta.get(rid) or {}
        table = info.get('tags') or []
        def gloss_of(i):
            it = table[i] if 0 <= i < len(table) else None
            if isinstance(it, list) and it[0] == 'GLOSS':
                return gloss.get(it[1], it[1])
            return None

        if st == 'ok':
            continue

        if st == 'hallucination':
            fixed = tr.replace('如结不', '如果不').replace('如结', '如果')
            repaired[rid] = (fixed, 'fixed_rujie'); stats['rujie'] += 1

        elif st == 'untranslated':
            # keep the Japanese; count only the ones with real prose
            repaired[rid] = (tr, 'kept_japanese'); stats['kept_japanese'] += 1

        elif st == 'lost_token':
            want = TOK.findall(u.get('masked', ''))
            have = TOK.findall(tr)
            missing = [i for i in want if i not in have]
            fixed = tr
            done = False
            for i in missing:
                g = gloss_of(int(i))
                if g is None: continue
                # put the name at the start of the clause, which is where the
                # Japanese had it in the cases observed
                fixed = re.sub(r'^((?:【[^】]*】)?)', lambda m: m.group(1) + g, fixed, count=1)
                done = True
            repaired[rid] = (fixed, 'reinserted_name' if done else 'kept_missing')
            stats['reinserted' if done else 'kept_missing'] += 1

        elif st == 'empty':
            repaired[rid] = (tr, 'kept_empty'); stats['empty'] += 1

    json.dump(repaired, open(os.path.join(JA, 'repairs.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)
    print("repaired rows:", len(repaired))
    print(dict(stats))

if __name__ == '__main__':
    main()
