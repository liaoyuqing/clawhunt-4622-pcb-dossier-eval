# 手写注释台账（handwriting ledger）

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
| P01 | P01_note_handwritten.png | 846 x 342 | 1000 | 38 | fdec3c881c52 |
| P02 | P02_note_handwritten.png | 916 x 344 | 1001 | 38 | 3f68ac238b63 |
| P03 | P03_note_handwritten.png | 1080 x 348 | 1002 | 38 | 0e6c6dcf401d |
| P04 | P04_note_handwritten.png | 1070 x 346 | 1003 | 38 | 122577461433 |
| P05 | P05_note_handwritten.png | 958 x 344 | 1004 | 38 | c4ef36537d22 |
| P06 | P06_note_handwritten.png | 1080 x 348 | 1005 | 38 | 93e88b4e2eb8 |
| P07 | P07_note_handwritten.png | 1070 x 346 | 1006 | 38 | 81d64d332b05 |
| P08 | P08_note_handwritten.png | 1042 x 346 | 1007 | 38 | ae934d7201cf |
| P09 | P09_note_handwritten.png | 846 x 342 | 1008 | 38 | b2a232f6e8f7 |
| P10 | P10_note_handwritten.png | 1080 x 348 | 1009 | 38 | 6cc855dbc105 |
| P11 | P11_note_handwritten.png | 1070 x 346 | 1010 | 38 | ad9a50dc7698 |
| P12 | P12_note_handwritten.png | 1163 x 350 | 1011 | 38 | 571ecbcb6385 |
| P13 | P13_note_handwritten.png | 958 x 344 | 1012 | 38 | 6df93e075c0c |
| P14 | P14_note_handwritten.png | 1080 x 348 | 1013 | 38 | ff077c358dec |
| P15 | P15_note_handwritten.png | 1121 x 348 | 1014 | 38 | 09842c7cb193 |
| P16 | P16_note_handwritten.png | 1098 x 348 | 1015 | 38 | 570cb01fa0ba |
| P17 | P17_note_handwritten.png | 944 x 344 | 1016 | 38 | b779bfb8fd6d |
| P18 | P18_note_handwritten.png | 916 x 344 | 1017 | 38 | 235005de41a8 |
| P19 | P19_note_handwritten.png | 1080 x 348 | 1018 | 38 | d922191cd3c2 |
| P20 | P20_note_handwritten.png | 1070 x 346 | 1019 | 38 | 1fa2b26c4b53 |
| P21 | P21_note_handwritten.png | 1023 x 346 | 1020 | 38 | a8f67e18b9c2 |
| P22 | P22_note_handwritten.png | 846 x 342 | 1021 | 38 | db02b52bb68e |
| P23 | P23_note_handwritten.png | 1080 x 348 | 1022 | 38 | c84a86ebb28b |
| P24 | P24_note_handwritten.png | 1070 x 346 | 1023 | 38 | b51c3629053f |
| P25 | P25_note_handwritten.png | 1023 x 346 | 1024 | 38 | 3dd11f91f141 |
| P26 | P26_note_handwritten.png | 916 x 344 | 1025 | 38 | 5c8056b13fad |
| P27 | P27_note_handwritten.png | 1080 x 348 | 1026 | 38 | 21556a6a7db0 |
| P28 | P28_note_handwritten.png | 1070 x 346 | 1027 | 38 | d43648e9bae6 |
| P29 | P29_note_handwritten.png | 1042 x 346 | 1028 | 38 | 6c3ae02e1c75 |
| P30 | P30_note_handwritten.png | 1098 x 348 | 1029 | 38 | d88082d2498f |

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

## 每包手写内容

- P01：LAYER COUNT 8 OK / CONFIRMED BY CUSTOMER
- P02：MIN TRACE WIDTH 4 MIL OK / CONFIRMED BY CUSTOMER
- P03：PLEASE USE 5 MIL / OLD VALUE ON DRAWING IS WRONG
- P04：USE FIXTURE TEST 100% / SEE MAIL 2 - DRAWING IS STALE
- P05：BOARD THICKNESS 2.0 MM OK / CONFIRMED BY CUSTOMER
- P06：PLEASE USE GREEN / OLD VALUE ON DRAWING IS WRONG
- P07：USE LEAD-FREE HASL / SEE MAIL 2 - DRAWING IS STALE
- P08：PLEASE CONFIRM PANELIZATION / WE SEE TWO DIFFERENT VALUES
- P09：LAYER COUNT 8 OK / CONFIRMED BY CUSTOMER
- P10：PLEASE USE 4 MIL / OLD VALUE ON DRAWING IS WRONG
- P11：USE 1 OZ / SEE MAIL 2 - DRAWING IS STALE
- P12：PLEASE CONFIRM COPPER THICKNESS / WE SEE TWO DIFFERENT VALUES
- P13：BOARD THICKNESS 2.0 MM OK / CONFIRMED BY CUSTOMER
- P14：PLEASE USE BLACK / OLD VALUE ON DRAWING IS WRONG
- P15：USE DIFFERENTIAL 90 OHM +/-10% / SEE MAIL 2 - DRAWING IS STALE
- P16：PLEASE CONFIRM SURFACE FINISH / WE SEE TWO DIFFERENT VALUES
- P17：SHIP TO DOCK 3 / ATTN WAREHOUSE RECEIVING
- P18：MIN TRACE WIDTH 4 MIL OK / CONFIRMED BY CUSTOMER
- P19：PLEASE USE 2 OZ / OLD VALUE ON DRAWING IS WRONG
- P20：USE 15 WORKING DAYS / SEE MAIL 2 - DRAWING IS STALE
- P21：PLEASE CONFIRM VIA FILL / WE SEE TWO DIFFERENT VALUES
- P22：MASK COLOR GREEN OK / CONFIRMED BY CUSTOMER
- P23：PLEASE USE 1.2 MM / OLD VALUE ON DRAWING IS WRONG
- P24：USE 6 MIL / SEE MAIL 2 - DRAWING IS STALE
- P25：PLEASE CONFIRM IMPEDANCE / WE SEE TWO DIFFERENT VALUES
- P26：MIN TRACE WIDTH 4 MIL OK / CONFIRMED BY CUSTOMER
- P27：PLEASE USE GREEN / OLD VALUE ON DRAWING IS WRONG
- P28：USE FIXTURE TEST 100% / SEE MAIL 2 - DRAWING IS STALE
- P29：PLEASE CONFIRM PANELIZATION / WE SEE TWO DIFFERENT VALUES
- P30：PLEASE CONFIRM SURFACE FINISH / WE SEE TWO DIFFERENT VALUES
