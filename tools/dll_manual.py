# -*- coding: utf-8 -*-
"""Manual overrides for the strings the model cannot fit.

Two kinds:
  * spacing: the model inserts a space before a trailing digit, which costs one
    character; removing it fits the budget.
  * audio / file names: never displayed, must stay untouched.
"""
import sys, io, os, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
UI = r"F:\WorkSpace\Yado2\work\ui"

# 日文 -> 中文，均已核对字数
MANUAL = {
    '最終更新日': '最后更新',
    '冒険者の宿２': '冒险者旅馆2',
    '挿入1': '插入1', '挿入2': '插入2', '挿入4': '插入4',
    '売春1': '卖春1', '売春3': '卖春3', '売春4': '卖春4', '売春5': '卖春5',
    '悪戯2': '恶作剧2',
    '青姦1': '野合1', '青姦2': '野合2', '青姦3': '野合3',
    '宿内奉仕1': '馆内奉1', '宿内奉仕2': '馆内奉2', '宿内奉仕3': '馆内奉3',
    '宿内奉仕4': '馆内奉4', '宿内奉仕5': '馆内奉5', '宿内奉仕6': '馆内奉6',
    '宿内挿入2': '馆内插2',
    '冒険者の宿２ 体験版': '冒险者旅馆2体验',
    '冒険者の宿２ ぱっち１ 結合済': '冒险者旅馆2补丁1',
    '冒険者の宿２ ぱっち２ 単体': '冒险者旅馆2补丁2',
    '冒険者の宿２ ぱっち２ 結合済': '冒险者旅馆2补丁2',
    'www.GetAudioClip失敗': 'GetAudioClip失败',
    '>をdouble型に変換できません': '无法转为double类型',
}

def main():
    rows = []
    with open(os.path.join(UI, 'dll_out.tsv'), encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) >= 4 and p[0] != 'src':
                rows.append(p)
    fixed = 0
    out = []
    for src, tr, st, bud in rows:
        b = int(bud)
        if src in MANUAL:
            cand = MANUAL[src]
            if len(cand) <= b:
                tr, st, fixed = cand, 'ok', fixed + 1
        out.append((src, tr, st, b))
    with open(os.path.join(UI, 'dll_final.tsv'), 'w', encoding='utf-8', newline='') as f:
        f.write(chr(9).join(['src', 'translation', 'status', 'budget']) + chr(10))
        for src, tr, st, b in out:
            f.write(chr(9).join([src, tr, st, str(b)]) + chr(10))
    ok = sum(1 for r in out if r[2] == 'ok')
    print("manual fixed:", fixed)
    print("total ok:", ok, "/", len(out))

if __name__ == '__main__':
    main()
