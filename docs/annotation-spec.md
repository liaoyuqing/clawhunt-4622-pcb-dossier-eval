# 标注规范（annotation spec）

本规范适用于「PCB 新订单资料包」评测集的**标准答案编写**与**作答（预测）文件编写**两侧；
两侧使用同一套字段与取值约定，评分脚本 `tools/score.py` 只认这份约定。

## 1. 资料包构成

每个资料包是一个目录 `packs/Pxx/`，固定 7 个文件、覆盖 6 种来源：

| 文件 | 来源类型（key 里的 kind） | 说明 |
| --- | --- | --- |
| `Pxx_spec.pdf` | `pdf1` / `pdf2` | 客户规格书，A4 两页，第 1 页规格表、第 2 页补充说明与修订记录，带文本层 |
| `Pxx_drawing.dxf` | `dxf` | CAD 图纸，R12 ASCII，NOTES 图层里是文字要求，OUTLINE 图层是板框 |
| `Pxx_board.PcbDoc` | `pcb` | Altium PCB ASCII 文本，`|RECORD=...|TEXT=...` 管道分隔记录 |
| `Pxx_sheet.png` | `png` | 图纸出图（栅格），要求以 NOTES 列表形式印在图上 |
| `Pxx_mail_01.eml` | `eml1` | 客户第一封邮件（询价/确认） |
| `Pxx_mail_02.eml` | `eml2` | 客户第二封邮件（设计评审后的更改，可能推翻图纸） |
| `Pxx_note_handwritten.png` | `note` | 手写批注（勘误/确认），本评测集为笔画矢量渲染，见 `evidence/handwriting-ledger.md` |

一份资料包里同一条要求通常出现在 2 处以上；difficulty A 的项会出现在 7-8 处。

## 2. 标准答案文件（keys/Pxx.json）

```json
{
  "pack_id": "P01",
  "title": "...", "customer": "...", "project": "...", "rev": "D",
  "source_files": ["P01_spec.pdf", "..."],
  "difficulties": {"A": "layer_count", "E": "lead_time"},
  "items": [
    {
      "id": "P01-01",
      "item": "layer_count",
      "label": "层数",
      "value": "8",
      "status": "confirmed",
      "difficulty": ["A"],
      "note": "同一要求在本资料包的 8 处以上位置以不同写法出现，取值一致",
      "sources": [
        {"file": "P01_spec.pdf", "kind": "pdf1",
         "loc": "PDF 第 1 页 规格表 第 2 行（y=688pt）",
         "quote": "Layer count: 8 layers", "role": "authoritative"}
      ]
    }
  ],
  "conflicts": [],
  "missing_items": []
}
```

字段约定：

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | `包号-序号`，包内唯一 |
| `item` | 是 | 要求项 id，取值见 `docs/requirement-catalog.md`，包内不重复 |
| `value` | 是 | 规范取值；缺失项写 `not mentioned`；矛盾项写 `unresolved: A vs B` |
| `status` | 是 | `confirmed` 或 `needs_review`，判定见第 3 节 |
| `difficulty` | 是 | `[]` 或 `A`-`E` 的子集，只标本包刻意植入的难点 |
| `sources` | 是 | 至少 1 处出处（缺失项可为空数组），见第 4 节 |
| `note` | 建议 | 一句话说明为什么是这个取值/为什么需要复核 |

`conflicts` 每条形如 `{"item", "a": {"file","value"}, "b": {"file","value"}, "desc"}`；
`missing_items` 是 `item` id 的数组，必须与该包 `value == "not mentioned"` 的项完全对应。

## 3. status 判定

| 情形 | status | 说明 |
| --- | --- | --- |
| 多处来源写法不同但取值一致 | `confirmed` | difficulty A 的标准结果，措辞差异不是冲突 |
| 图纸/规格书上的旧值被手写批注划改 | `confirmed`，取**手写新值** | 新值出处标 `role: authoritative`，旧值出处标 `role: superseded` 并给 `superseded_value` |
| 后到的邮件明确推翻图纸/规格书 | `confirmed`，取**邮件新值** | 同上：邮件 authoritative、图纸 superseded；判断依据是邮件正文声明的修订意图与日期 |
| 两处来源给出不同取值且无先后/权威关系 | `needs_review`，值写 `unresolved: A vs B` | 同时在 `conflicts` 里登记 a/b |
| 六种来源都没提到该项 | `needs_review`，值写 `not mentioned` | 同时登记进 `missing_items` |
| 来源只给了范围/含糊表述，无法落成单一值 | `needs_review` | note 里写清含糊点 |

判定原则：**先看时间与权威链，再看数量**。多数写法一致不代表对；一封日期更晚、明确说「以此为准」的邮件可以单点覆盖图纸。

## 4. 出处写法（sources）

- `file`：包内文件名，必须真实存在。
- `kind`：`pdf1`/`pdf2`/`dxf`/`pcb`/`png`/`eml1`/`eml2`/`note`，决定 `loc` 的格式与复核方式。
- `loc`：人能按着找到的位置。
  - PDF：`PDF 第 N 页 规格表 第 M 行（y=688pt）`
  - DXF：`DXF ENTITIES 第 N 个 TEXT 实体（图层 NOTES，插入点 120.0,200.0）`
  - PcbDoc：`PcbDoc TEXT 记录第 N 条（Layer=Top Overlay，x=..., y=...）`
  - PNG：`图纸 PNG 1240x1754 NOTES 第 N 行（x=66,y=860）`
  - EML：`邮件正文 第 N 段`
  - 手写：`手写注释 PNG 1080x348 第 N 行（y=88-137）`
- `quote`：**逐字**摘自该来源的原文（PDF 用文本层、邮件用正文、DXF/PCB 用 TEXT 值）。
  `tools/verify.py` 会逐条回查文本类来源，摘不全就报错——这是防止「凭印象写出处」的硬闸。
- `role`：`authoritative`（定稿依据）/ `secondary`（佐证）/ `superseded`（被覆盖的旧值，必须配 `superseded_value`）。
- 图片与手写出处无法逐字回查，靠 `loc` 的坐标 + 渲染时的文本清单核对。

## 5. 难点标注（difficulty）

| 类 | 定义 | 资料包里的形态 | 标准答案应有的样子 |
| --- | --- | --- | --- |
| A | 同一条要求散落 7-8 处、写法各不相同 | PDF 表格行、DXF NOTES、PcbDoc TEXT、图纸 NOTES 两行、两封邮件、规格书补充页 | `confirmed`，sources 6-9 条，`difficulty: ["A"]` |
| B | 手写把图纸上的值划掉写新值 | 图纸 NOTES 上双划线 + 手写新值，PDF/DXF 仍是旧值 | `confirmed` 取新值，旧值出处 `role: superseded` |
| C | 邮件推翻图纸 | 图纸/规格书旧值，第二封邮件明确更正 | `confirmed` 取邮件值，旧值出处 `role: superseded` |
| D | 两处说法互相矛盾、无先后 | 规格书与 CAD 各说一个值 | `needs_review` + `conflicts` 一条 |
| E | 某常见项哪里都没提 | 全包零出处 | `needs_review` + `value: "not mentioned"` + `missing_items` |

同一包可叠加多个难点（如 A+E）。30 包的分布见 `docs/requirement-catalog.md` 末表与 `evidence/coverage-matrix.md`。

## 6. 作答（预测）文件格式

一个包一个 JSON，文件名 = `包号.json`，放进同一个目录：

```json
{
  "pack_id": "P01",
  "items": [
    {"item": "layer_count", "value": "8", "status": "confirmed",
     "sources": [{"file": "P01_spec.pdf", "loc": "PDF 第 1 页 第 2 行"}]}
  ],
  "conflicts": [
    {"item": "panelization",
     "a": {"file": "P08_spec.pdf", "value": "2 up routed"},
     "b": {"file": "P08_drawing.dxf", "value": "2 up V-cut"}}
  ]
}
```

- 没找到的项**可以整条不写**（记为 missed），也可以写空值；写了错值且 `status: confirmed` 记为 false_confirmed。
- 拿不准就写 `needs_review`——评分脚本不会因为标了复核而罚分，但会统计 `needs_review_ratio`，标太多说明没读出结论。
- 冲突项即使只在 `items` 里标了 `needs_review` 且取值命中任一侧，也算检出；在 `conflicts` 里列全两侧更稳。

## 7. 评分口径（tools/score.py）

| 指标 | 定义 |
| --- | --- |
| `missed` | 标准答案里有值、预测里没有该 item 或值为空/not mentioned 的条数 |
| `false_confirmed` | 预测标 `confirmed` 但取值错误（含：冲突项只认一侧没标复核、缺失项被编出一个值） |
| `needs_review_ratio` | 预测标 `needs_review` 的条数 / 标准答案项数 |
| `conflict_detection_rate` | 预测正确登记的冲突条数 / 标准答案冲突条数（两侧取值需对上，顺序无关） |
| `accuracy` | 取值完全正确的条数 / 总项数（`confirmed` 与 `needs_review` 都算） |

取值比对先归一化：小写、去首尾标点、合并空白、`µ`→`u`、`+/-10%` 容差剥离、`6mil`→`6 mil`、层数 `8L`/`8 layers`→`8 l`。
归一化后仍不等即判错——本评测集**不接受近似值**，`1.6 mm` 与 `1.6mm` 等价，`1.6 mm` 与 `1.5 mm` 不等价。

## 8. 标注 SOP

1. 先读 `Pxx_spec.pdf` 第 1 页，建立要求项骨架。
2. 读 DXF 与 PcbDoc 的 TEXT，补齐表格外的备注（手写/邮件经常只改这里出现的项）。
3. 看 `Pxx_sheet.png` 的 NOTES 与划线痕迹，确认哪些印刷值被手写覆盖。
4. 按日期读两封邮件：较晚且明确声明的更正值优先。
5. 逐项落 `sources`，`quote` 复制原文，不凭记忆改写。
6. 汇总 `conflicts` 与 `missing_items`，跑 `tools/verify.py` 直到零问题。
7. 用 `tools/score.py` 自查：拿标准答案当预测应得满分（见 `evidence/key-selfcheck.md`）。

## 9. 常见错误

- 把 difficulty A 的措辞差异当成冲突（取值一致就不是冲突）。
- 看到图纸就抄，忽略更晚的邮件（C 类的坑）。
- 只看 PNG 不看手写批注（B 类的坑）。
- 冲突项硬选一个值并标 `confirmed`（false_confirmed，且冲突检出率为 0）。
- 缺失项留空不报（既 missed 又拉低 needs_review 覆盖率）。
