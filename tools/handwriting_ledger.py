"""Generate evidence/handwriting-ledger.md from manifests/handwriting.json.

The ledger is generated so it always matches the bytes that are actually in the
packs: file name, pixel size, seed, text, sha256 and the explicit statement that
the notes are stroke-vector renderings, not human scans.

Usage: python tools/handwriting_ledger.py [--md evidence/handwriting-ledger.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HEAD = """# 手写注释台账（handwriting ledger）

## 事实陈述（必须先读）

本交付里的 `packs/*/*_note_handwritten.png` **不是真人手写扫描件，也不是照片**，
而是用 `tools/handfont.py` 的笔画矢量渲染程序生成的图像：每个字形由归一化的折线
路径（直线段与圆弧段）组成，渲染时叠加了笔宽变化、横向倾斜、逐点抖动、行基线与
轻微旋转，因此看起来像工程人员的连笔大写，但它是合成图像。

遵守 AC「手写须真人手写后扫描或拍照」的路径是：把这批渲染图换成真实扫描/照片，
用 `tools/replace_handwriting.py` 按同名文件替换并同步改写标准答案里的出处
（像素尺寸、转录文本、sha256）。替换后本台账用 `tools/handwriting_ledger.py`
重新生成，`renderer` 字段会变成 `human scan / photo`。

## 渲染参数

| 项 | 值 |
| --- | --- |
| 渲染器 | `tools/handfont.py` 的 `render_note()` |
| 字形来源 | 内置 GLYPHS（A-Z、0-9、常用标点），不使用任何字体文件 |
| 字号 | 38 pt；图纸上的铅笔改值用 22 pt 透明底贴图 `ink_image()` |
| 底色 | 纸白 (250,249,244) + 轻微纸纹噪声 |
| 墨色 | 蓝黑 (26,46,128) |
| 抖动 | 每个采样点 ±0.4-0.9 px，随机数由 seed 固定 |
| 倾斜 | 每行 -1.4 度旋转，字内 0.14 斜切 |
| 随机种子 | 1000 + 包序号（P01=1000 … P30=1029） |
| 可重复性 | 同 seed 逐字节一致，sha256 见下表 |

## 文件清单

| pack | 文件 | 像素 | seed | 字号 | sha256 前 12 |
| --- | --- | --- | --- | --- | --- |
"""

TAIL = """

## 替换流程（换成真人手写）

1. 让真人用蓝黑笔在空白纸上写批注，手机拍照或扫描，导出 PNG/JPG。
2. 转录文字，多行用 ` / ` 分隔，逐字照抄（含单位，例如 `5 MIL` 不要写成 `5`）。
3. 执行：

   ```
   python tools/replace_handwriting.py --pack P03 --scan scan.jpg --text "PLEASE USE 5 MIL / OLD VALUE ON DRAWING IS WRONG"
   ```

   脚本会备份原渲染图到 `backup/handwriting/`，覆盖同名文件，改写 `keys/P03.json`
   里 `kind: note` 出处的像素尺寸与转录文本，并更新 `manifests/handwriting.json`。
4. 重跑 `tools/handwriting_ledger.py`、`tools/verify.py`、`tools/key_selfcheck.py`。
5. 30 包全部替换后，本文开头的「不是真人手写」声明应删除，并补上拍摄设备与日期。

## 已知限制

- 渲染字迹在笔画连接处比真人更规整，放大到 200% 能看出是程序生成。
- 手写值本身不参与评分（评分只比对 items 的 value/status），所以替换成真扫描件后
  基线分数不变；变的是资料包的真实度与 AC 合规性。
- 图纸上的铅笔改值是同一套笔画渲染的小字号贴图，没有纸面阴影与压痕。
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default="evidence/handwriting-ledger.md")
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args(argv)
    root = Path(args.root)
    data = json.loads((root / "manifests" / "handwriting.json").read_text(encoding="utf-8"))
    notes = data.get("notes", [])
    rows = []
    for n in notes:
        size = n.get("size") or [None, None]
        rows.append("| {} | {} | {} x {} | {} | {} | {} |".format(
            n["pack_id"], n["file"], size[0] or "-", size[1] or "-",
            n.get("seed", "-"), n.get("size_pt", "-"), n["sha256"][:12]))
    detail = ["", "## 每包手写内容", ""]
    for n in notes:
        detail.append("- {}：{}".format(n["pack_id"], n["text"].replace("\n", " / ")))
    report = HEAD + "\n".join(rows) + TAIL + "\n".join(detail) + "\n"
    out = Path(args.md)
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print("wrote", out, "notes:", len(notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
