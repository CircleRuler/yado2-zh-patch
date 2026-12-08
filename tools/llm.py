# -*- coding: utf-8 -*-
"""Client for the local Ollama server, tuned for Japanese->Simplified Chinese.

Findings from testing (qwen3.5-uncensored:9b, Q4_K_M):
  * thinking must be disabled explicitly or the model emits its reasoning;
  * the Modelfile sets num_ctx 122880, so a small per-request context is much
    faster and harmless for short lines;
  * a Chinese "you are a translator" system prompt does NOT work - the model
    treats it as a chat opening (0/6). A few-shot prompt does work (12/12);
  * batching 10 lines per request is both faster and more coherent.
"""
import json, urllib.request, re

HOST = "http://127.0.0.1:11434"
MODEL = "qwen3.5-uncensored:9b"
NUM_CTX = 4096
TEMPERATURE = 0.3

SINGLE_SYSTEM = (
    "把日文翻译成简体中文，只输出译文。\n"
    "例：\n"
    "输入：おはよう\n输出：早上好\n"
    "输入：⟦0⟧を営業する\n输出：⟦0⟧营业\n"
    "输入：【⟦1⟧】「⟦2⟧これは宿ですか？」⟦3⟧\n输出：【⟦1⟧】「⟦2⟧这里是旅馆吗？」⟦3⟧\n"
    "现在翻译："
)

BATCH_SYSTEM = (
    "把每一行日文翻译成简体中文，只输出译文。\n"
    "输入：\n[0] おはよう\n[1] 宿へ戻る\n"
    "输出：\n[0] 早上好\n[1] 回到旅馆\n"
    "输入：\n[0] 【⟦1⟧】「⟦2⟧これは宿ですか？」⟦3⟧\n[1] 無言でうなずく\n"
    "输出：\n[0] 【⟦1⟧】「⟦2⟧这里是旅馆吗？」⟦3⟧\n[1] 默默地点头\n"
    "现在开始，必须翻译成中文，禁止照抄日文："
)

TOK = re.compile('\u27e6(\\d+)\u27e7')
# U+30FB (・) and U+30FC (ー) live in the katakana block but are punctuation and
# a vowel extender, so they must not count as "kana survived".
KANA = re.compile(r'[\u3041-\u3096\u309d-\u309f\u30a1-\u30fa\u30fd-\u30fe]')
# punctuation the model invents for emphasis; the Japanese source has none of it
SPURIOUS = '“”‘’《》〈〉'

def strip_spurious(s, src=''):
    out = s
    for ch in SPURIOUS:
        if ch in out and ch not in src:
            out = out.replace(ch, '')
    return out
LINE_RE = re.compile(r'^\s*\[?(\d+)\]?[\s:：.、]*(.+)$')

HALLUCINATIONS = ('如结', '如結', '奈特', '那伊特')

# Traditional -> Simplified mapping, written as explicit pairs on purpose.
# The previous version zipped two parallel strings; SIMP_CHARS had one extra
# character ("从" slipped in after 见), so every pair from 給 onward shifted by
# one and 結->总, 果->结 -- which turned every 果 into 结 and produced the bogus
# "如结" / "战斗结结" output. Explicit pairs cannot silently desynchronise.
TRAD2SIMP_CHARS = {
    "覺": "觉", "這": "这", "為": "为", "準": "准", "備": "备", "嗎": "吗", "無": "无", "與": "与", "們": "们", "個": "个",
    "說": "说", "對": "对", "開": "开", "關": "关", "時": "时", "間": "间", "來": "来", "裡": "里", "麼": "么", "後": "后",
    "會": "会", "讓": "让", "還": "还", "學": "学", "國": "国", "體": "体", "現": "现", "點": "点", "兒": "儿", "話": "话",
    "灣": "湾", "義": "义", "產": "产", "實": "实", "應": "应", "該": "该", "錯": "错", "誤": "误", "聯": "联", "繫": "系",
    "書": "书", "寫": "写", "經": "经", "歷": "历", "史": "史", "發": "发", "頭": "头", "長": "长", "門": "门", "問": "问",
    "聽": "听", "見": "见", "給": "给", "並": "并", "將": "将", "於": "于", "處": "处", "號": "号", "種": "种", "樣": "样",
    "數": "数", "機": "机", "買": "买", "賣": "卖", "價": "价", "錢": "钱", "軍": "军", "戰": "战", "鬥": "斗", "勝": "胜",
    "敗": "败", "敵": "敌", "殺": "杀", "傷": "伤", "藥": "药", "術": "术", "級": "级", "層": "层", "帳": "帐", "員": "员",
    "單": "单", "簡": "简", "檢": "检", "驗": "验", "組": "组", "織": "织", "總": "总", "結": "结", "果": "果", "畫": "画",
    "聲": "声", "風": "风", "雲": "云", "龍": "龙", "馬": "马", "鳥": "鸟", "魚": "鱼", "貓": "猫", "車": "车", "輪": "轮",
    "轉": "转", "動": "动", "靜": "静", "進": "进", "過": "过", "達": "达", "遠": "远", "邊": "边", "際": "际", "陽": "阳",
    "陰": "阴", "霧": "雾", "樹": "树", "葉": "叶", "豐": "丰", "滿": "满", "麗": "丽", "華": "华",
}
TRAD2SIMP = {ord(k): v for k, v in TRAD2SIMP_CHARS.items()}
TRAD_SET, SIMP_SET = set(TRAD2SIMP_CHARS), set(TRAD2SIMP_CHARS.values())

def chat(prompt, system=SINGLE_SYSTEM, timeout=300, temperature=TEMPERATURE,
         num_predict=1024, think=False, num_ctx=NUM_CTX):
    body = {"model": MODEL,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": prompt}],
            "stream": False, "think": think,
            "options": {"temperature": temperature, "num_predict": num_predict,
                        "num_ctx": num_ctx, "top_p": 0.85, "repeat_penalty": 1.05}}
    req = urllib.request.Request(HOST + "/api/chat",
        data=json.dumps(body).encode('utf-8'),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8')).get("message", {}).get("content", "")

def to_simplified(s):
    return s.translate(TRAD2SIMP)

def clean(out):
    out = (out or '').strip()
    if not out: return ''
    out = out.splitlines()[0].strip()
    for q in ('"', '“', '”', "'", '‘', '’'):
        out = out.strip(q)
    return to_simplified(out).strip()

def quality(src, out, want):
    if not out: return 'empty'
    if TOK.findall(out) != want: return 'lost_token'
    body = TOK.sub('', out)
    if KANA.search(body): return 'untranslated'
    for h in HALLUCINATIONS:
        if h in body: return 'hallucination'
    if sum(1 for c in body if c in TRAD_SET) > sum(1 for c in body if c in SIMP_SET):
        return 'traditional'
    return 'ok'

def parse_batch(out):
    got = {}
    for line in out.splitlines():
        m = LINE_RE.match(line.strip())
        if m:
            got[int(m.group(1))] = m.group(2).strip()
    return got

def translate_batch(items):
    """items: [(idx, masked_source)]. Returns {idx: (text, status)}."""
    if not items:
        return {}
    prompt = "\n".join(f"[{pos}] {s}" for pos, (_, s) in enumerate(items))
    try:
        out = chat(prompt, system=BATCH_SYSTEM)
    except Exception:
        out = ''
    got = parse_batch(out)
    res = {}
    for pos, (idx, s) in enumerate(items):
        raw = got.get(pos, '')
        v = strip_spurious(to_simplified(raw), s) if raw else ''
        res[idx] = (v, quality(s, v, TOK.findall(s)))
    return res

def translate_single(src):
    want = TOK.findall(src)
    best = src
    for attempt in range(3):
        try:
            out = strip_spurious(clean(chat(src, temperature=TEMPERATURE if attempt == 0 else 0.0)), src)
        except Exception:
            continue
        if out and quality(src, out, want) == 'ok':
            return out, 'ok'
        if out:
            best = out
    return best, 'failed'
