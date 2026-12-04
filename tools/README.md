# tools 使用说明

这些脚本是**开发过程中实际使用的版本**，为便于复现而原样保留。

## 关于路径

脚本里硬编码了作者的本地路径（`F:\WorkSpace\Yado2` 和游戏安装目录），
直接运行前需要按自己的环境批量替换：

```bash
# 在 tools/ 下，把所有脚本里的旧路径替换为新路径
sed -i 's|F:\\WorkSpace\\Yado2|<你的工作目录>|g' *.py
sed -i 's|D:\\BaiduNetdiskDownload\\littleGame\\冒険者の宿２本体20231110|<你的游戏目录>|g' *.py
```

PowerShell：

```powershell
Get-ChildItem *.py | ForEach-Object {
    (Get-Content $_.FullName -Raw) -replace 'F:\\WorkSpace\\Yado2', 'D:\Yado2' |
        Set-Content $_.FullName -NoNewline
}
```

## 依赖

```bash
pip install UnityPy dnfile asmres
```

Python 3.12（UnityPy 1.25.2 的部分依赖是 cp312 的二进制轮子）。

## 构建顺序

顺序不能颠倒，后一步依赖前一步的产物：

```bash
# 1. 剧本
python tools/mt_prep.py
python tools/translate_all.py
python tools/repair.py
python tools/rebuild.py
python tools/patch.py --table work/ja/final_table.json \
    --choices work/ja/final_choices.json --out build/resources_final.dll

# 2. UI（TMP + DLL 主体）
python tools/ui_apply.py

# 3. 画廊标签（必须最后按偏移写，第 2 步会重建 DLL）
python tools/dll_labels.py

# 4. 标题与弹窗细节
python tools/final_tweaks.py

# 5. HUD 场景
python tools/level_patch2.py

# 6. 部署
python tools/deploy.py all
python tools/deploy.py verify
```

## 验证

```bash
python tools/integrity.py    # 条目数/偏移/标签/内嵌 NUL
python tools/titlevfy.py     # 六个标题槽位
python tools/dump_table.py   # 导出 521 条译文对照表
```

## 关键约束

**任何对象的字节数都不能变。** 详见 `docs/技术文档.md` 的「六个致命教训」。
