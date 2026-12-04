# -*- coding: utf-8 -*-
"""Yado2 translation replacement pipeline (Japanese source).

Patches the JAPANESE copies of the TextAssets inside resources.assets:
  --table    { script: [[ja_source, zh_target], ...] }  dialogue/narration lines
  --choices  { ja_value: zh_value }                     [選択肢 t="..."] labels

UnityPy re-serializes the whole file, so replacement text may be any length.
"""
import sys, os, io, json, argparse, hashlib, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, r"F:\WorkSpace\Yado2\pylibs")

ROOT = r"F:\WorkSpace\Yado2"
GAME = r"D:\BaiduNetdiskDownload\littleGame\冒険者の宿２本体20231110"
ASSETS = os.path.join(GAME, "Yado2_Data", "resources.assets")
BACKUP = os.path.join(ROOT, "backup", "resources.assets.orig")
BUILD = os.path.join(ROOT, "build")

def align4(n):
    return (n + 3) & ~3

def split_raw(raw):
    raw = bytes(raw)
    nlen = int.from_bytes(raw[0:4], 'little')
    name = raw[4:4+nlen].decode('utf-8', 'replace')
    o = align4(4 + nlen)
    dlen = int.from_bytes(raw[o:o+4], 'little')
    return name, raw[o+4:o+4+dlen]

def build_raw(name, payload):
    nb = name.encode('utf-8')
    out = bytearray()
    out += len(nb).to_bytes(4, 'little')
    out += nb
    out += b'\x00' * (align4(len(out)) - len(out))
    out += len(payload).to_bytes(4, 'little')
    out += payload
    if len(out) % 4:
        out += b'\x00' * (4 - len(out) % 4)
    return bytes(out)

def decode_payload(b):
    if b[:2] == b'\xff\xfe': return b[2:].decode('utf-16-le'), 'utf-16-le'
    if b[:3] == b'\xef\xbb\xbf': return b[3:].decode('utf-8'), 'utf-8'
    try: return b.decode('utf-8'), 'utf-8'
    except UnicodeDecodeError: return b.decode('utf-16-le'), 'utf-16-le'

def encode_payload(text, enc):
    return (b'\xff\xfe' + text.encode('utf-16-le')) if enc == 'utf-16-le' \
        else (b'\xef\xbb\xbf' + text.encode('utf-8'))

CHOICE_T = re.compile(r'(\[選択肢\b[^\]]*?\bt\s*=\s*")([^"]*)(")')

def apply_choices(text, choices):
    n = 0
    def rep(m):
        nonlocal n
        v = m.group(2)
        if v in choices:
            n += 1
            return m.group(1) + choices[v] + m.group(3)
        return m.group(0)
    return CHOICE_T.sub(rep, text), n

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--table', default=None)
    ap.add_argument('--choices', default=None)
    ap.add_argument('--out', default=os.path.join(BUILD, 'resources.assets'))
    ap.add_argument('--src', default=None)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    src = a.src or (BACKUP if os.path.exists(BACKUP) else ASSETS)
    table = json.load(open(a.table, encoding='utf-8')) if a.table else {}
    choices = json.load(open(a.choices, encoding='utf-8')) if a.choices else {}
    os.makedirs(BUILD, exist_ok=True)

    import UnityPy
    print("source:", src)
    env = UnityPy.load(src)
    f = env.files[src]

    ja_pid = {}
    idx_path = os.path.join(ROOT, 'work', 'ja', 'ja_index.json')
    if os.path.exists(idx_path):
        for e in json.load(open(idx_path, encoding='utf-8')):
            ja_pid[e['name']] = e['pid']

    report, unmatched = [], []
    choice_hits = 0
    for obj in env.objects:
        if obj.type.name != 'TextAsset':
            continue
        raw = bytes(obj.get_raw_data())
        name, payload = split_raw(raw)
        want = ja_pid.get(name)
        if want is not None and obj.path_id != want:
            continue
        if name not in table and not choices:
            continue
        text, enc = decode_payload(payload)
        orig = text
        hits = 0
        for s, d in table.get(name, []):
            if s in text:
                hits += text.count(s)
                text = text.replace(s, d)
            else:
                unmatched.append((name, s[:40]))
        if choices:
            text, ch = apply_choices(text, choices)
            choice_hits += ch
            hits += ch
        if hits and text != orig:
            obj.set_raw_data(build_raw(name, encode_payload(text, enc)))
            report.append((obj.path_id, name, enc, hits, len(payload)))

    print(f"patched objects: {len(report)}   choice replacements: {choice_hits}")
    for pid, name, enc, hits, old in report[:20]:
        tag = ' <-- JA' if ja_pid.get(name) == pid else ''
        print(f"   pid={pid:<6} {name:<14} {enc:<10} repl={hits}{tag}")
    if len(report) > 20:
        print(f"   ... {len(report) - 20} more")
    if unmatched:
        print(f"unmatched dialogue sources: {len(unmatched)}")
        for n, s in unmatched[:10]:
            print(f"   {n}: {s!r}")
    if a.dry_run:
        print("dry-run: not saving")
        return
    data = f.save()
    open(a.out, 'wb').write(data)
    print("wrote", a.out, len(data), "bytes  md5", hashlib.md5(data).hexdigest())

if __name__ == '__main__':
    main()
