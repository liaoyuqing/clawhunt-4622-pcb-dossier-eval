"""Baseline: keyword/rule extractor over the machine-readable sources only.

The baseline deliberately ignores the raster drawing (Pxx_sheet.png) and the
handwritten note (Pxx_note_handwritten.png) - it has no OCR. It reads the PDF
text layer, the DXF TEXT entities, the Altium ASCII TEXT records and the two
e-mails, takes the first "keyword: value" it meets in source order and marks
everything it found as confirmed. It never reports conflicts.

That is exactly the behaviour the evaluation set has to punish, so the score is
expected to be well below 100%.

Usage: python baseline/rule_extractor.py [--packs packs] [--out baseline/pred]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import pypdf  # noqa: E402

# keyword (lower case) -> catalogue item
SYNONYMS = {
    "base material": "base_material",
    "material": "base_material",
    "laminate": "base_material",
    "layer count": "layer_count",
    "layers": "layer_count",
    "board thickness": "board_thickness",
    "thickness": "board_thickness",
    "copper weight": "copper_thickness",
    "copper thickness": "copper_thickness",
    "surface finish": "surface_finish",
    "finish": "surface_finish",
    "solder mask": "mask_color",
    "mask colour": "mask_color",
    "mask color": "mask_color",
    "legend": "legend_color",
    "silkscreen": "legend_color",
    "silk": "legend_color",
    "min trace width": "min_trace_width",
    "min. trace width": "min_trace_width",
    "minimum trace width": "min_trace_width",
    "line width": "min_trace_width",
    "min trace spacing": "min_trace_spacing",
    "min. trace spacing": "min_trace_spacing",
    "min space": "min_trace_spacing",
    "spacing": "min_trace_spacing",
    "min drill": "min_drill",
    "min. drill": "min_drill",
    "drill": "min_drill",
    "hole size": "min_drill",
    "impedance": "impedance",
    "panelization": "panelization",
    "panelisation": "panelization",
    "panel": "panelization",
    "lead time": "lead_time",
    "delivery": "lead_time",
    "packaging": "packaging",
    "packing": "packaging",
    "special process": "special_process",
    "process note": "special_process",
    "test": "test_requirement",
    "e-test": "test_requirement",
    "electrical test": "test_requirement",
    "outline tolerance": "outline_tolerance",
    "outline": "outline_tolerance",
    "mask bridge": "solder_mask_bridge",
    "solder mask bridge": "solder_mask_bridge",
    "via fill": "via_fill",
    "via": "via_fill",
}

LINE = re.compile(r"^\s*[-*\u2022]?\s*([A-Za-z][A-Za-z0-9 .\-/]{2,30}?)\s*[:=]\s*(.+?)\s*$")
SRC_ORDER = ["{}_spec.pdf", "{}_drawing.dxf", "{}_board.PcbDoc", "{}_mail_01.eml", "{}_mail_02.eml"]


def pdf_text(path: Path) -> str:
    return "\n".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(path)).pages)


def source_texts(pack_dir: Path, pid: str) -> list:
    out = []
    for pattern in SRC_ORDER:
        f = pack_dir / pattern.format(pid)
        if not f.exists():
            continue
        text = pdf_text(f) if f.suffix == ".pdf" else f.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            out.append((f.name, lineno, line))
    return out


def item_for(keyword: str):
    k = keyword.strip().lower().rstrip(".")
    if k in SYNONYMS:
        return SYNONYMS[k]
    for syn, item in SYNONYMS.items():
        if k.startswith(syn) or syn in k:
            return item
    return None


def clean(value: str) -> str:
    v = value.strip().strip(".,;")
    v = re.sub(r"\s{2,}", " ", v)
    return v


def extract_pack(pack_dir: Path, pid: str) -> dict:
    found = {}
    for fname, lineno, line in source_texts(pack_dir, pid):
        m = LINE.match(line)
        if not m:
            continue
        item = item_for(m.group(1))
        if not item or item in found:
            continue
        found[item] = {"item": item, "value": clean(m.group(2)), "status": "confirmed",
                       "sources": [{"file": fname, "loc": "line {}".format(lineno)}]}
    return {"pack_id": pid, "items": list(found.values()), "conflicts": []}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--packs", default="packs")
    ap.add_argument("--out", default="baseline/pred")
    args = ap.parse_args(argv)
    packs_dir = Path(args.packs)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    pids = sorted(p.name for p in packs_dir.iterdir() if p.is_dir())
    for pid in pids:
        data = extract_pack(packs_dir / pid, pid)
        (out_dir / "{}.json".format(pid)).write_text(
            json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        print("{}: {} items".format(pid, len(data["items"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
