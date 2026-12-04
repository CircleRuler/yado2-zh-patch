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

TRAD_CHARS = '覺這為準備嗎無與們個說對開關時間來裡麼後會讓還學國體現點兒話灣義產實應該錯誤聯繫書寫經歷史發頭長門問聽見給並將於處號種樣數機買賣價錢軍戰鬥勝敗敵殺傷藥術級層帳員單簡檢驗組織總結果畫聲風雲龍馬鳥魚貓車輪轉動靜進過達遠邊際陽陰霧樹葉豐滿麗華'
SIMP_CHARS = '觉这为准备吗无与们个说对开关时间来里么后会让还学国体现点儿话湾义产实应该错误联系书写经历史发头长门问听见从给并将于处号种样数机买卖价钱军战斗胜败敌杀伤药术级层帐员单简检验组织总结果画声风云龙马鸟鱼猫车轮转动静进过达远边际阳阴雾树叶丰满丽华'
TRAD2SIMP = {ord(a): b for a, b in zip(TRAD_CHARS, SIMP_CHARS)}
TRAD_SET, SIMP_SET = set(TRAD_CHARS), set(SIMP_CHARS)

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
