# -*- coding: utf-8 -*-
"""Repair the 果->结 corruption caused by the broken TRAD_CHARS/SIMP_CHARS zip.

Root cause: SIMP_CHARS had one extra character, so every pair from 給 onward
shifted by one; 果 mapped to 结 and 結 mapped to 总.  The mapping itself is now
fixed in tools/llm.py, but the data produced before that fix still carries the
damage.

Repair strategy
---------------
All damage is the single wrong substitution 果->结.  The 结 replaces a 果, so it
must be put back -- but only where the neighbouring word proves the reading.
A bare 结 in words like 结局 / 结束 / 结婚 is legitimate and must not be touched.
"""
import sys, io, os, json, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
ROOT = r'F:\WorkSpace\Yado2'
UI = os.path.join(ROOT, 'work', 'ui')
JA = os.path.join(ROOT, 'work', 'ja')

# 按长度降序，避免短词抢先匹配
FIX = [
    ('结出了结实', '结出了果实'),
    ('结出结实', '结出果实'),
    ('的结结', '的结果'),
    ('结结还', '结果还'),
    ('结结', '结果'),
    ('因结报应', '因果报应'),
    ('结然', '果然'),
    ('效结', '效果'),
    ('结真', '果真'),
    ('成结', '成果'),
    ('无花结', '无花果'),
    ('结子', '果子'),
    ('结物', '果物'),
    ('结酒', '果酒'),
    ('如结', '如果'),
]
FIX.sort(key=lambda x: -len(x[0]))

def fix_text(s):
    n = 0
    for bad, good in FIX:
        if bad in s:
            n += s.count(bad)
            s = s.replace(bad, good)
    return s, n

# ---------- 剧本 ----------
p = os.path.join(JA, 'final_table.json')
shutil.copy2(p, p + '.bak')
tb = json.load(open(p, encoding='utf-8'))
rows_changed = 0; subs = 0
for sid, rows in tb.items():
    if not isinstance(rows, list): continue
    for pair in rows:
        if not (isinstance(pair, list) and len(pair) >= 2 and isinstance(pair[1], str)):
            continue
        new, n = fix_text(pair[1])
        if n:
            pair[1] = new
            rows_changed += 1
            subs += n
json.dump(tb, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
print('剧本: 改动 %d 行，替换 %d 处' % (rows_changed, subs))

# ---------- UI ----------
ui_changed = 0; ui_subs = 0
for name in ('dll_safe.json','dll_new.json','dll_fix3.json','tmp_fixes.json',
             'tmp_fixes2.json','tmp_new.json','tmp_new2.json','tmp_new3.json'):
    fp = os.path.join(UI, name)
    if not os.path.exists(fp): continue
    t = json.load(open(fp, encoding='utf-8'))
    hit = 0
    for k in list(t):
        if isinstance(t[k], str):
            new, n = fix_text(t[k])
            if n:
                shutil.copy2(fp, fp + '.bak') if not os.path.exists(fp + '.bak') else None
                t[k] = new
                hit += n
    if hit:
        json.dump(t, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('  %-18s 替换 %d 处' % (name, hit))
        ui_changed += 1; ui_subs += hit
print('UI: 改动 %d 个文件，替换 %d 处' % (ui_changed, ui_subs))
