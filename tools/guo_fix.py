# -*- coding: utf-8 -*-
"""Repair the 果 -> 结 corruption produced by the old TRAD/SIMP character map.

The bug
-------
tools/llm.py used to build its traditional->simplified table by zipping two
parallel strings:

    TRAD2SIMP = {ord(a): b for a, b in zip(TRAD_CHARS, SIMP_CHARS)}

SIMP_CHARS had one extra character ("从" slipped in right after 见), so every
pair from 給 onward shifted by one position.  In particular

    結 -> 总       果 -> 结

which turned every 果 in the output into 结, and every 結 into 总.  That is why
句子 such as 果然 came out as 结然, 效果 as 效结, and 結出了果实 as
结出了结实.

The mapping itself is fixed in llm.py (now an explicit dict, which cannot
silently desynchronise).  This module repairs text that was produced BEFORE
that fix.

Why not just replace every 结 with 果
------------------------------------
Because 结 is often correct: 结局 / 结束 / 结婚 / 结合 / 缔结 / 结论 are all
legitimate.  Only the words below prove that a 果 was overwritten, so only
those are rewritten.
"""
import sys

# (corrupted, correct) -- longest first so 结出了结实 wins over 结实
_FIX = [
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
_FIX.sort(key=lambda x: -len(x[0]))


def fix_guo(text):
    """Return (repaired_text, number_of_substitutions)."""
    if not text:
        return text, 0
    n = 0
    for bad, good in _FIX:
        if bad in text:
            n += text.count(bad)
            text = text.replace(bad, good)
    return text, n


if __name__ == '__main__':
    for s in ('结然如此', '效果不错', '结出了果实', '结局', '结婚'):
        print('%s -> %s' % (s, fix_guo(s)[0]))
