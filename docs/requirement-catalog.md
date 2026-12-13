# 要求项目录（requirement catalog）

本文件由 `tools/gen_catalog_doc.py` 从 `tools/pcb_catalog.py` 生成，改动请改目录源文件后重跑脚本。

## 约定

- `item` 是标准答案与预测里的唯一键，取值固定为下表 19 个之一。
- `value` 使用目录里的规范写法（大小写、单位、空格），评分脚本做归一化后比对；带 `+/-x%` 的容差在比对时会被剥离。
- 每个要求项在资料包里有多处写法（每条 4 种短语模板），difficulty A 会把同一项写到 7-8 处且每处措辞不同，但取值一致。

## 清单

| item | 中文名 | 取值域 | 资料包里可能出现的写法 |
| --- | --- | --- | --- |
| `base_material` | 板材 | FR-4 / FR-4 high Tg 170 / aluminum 1.0 W/mK / Rogers 4350B | BASE MATERIAL: {v}<br>Material: {v}<br>Laminate {v}, UL 94V-0<br>base material per stack-up: {v} |
| `layer_count` | 层数 | 2 / 4 / 6 / 8 | Layer count: {v} layers<br>Stack-up: {w} layers<br>Layers: {v}L<br>{w}-layer construction |
| `board_thickness` | 板厚 | 1.0 mm / 1.2 mm / 1.6 mm / 2.0 mm | Board thickness: {v} +/-10%<br>Thickness {v}<br>Finished thickness {v} (tolerance +/-0.1 mm)<br>board thickness {v} after plating |
| `copper_thickness` | 铜厚 | 1 oz / 2 oz / 1 oz outer / 0.5 oz inner | Copper weight: {v}<br>Outer copper {v}<br>Copper {v} finished<br>copper thickness {v} |
| `surface_finish` | 表面处理 | lead-free HASL / ENIG (1 u" Au) / OSP / immersion tin | Surface finish: {v}<br>Finish: {v}<br>Surface treatment {v}<br>pad finish {v} |
| `mask_color` | 阻焊颜色 | green / blue / black / white / red | Solder mask: {v}<br>Mask colour {v}<br>Solder mask colour {v} both sides<br>mask {v} |
| `legend_color` | 字符颜色 | white / black | Legend: {v}<br>Silkscreen {v}<br>Legend colour {v}<br>silk {v} |
| `min_trace_width` | 最小线宽 | 4 mil / 5 mil / 6 mil / 8 mil | Min. trace width: {v}<br>Minimum line width {v}<br>Trace width {v} min<br>min track {v} |
| `min_trace_spacing` | 最小线距 | 4 mil / 5 mil / 6 mil / 8 mil | Min. trace spacing: {v}<br>Minimum gap {v}<br>Spacing {v} min<br>min space {v} |
| `min_drill` | 最小孔径 | 0.20 mm / 0.25 mm / 0.30 mm | Min. drill: {v}<br>Smallest drill {v}<br>Min hole size {v}<br>drill {v} min |
| `impedance` | 阻抗控制 | single-ended 50 ohm +/-10% / differential 90 ohm +/-10% / differential 100 ohm +/-10% | Impedance: {v}<br>Controlled impedance {v}<br>Impedance control {v}<br>impedance target {v} |
| `panelization` | 拼板方式 | 2 up V-cut / 4 up V-cut / 1 up (no panel) / 2 up routed | Panel: {v}<br>Panelization {v}<br>Delivery format {v}<br>panel {v} |
| `lead_time` | 交期 | 7 working days / 10 working days / 15 working days | Lead time: {v}<br>Delivery {v} after PO<br>We need them in {v}<br>lead time {v} |
| `packaging` | 包装方式 | vacuum + desiccant + humidity card / bulk carton, 25 pcs/stack | Packaging: {v}<br>Packing {v}<br>Ship in {v}<br>packaging {v} |
| `special_process` | 特殊工艺 | castellated holes / gold finger chamfer 45 deg / blind/buried vias / carbon ink | Special process: {v}<br>Requires {v}<br>Special: {v}<br>process note {v} |
| `test_requirement` | 测试要求 | flying probe 100% / fixture test 100% / no electrical test (sample only) | Electrical test: {v}<br>Test requirement {v}<br>We test with {v}<br>e-test {v} |
| `outline_tolerance` | 外形公差 | +/-0.10 mm / +/-0.15 mm | Outline tolerance: {v}<br>Profile tolerance {v}<br>Routing tolerance {v}<br>outline {v} |
| `solder_mask_bridge` | 阻焊桥宽 | >= 4 mil / >= 5 mil | Solder mask bridge: {v}<br>Mask dam {v}<br>Web width {v}<br>mask bridge {v} |
| `via_fill` | 过孔处理 | tented vias / open vias / via-in-pad filled + capped | Via treatment: {v}<br>Vias {v}<br>Vias: {v}<br>via {v} |

## 各难度类的候选项

- A 同项散落多处：`layer_count`、`min_trace_width`、`min_trace_spacing`、`min_drill`、`board_thickness`、`mask_color`、`surface_finish`、`copper_thickness`
- B 手写划改：`min_drill`、`board_thickness`、`min_trace_width`、`surface_finish`、`copper_thickness`、`mask_color`、`legend_color`
- C 邮件推翻：`surface_finish`、`lead_time`、`impedance`、`test_requirement`、`copper_thickness`、`min_trace_width`
- D 两处矛盾：`panelization`、`surface_finish`、`lead_time`、`impedance`、`copper_thickness`、`solder_mask_bridge`、`via_fill`
- E 全源缺失：`packaging`、`lead_time`、`outline_tolerance`、`solder_mask_bridge`、`test_requirement`、`special_process`、`via_fill`

## 30 个资料包的难点分布

| pack | 难点 | 对应要求项 |
| --- | --- | --- |
| P01 | A、E | - |
| P02 | A | - |
| P03 | B | - |
| P04 | C | - |
| P05 | A、E | - |
| P06 | B | - |
| P07 | C | - |
| P08 | D | - |
| P09 | A | - |
| P10 | B、E | - |
| P11 | C | - |
| P12 | D | - |
| P13 | A | - |
| P14 | B | - |
| P15 | C | - |
| P16 | D | - |
| P17 | E | - |
| P18 | A | - |
| P19 | B | - |
| P20 | C | - |
| P21 | D | - |
| P22 | A、E | - |
| P23 | B | - |
| P24 | C | - |
| P25 | D | - |
| P26 | A、E | - |
| P27 | B | - |
| P28 | C | - |
| P29 | D | - |
| P30 | D、E | - |
