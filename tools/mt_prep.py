# -*- coding: utf-8 -*-
"""Prepare untranslated units for the local model.

Masking policy (measured, not guessed):

  * [待] / [落] are REMOVED. Their position is deterministic - 26738 lines
    round-trip with zero error - so they are re-inserted by rule afterwards.
  * glossary names are MASKED as ⟦n⟧. Without it the model guesses:
    ナイト was rendered 夜 ("night").
  * survey / line-breaking helper scripts are SKIPPED entirely; they are not
    game text (アンケート 880 units, TMP line-break tables 2 units).

Current placeholder load: 0→9574, 1→16617, 2→1093, 3+→71.
Adding ordinary adverbs such as よく would push the 2+ group to ~2242, so they
are deliberately NOT added; hallucinated renderings are caught in QC instead.
"""
import sys, io, json, os, re, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"F:\WorkSpace\Yado2\tools")
from structmask import strip_struct
from textunits import get_units

ROOT = r"F:\WorkSpace\Yado2"
JA = os.path.join(ROOT, 'work', 'ja')

# scripts that are not game text
SKIP_SCRIPTS = {
    'アンケート',
    'LineBreaking Leading Characters',
    'LineBreaking Following Characters',
    'COPYING', 'LICENSE',
}

# known hallucination signatures: if the model emits these, the unit failed
HALLUCINATIONS = ['如结', '如結']

OTHER_TAG = re.compile(r'\[(?!待\]|落\])[^\]]*\]')

def prepare_line(text, terms):
    s, info = strip_struct(text)
    table = []
    for term in terms:
        if term in s:
            idx = len(table)
            table.append(['GLOSS', term])
            s = s.replace(term, f'\u27e6{idx}\u27e7')
    def rep(m):
        idx = len(table)
        table.append(m.group(0))
        return f'\u27e6{idx}\u27e7'
    s = OTHER_TAG.sub(rep, s)
    info['tags'] = table
    return s, info

def main():
    pairs = json.load(open(os.path.join(JA, 'ja_pairs.json'), encoding='utf-8'))
    gloss = json.load(open(os.path.join(JA, 'glossary.json'), encoding='utf-8'))
    terms = sorted((k for k in gloss if not k.startswith('_')), key=len, reverse=True)

    units, meta = [], {}
    uid = 0
    skipped = collections.Counter()
    for name in sorted(pairs):
        if name in SKIP_SCRIPTS:
            skipped[name] = len(get_units(''))
            continue
        for ln, kind, text in pairs[name]['rows']:
            for ukind, utext in get_units(text):
                if ukind == 'line':
                    masked, info = prepare_line(utext, terms)
                else:
                    masked, info = utext, {'kind': 'choice'}
                    for term in terms:
                        if term in masked:
                            masked = masked.replace(term, gloss[term])
                units.append(dict(id=uid, script=name, line=ln, kind=ukind,
                                  ja=utext, masked=masked))
                meta[str(uid)] = info
                uid += 1

    json.dump(units, open(os.path.join(JA, 'units.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)
    json.dump(meta, open(os.path.join(JA, 'meta.json'), 'w', encoding='utf-8'),
              ensure_ascii=False)
    with open(os.path.join(JA, 'mt_source.tsv'), 'w', encoding='utf-8', newline='') as f:
        f.write('id\tscript\tline\tkind\tmasked_source\n')
        for u in units:
            f.write(f"{u['id']}\t{u['script']}\t{u['line']}\t{u['kind']}\t{u['masked']}\n")

    TOK = re.compile('\u27e6\\d+\u27e7')
    c = collections.Counter(len(TOK.findall(u['masked'])) for u in units)
    print("units:", len(units))
    print("placeholders:", dict(sorted(c.items())))
    print("skipped scripts:", sorted(SKIP_SCRIPTS))

if __name__ == '__main__':
    main()
