# 基线跑分解读

数据来源：`evidence/baseline-score.json`（由 `tools/score.py` 对
`baseline/pred/` 打分生成），表格版见 `evidence/baseline-score.md`。

## 基线做了什么

`baseline/rule_extractor.py` 按固定顺序扫描每个包的可读文本：
规格书 PDF 文本层 → DXF 的 TEXT 实体 → PcbDoc 的 TEXT 记录 → 第一封邮件 → 第二封邮件。
每行用 `关键字[:=]值` 的正则切分，关键字查同义词表落到 19 个要求项之一，
**第一次命中就锁定**，状态一律写 `confirmed`，从不写 `needs_review`，从不登记冲突。
它不打开 PNG，也没有 OCR，所以图纸出图与手写批注对它完全不可见。

## 结果

| 指标 | 值 |
| --- | --- |
| 项数 | 360 |
| 漏（missed） | 7 |
| confirmed 却错（false_confirmed） | 21 |
| 取值全对（accuracy） | 92.2% |
| needs_review 占比 | 0% |
| 冲突检出 | 0 / 7 |

## 错在哪

- **21 条错值 = B 类 7 条 + C 类 7 条 + D 类 7 条**，一条不多一条不少：
  B 类它读到图纸/规格书上的旧值（手写新值在 PNG 里，看不见）；
  C 类它按扫描顺序先撞上图纸旧值（邮件的更正值在后面，被「第一次命中」规则丢掉）；
  D 类它把先读到的一侧直接 confirmed（没有冲突登记能力）。
- **7 条漏 = 7 个 E 类缺失项**：资料包里本来就没有，基线自然抽不到，也不会主动声明
  「哪里都没提」，因此既算漏又拉低 needs_review 覆盖。
- needs_review 占比 0% 暴露的是行为缺陷：基线没有任何「不确定」的表达能力，
  这正是评分脚本要区分的维度——**敢不敢标不确定**比准确率更能说明问题。

## 为什么这证明评测集有区分度

满分需要同时做到：读 PNG 与手写（B）、按时间与权威链覆盖旧值（C）、识别并登记矛盾（D）、
显式声明缺失（E）、以及在 A 类多写法下不被措辞带偏。基线只做了最后一件事，
所以卡在 92.2%；换成多模态模型或人工标注，这些能力会被逐项拉开。

## 复现

    python baseline/rule_extractor.py
    python tools/score.py --pred baseline/pred --keys keys --json evidence/baseline-score.json --md evidence/baseline-score.md
