"""Document renderers for the PCB order-dossier eval set.

Six source kinds are produced, all synthetic: Altium PCB ASCII export, DXF
R12 text drawing, PDF fabrication spec with a real text layer, PNG drawing
sheet (printed), RFC 822 email and a stroke-rendered handwriting note.

Each builder returns the list of source locations (page / layer / pixel
coordinates) for the requirement quotes it was given, so keys always point at
something that really exists in the file.
"""
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

LW, LH = 1240, 1754  # A4 at 150 dpi
INK = (34, 48, 126)


def _font(size, mono=False):
    import matplotlib

    name = "DejaVuSansMono.ttf" if mono else "DejaVuSans.ttf"
    path = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / name
    try:
        return ImageFont.truetype(str(path), size)
    except Exception:
        try:
            return ImageFont.truetype("DejaVuSansMono.ttf" if mono else "DejaVuSans.ttf", size)
        except Exception:
            return ImageFont.load_default()


# ---------------------------------------------------------------- Altium PCB ASCII
def build_pcb(path, meta, quotes):
    lines = [
        "PCB ASCII FILE  -  ALTIUM DESIGNER 24.0.1  (ASCII export, not binary .PcbDoc)",
        "|RECORD=Board|BOARDNAME={name}|VERSION=1.0|SHEETWIDTH=1200|SHEETHEIGHT=800".format(name=meta["board_name"]),
        "|RECORD=LayerStack|STACKID=1|TOTALLAYERS={n}|SURFACE=FINISHED".format(n=meta["layers"]),
        "|RECORD=Text|LAYER=Mechanical 1|TEXT=PROJECT {proj} / REV {rev}".format(proj=meta["project"], rev=meta["rev"]),
        "|RECORD=Text|LAYER=Mechanical 1|TEXT=CUSTOMER P/N {pn}".format(pn=meta["pn"]),
    ]
    locs = []
    for i, q in enumerate(quotes):
        x = 2400 + (i % 3) * 900
        y = 1600 - i * 60
        lines.append("|RECORD=Text|LAYER=Top Overlay|TEXT={q}|X={x}|Y={y}|HEIGHT=18|WIDTH=2".format(q=q, x=x, y=y))
        locs.append("PcbDoc ASCII |RECORD=Text 第 {0} 个 TEXT 记录（图层 Top Overlay，X={1} Y={2}）".format(i + 1, x, y))
    lines.append("|RECORD=Pad|LAYER=Multi-Layer|X=1800|Y=1200|PADSIZE=60|HOLESIZE=28")
    lines.append("|RECORD=Track|LAYER=Top Layer|WIDTH=6|X1=900|Y1=1100|X2=1600|Y2=1100")
    lines.append("|RECORD=Via|LAYER=Multi-Layer|X=1300|Y=900|DIAMETER=40|HOLESIZE=20")
    lines.append("|RECORD=Text|LAYER=Top Overlay|TEXT=SHEET 1 OF 1")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return locs


# ---------------------------------------------------------------- DXF R12
def build_dxf(path, meta, quotes):
    pairs = []

    def add(*kv):
        for code, val in kv:
            pairs.append("{0}\n{1}".format(code, val))

    add((0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1009"),
        (9, "$INSBASE"), (10, "0.0"), (20, "0.0"), (30, "0.0"),
        (9, "$EXTMIN"), (10, "0.0"), (20, "0.0"), (30, "0.0"),
        (9, "$EXTMAX"), (10, "420.0"), (20, "297.0"), (30, "0.0"),
        (0, "ENDSEC"),
        (0, "SECTION"), (2, "TABLES"),
        (0, "TABLE"), (2, "LAYER"), (70, "2"))
    for lname, color in (("OUTLINE", "1"), ("NOTES", "7"), ("DIM", "3"), ("TITLE", "5")):
        add((0, "LAYER"), (2, lname), (70, "0"), (62, color), (6, "CONTINUOUS"))
    add((0, "ENDTAB"), (0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES"))

    # board outline + two cut-outs + dimension lines
    for x1, y1, x2, y2 in ((40, 60, 320, 60), (320, 60, 320, 240), (320, 240, 40, 240), (40, 240, 40, 60)):
        add((0, "LINE"), (8, "OUTLINE"), (10, "{0}.0".format(x1)), (20, "{0}.0".format(y1)), (30, "0.0"),
            (11, "{0}.0".format(x2)), (21, "{0}.0".format(y2)), (31, "0.0"))
    for cx, cy, r in ((60, 80, 3.2), (300, 80, 3.2), (60, 220, 3.2), (300, 220, 3.2)):
        add((0, "CIRCLE"), (8, "OUTLINE"), (10, "{0}.0".format(cx)), (20, "{0}.0".format(cy)), (30, "0.0"),
            (40, "{0:.2f}".format(r)))
    add((0, "LINE"), (8, "DIM"), (10, "40.0"), (20, "270.0"), (30, "0.0"),
        (11, "320.0"), (21, "270.0"), (31, "0.0"))
    add((0, "TEXT"), (8, "DIM"), (10, "170.0"), (20, "274.0"), (30, "0.0"), (40, "3.5"), (1, "140.0"))
    add((0, "LINE"), (8, "DIM"), (10, "355.0"), (20, "60.0"), (30, "0.0"),
        (11, "355.0"), (21, "240.0"), (31, "0.0"))
    add((0, "TEXT"), (8, "DIM"), (10, "358.0"), (20, "148.0"), (30, "0.0"), (40, "3.5"), (1, "90.0"))

    locs = []
    y = 200.0
    for i, q in enumerate(quotes):
        add((0, "TEXT"), (8, "NOTES"), (10, "120.0"), (20, "{0:.1f}".format(y)), (30, "0.0"),
            (40, "3.2"), (1, q))
        locs.append("DXF ENTITIES 第 {0} 个 TEXT 实体（图层 NOTES，插入点 120.0,{1:.1f}）".format(i + 1, y))
        y -= 12.0
    for i, (label, value) in enumerate((("PROJECT", meta["project"]), ("REV", meta["rev"]),
                                        ("P/N", meta["pn"]), ("SCALE", "1:1"))):
        add((0, "TEXT"), (8, "TITLE"), (10, "120.0"), (20, "{0:.1f}".format(40.0 - i * 8)),
            (30, "0.0"), (40, "3.0"), (1, "{0} {1}".format(label, value)))
    add((0, "ENDSEC"), (0, "EOF"))
    path.write_text("\n".join(pairs) + "\n", encoding="utf-8")
    return locs


# ---------------------------------------------------------------- PDF spec sheet
def build_pdf(path, meta, page1, page2):
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4

    def header(page_title):
        c.setFont("Helvetica-Bold", 15)
        c.drawString(20 * mm, height - 22 * mm, "FABRICATION SPECIFICATION")
        c.setFont("Helvetica", 9)
        c.drawString(20 * mm, height - 29 * mm,
                     "Project {0}   P/N {1}   Rev {2}   {3}".format(
                         meta["project"], meta["pn"], meta["rev"], page_title))
        c.line(20 * mm, height - 33 * mm, width - 20 * mm, height - 33 * mm)

    header("Page 1 - requirements")
    y = height - 45 * mm
    locs1 = []
    for i, q in enumerate(page1):
        c.setFont("Helvetica", 10)
        c.drawString(24 * mm, y, q)
        c.setDash(1, 2)
        c.setLineWidth(0.2)
        c.line(24 * mm, y - 2, width - 22 * mm, y - 2)
        c.setDash()
        locs1.append("PDF 第 1 页 规格表 第 {0} 行（y={1:.0f}pt）".format(i + 1, y))
        y -= 9.2 * mm
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(24 * mm, 30 * mm,
                 "This specification is issued by the customer and overrides the drawing where it is newer.")
    c.showPage()

    header("Page 2 - notes and revisions")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(24 * mm, height - 45 * mm, "NOTES")
    y = height - 55 * mm
    locs2 = []
    for i, q in enumerate(page2):
        c.setFont("Helvetica", 10)
        c.drawString(24 * mm, y, "{0}. {1}".format(i + 1, q))
        locs2.append("PDF 第 2 页 NOTES 第 {0} 条（y={1:.0f}pt）".format(i + 1, y))
        y -= 8.0 * mm
    y -= 6 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(24 * mm, y, "REVISION HISTORY")
    y -= 8 * mm
    c.setFont("Helvetica", 9)
    for row in ("A   first issue            2026-09-18",
                "B   stack-up changed       2026-10-02",
                "{0}   customer comments      2026-11-05".format(meta["rev"])):
        c.drawString(24 * mm, y, row)
        y -= 6 * mm
    c.showPage()
    c.save()
    return locs1, locs2


# ---------------------------------------------------------------- PNG drawing sheet
def build_drawing(path, meta, notes, title_rows, pen_marks=()):
    img = Image.new("RGB", (LW, LH), (253, 253, 251))
    d = ImageDraw.Draw(img)
    f_title = _font(26)
    f_small = _font(15)
    f_mono = _font(16, mono=True)
    f_note = _font(15, mono=True)
    f_dim = _font(14)

    d.rectangle([30, 30, LW - 30, LH - 30], outline=(30, 30, 30), width=3)
    d.rectangle([46, 46, LW - 46, LH - 46], outline=(90, 90, 90), width=1)

    # board outline + holes
    bx0, by0, bx1, by1 = 180, 240, 880, 700
    d.rectangle([bx0, by0, bx1, by1], outline=(20, 20, 20), width=3)
    for cx, cy in ((bx0 + 40, by0 + 40), (bx1 - 40, by0 + 40), (bx0 + 40, by1 - 40), (bx1 - 40, by1 - 40)):
        d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], outline=(20, 20, 20), width=3)
        d.line([cx - 22, cy, cx + 22, cy], fill=(120, 120, 120), width=1)
        d.line([cx, cy - 22, cx, cy + 22], fill=(120, 120, 120), width=1)
    for k in range(6):
        y = by0 + 90 + k * 60
        d.line([bx0 + 60, y, bx1 - 60, y - 30], fill=(60, 90, 160), width=3)
        d.line([bx0 + 60, y + 12, bx1 - 60, y - 18], fill=(60, 90, 160), width=3)
    # dimension lines
    d.line([bx0, by0 - 40, bx1, by0 - 40], fill=(20, 20, 20), width=1)
    d.line([bx0, by0 - 48, bx0, by0 - 32], fill=(20, 20, 20), width=1)
    d.line([bx1, by0 - 48, bx1, by0 - 32], fill=(20, 20, 20), width=1)
    d.text((bx0 + 320, by0 - 60), meta["outline_dim"], font=f_dim, fill=(20, 20, 20))
    d.line([bx1 + 40, by0, bx1 + 40, by1], fill=(20, 20, 20), width=1)
    d.line([bx1 + 32, by0, bx1 + 48, by0], fill=(20, 20, 20), width=1)
    d.line([bx1 + 32, by1, bx1 + 48, by1], fill=(20, 20, 20), width=1)
    d.text((bx1 + 50, (by0 + by1) // 2 - 8), meta["outline_dim2"], font=f_dim, fill=(20, 20, 20))

    # notes block
    d.text((60, 790), "NOTES:", font=f_title, fill=(20, 20, 20))
    note_locs = []
    y = 830
    for i, q in enumerate(notes):
        d.text((66, y), "{0}. {1}".format(i + 1, q), font=f_note, fill=(15, 15, 15))
        note_locs.append("图纸 PNG {0}x{1} NOTES 第 {2} 行（x=66,y={3}）".format(LW, LH, i + 1, y))
        y += 30

    # revision table
    rx0, ry0, rx1 = 700, 900, 1190
    d.rectangle([rx0, ry0, rx1, ry0 + 150], outline=(30, 30, 30), width=2)
    d.line([rx0, ry0 + 30, rx1, ry0 + 30], fill=(30, 30, 30), width=1)
    d.text((rx0 + 8, ry0 + 6), "REV     DESCRIPTION              DATE", font=f_small, fill=(20, 20, 20))
    for i, row in enumerate(("A       first issue            2026-09-18",
                             "B       stack-up changed       2026-10-02",
                             "{0}       customer comments      2026-11-05".format(meta["rev"]))):
        d.text((rx0 + 8, ry0 + 40 + i * 30), row, font=f_small, fill=(20, 20, 20))

    # title block
    tx0, ty0, tx1 = 700, 1120, 1190
    row_h = 42
    title_locs = {}
    d.rectangle([tx0, ty0, tx1, ty0 + row_h * len(title_rows)], outline=(30, 30, 30), width=2)
    for i, (label, value) in enumerate(title_rows):
        yy = ty0 + i * row_h
        d.line([tx0, yy, tx1, yy], fill=(30, 30, 30), width=1)
        d.line([tx0 + 150, yy, tx0 + 150, yy + row_h], fill=(30, 30, 30), width=1)
        d.text((tx0 + 10, yy + 10), label, font=f_small, fill=(20, 20, 20))
        d.text((tx0 + 162, yy + 9), value, font=f_mono, fill=(15, 15, 15))
        title_locs[label] = "图纸 PNG {0}x{1} 标题栏 {2} 行（x={3},y={4}）".format(
            LW, LH, label, tx0 + 162, yy + 9)
    for row in meta.get("extra_title_rows", ()):
        pass

    # pen corrections on the printed sheet (difficulty B): strike the printed
    # value, then write the new value with the stroke pen next to it
    import handfont

    for n, mark in enumerate(pen_marks):
        yy = mark["y"]
        d.line([mark["x0"], yy + 8, mark["x1"], yy + 6], fill=INK, width=3)
        d.line([mark["x0"] + 2, yy + 15, mark["x1"] - 2, yy + 12], fill=INK, width=2)
        ink = handfont.ink_image(mark["text"], size=22, seed=7000 + n)
        img.paste(ink, (mark["x1"] + 18, yy - 14), ink)

    img.save(path, "PNG", optimize=True)
    return note_locs, title_locs


# ---------------------------------------------------------------- email (.eml)
def build_eml(path, meta, idx, subject, paragraphs, quotes, sender):
    body = []
    locs = []
    bullets = []
    for q in quotes:
        bullets.append("- {0}".format(q))
    for p in paragraphs:
        body.append(p)
    if bullets:
        body.append("\n".join(bullets))
    body.append("\nBest regards,\n{0}\n{1}\n{2}".format(sender["name"], sender["title"], meta["customer"]))
    payload = "\n\n".join(body)
    headers = [
        "From: \"{0}\" <{1}>".format(sender["name"], sender["mail"]),
        "To: CAM Team <cam@boardline-fab.example>",
        "Subject: {0}".format(subject),
        "Date: {0}".format(sender["date"]),
        "Message-ID: <{0}.{1}.{2}@mail.{3}>".format(meta["project"].lower(), idx, meta["rev"].lower(), "halcyon-instruments.example"),
        "MIME-Version: 1.0",
        "Content-Type: text/plain; charset=\"utf-8\"",
        "Content-Transfer-Encoding: 8bit",
    ]
    path.write_text("\n".join(headers) + "\n\n" + payload + "\n", encoding="utf-8")
    para_index = len(paragraphs) + 1
    for i, q in enumerate(quotes):
        locs.append("邮件 {0} 正文第 {1} 段（需求条目第 {2} 条，以 \"- \" 开头）".format(idx, para_index, i + 1))
    return locs
