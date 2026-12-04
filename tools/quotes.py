# -*- coding: utf-8 -*-
"""No quote normalisation.

Reverted by request: forcing “ ” into 「」 changed lines the engine had already
rendered correctly, and a wrong bracket is a visible risk. The source brackets
are now handled structurally in structmask.py (stripped before translation and
re-inserted by rule), so the model never sees them and cannot mangle them.
"""

def normalize(tr, src=''):
    return tr
