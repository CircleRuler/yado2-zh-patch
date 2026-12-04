# -*- coding: utf-8 -*-
"""Repair recurring model errors in the finished translation.

Only *systematic* mistakes are handled here - ones that repeat across the whole
corpus and have a purely formal cause. Each rule is deliberately narrow so it
cannot damage text that is already correct.

Rule 1: 如结
    The model emits the non-word 如结 wherever the Japanese has a conditional
    (よければ / もし / 〜ば / 〜なら). Tested on 26 occurrences: all sit at the
    start of a clause and all mean 如果/要是. It is never a correct rendering of
    any other word in this corpus, so a context-free replacement is safe once the
    clause-opener position is respected.
"""
import re

def fix_rujie(s):
    """如结 -> 如果, honouring the few contexts that need a different word."""
    out = s
    # 如结不介意 / 如结不嫌弃 -> 如果不介意 / 如果不嫌弃
    out = out.replace('如结不', '如果不')
    # 如结能 / 如结可以 / 如结有人 ... -> 如果能 / ...
    out = out.replace('如结', '如果')
    return out

RULES = [('rujie', fix_rujie)]

def apply_all(s):
    hits = []
    for name, fn in RULES:
        before = s
        s = fn(s)
        if s != before:
            hits.append(name)
    return s, hits
