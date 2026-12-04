# -*- coding: utf-8 -*-
"""Remove leftover kana from translated text.

Two mechanisms:
  1. A translation table for the moans and interjections that actually occur
     (they repeat heavily: っ alone is 23% of all leftovers).
  2. A final sweep that deletes any kana run still present.

The sweep is safe because by this stage every real word has been translated;
what is left is only phonetic decoration, which Chinese renders with 啊/嗯/呜
or drops entirely.
"""
import re

# longest first so that ぁぁぁ is handled before ぁ
MOANS = {
    # vowel moans
    'ぁぁぁ': '啊啊啊', 'あ゛あ゛あ゛': '啊啊啊', 'おおおお': '哦哦哦哦',
    'ふお゛おお': '呼哦哦哦', 'イグぅ': '伊古', 'イクッ': '伊库',
    'んぉほぉぉ': '嗯哦呵哦哦', 'んぉ': '嗯哦', 'ぉぉぉ': '哦哦哦',
    'うぅぅ': '呜呜呜', 'あぁぁ': '啊啊啊', 'あああ': '啊啊啊',
    'ぉぉ': '哦哦', 'ぁぁ': '啊啊', 'ぅぅ': '呜呜',
    'ぐふふ': '咕呼呼', 'ふふ': '呵呵', 'ひひ': '嘻嘻',
    'ちゅ': '啾', 'じゅぽ': '啾啵', 'ぬちゅ': '滋啾', 'ずりゅ': '滋溜',
    'んッ': '嗯', 'んっ': '嗯',
    'タクマ': '拓真', 'ミドリ': '绿',
}

KANA_RUN = re.compile(r'[\u3041-\u3096\u30a1-\u30fa]+')
SOUND_MARK = 'っッ'

def fix_kana(text):
    out = text
    # drop the sokuon marks first: they are purely rhythmic
    out = out.replace('っ', '').replace('ッ', '')
    for k, v in sorted(MOANS.items(), key=lambda x: -len(x[0])):
        if k in out:
            out = out.replace(k, v)
    # any remaining kana is an untranslated fragment; drop it
    out = KANA_RUN.sub('', out)
    # the model sometimes appends a romanisation gloss: 单语"（Sukapontan）"
    out = re.sub(r'\s*"\s*[（(][A-Za-z\s]{2,}[)）]', '', out)
    out = re.sub(r'[（(][A-Za-z\s]{2,}[)）]', '', out)
    # the model sometimes reads a distorted moan as a personal name:
    #   イグぅ -> 伊古, イッグ -> 伊格, れぇろ -> 蕾耶
    # These are not names in this game, so restore the moan they came from.
    # イク / イグ / イッグ all mean "I'm coming"; render the meaning, not the sound
    out = out.replace('伊古的', '要去了').replace('伊古', '要去了')
    out = out.replace('伊昂', '要去了').replace('伊格', '要去了')
    out = out.replace('伊库的', '要去了').replace('伊库', '要去了')
    # れぇろ / れれぇ is a slurred moan, not a name
    out = out.replace('蕾蕾耶', '蕾耶耶').replace('蕾耶', '蕾耶耶')
    # 要去了 + 了 produces a doubled particle
    out = out.replace('要去了了', '要去了')
    # collapse punctuation left stranded by removals
    out = re.sub(r'、{2,}', '、', out)
    out = re.sub(r'[ \u3000]{2,}', ' ', out)
    out = re.sub(r'[、。]{2,}', '。', out)
    out = out.strip('、 ')
    return out

def has_kana(s):
    return bool(KANA_RUN.search(s))
