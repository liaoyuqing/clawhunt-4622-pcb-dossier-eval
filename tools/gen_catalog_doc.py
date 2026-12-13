"""Regenerate docs/requirement-catalog.md from tools/pcb_catalog.py.

Keeping the document generated means the catalogue in the docs can never drift
from the catalogue the packs were built with.

Usage: python tools/gen_catalog_doc.py [--out docs/requirement-catalog.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pcb_catalog as cat  # noqa: E402

HEADER = """# 要求项目录（requirement catalog）

本文件由 `tools/gen_catalog_doc.py` 从 `tools/pcb_catalog.py` 生成，改动请改目录源文件后重跑脚本。

## 约定

- `item` 是标准答案与预测里的唯一键，取值固定为下表 19 个之一。
- `value` 使用目录里的规范写法（大小写、单位、空格），评分脚本做归一化后比对；带 `+/-x%` 的容差在比对时会被剥离。
- 每个要求项在资料包里有多处写法（每条 4 种短语模板），difficulty A 会把同一项写到 7-8 处且每处措辞不同，但取值一致。

## 清单
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/requirement-catalog.md")
    args = ap.parse_args(argv)
    lines = [HEADER, "| item | 中文名 | 取值域 | 资料包里可能出现的写法 |", "| --- | --- | --- | --- |"]
    for item_id, spec in cat.ITEMS.items():
        values = " / ".join(spec["values"])
        phrases = "<br>".join(p.replace("|", "\\|") for p in spec["phrases"])
        lines.append("| `{}` | {} | {} | {} |".format(item_id, spec["label"], values, phrases))
    lines += ["", "## 各难度类的候选项", ""]
    for name, key in (("A 同项散落多处", "A_CANDIDATES"), ("B 手写划改", "B_CANDIDATES"),
                      ("C 邮件推翻", "C_CANDIDATES"), ("D 两处矛盾", "D_CANDIDATES"),
                      ("E 全源缺失", "ABSENT_CANDIDATES")):
        lines.append("- {}：{}".format(name, "、".join("`{}`".format(x) for x in getattr(cat, key))))
    lines += ["", "## 30 个资料包的难点分布", "", "| pack | 难点 | 对应要求项 |", "| --- | --- | --- |"]
    for pid, diffs in sorted(cat.DIFFICULTY_PLAN.items()):
        lines.append("| {} | {} | - |".format(pid, "、".join(diffs)))
    text = "\n".join(lines) + "\n"
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("wrote {} ({} items)".format(out, len(cat.ITEMS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
