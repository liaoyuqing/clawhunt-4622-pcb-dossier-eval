"""Build the 30 simulated PCB order dossiers and their answer keys.

Deterministic: same seed -> byte-identical packs and keys.  Run from the
bundle root:

    python tools/generate_packs.py [--out .] [--packs P01,P02]

Output layout:  packs/<PID>/<files>  and  keys/<PID>.json
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import handfont  # noqa: E402
import pcb_catalog as cat  # noqa: E402
import render_docs as rd  # noqa: E402

FILLER_PDF = [
    "Board size: {w} x {h} mm",
    "Min. annular ring 4 mil, no breakout",
    "Bow and twist <= 0.75%",
    "UL marking and date code on both sides",
    "Moisture sensitivity level 3, bake before reflow if opened > 168 h",
]

SENDERS = [
    ("Dana Whitfield", "Component Engineer", "dana.whitfield"),
    ("Marek Sobotka", "Hardware Lead", "marek.sobotka"),
    ("Ingrid Halvorsen", "NPI Engineer", "ingrid.halvorsen"),
    ("Tomas Reiner", "Supplier Quality", "tomas.reiner"),
    ("Priya Raghunathan", "Design Manager", "priya.raghunathan"),
]

REV_SUBJECT = {
    "C": "drawing note is out of date - please read this first",
    "D": "corrections after our design review",
}


def meta_for(pid, i):
    customer = cat.CUSTOMERS[i % len(cat.CUSTOMERS)]
    board, code = cat.BOARDS[i % len(cat.BOARDS)]
    rev = "C" if i % 3 else "D"
    return {
        "pid": pid,
        "customer": customer,
        "board": board,
        "board_name": "{0} {1}".format(board, rev),
        "project": "{0}-{1}".format(code, 2100 + i * 7),
        "rev": rev,
        "pn": "{0}-{1}-{2}".format(code, 4000 + i * 13, rev),
        "date": "2026-11-{0:02d}".format(4 + (i % 21)),
        "outline_dim": "{0}.0".format(120 + (i % 7) * 10),
        "outline_dim2": "{0}.0".format(70 + (i % 5) * 5),
        "layers": "4",
    }


def choose_difficulty(i, pid):
    plan = cat.DIFFICULTY_PLAN[pid]
    picked = {}
    used = set()
    pools = {"A": cat.A_CANDIDATES, "B": cat.B_CANDIDATES, "C": cat.C_CANDIDATES,
             "D": cat.D_CANDIDATES, "E": cat.ABSENT_CANDIDATES}
    for k, dtype in enumerate(plan):
        pool = pools[dtype]
        for step in range(len(pool)):
            cand = pool[(i + k + step) % len(pool)]
            if cand not in used:
                picked[dtype] = cand
                used.add(cand)
                break
    return picked


def pick_items(i, diff_items):
    k = 10 + (i % 5)
    chosen = []
    pool = [it for it in cat.ITEM_ORDER if it not in diff_items.values()]
    start = (i * 3) % len(pool)
    for step in range(len(pool)):
        if len(chosen) >= k - len(diff_items):
            break
        chosen.append(pool[(start + step) % len(pool)])
    chosen.extend(diff_items.values())
    order = {it: n for n, it in enumerate(cat.ITEM_ORDER)}
    return sorted(set(chosen), key=lambda x: order[x])


def value_for(item_id, i, bump=0):
    vals = cat.ITEMS[item_id]["values"]
    return vals[(i * 5 + len(item_id) + bump) % len(vals)]


def build_occurrences(item_id, i, value, dtype, rev):
    """Return (occurrences, key_value, key_status, extra)."""
    occ = []
    extra = {}
    if dtype == "A":
        kinds = ["pdf1", "dxf", "pcb", "png", "png", "eml1", "eml2", "pdf2"]
        for n, kind in enumerate(kinds):
            occ.append({"kind": kind, "quote": cat.phrase(item_id, value, n % 4),
                        "role": "authoritative" if n == 0 else "secondary"})
        return occ, value, "confirmed", extra
    if dtype == "B":
        vals = cat.ITEMS[item_id]["values"]
        old = vals[(vals.index(value) + 1) % len(vals)]
        for kind in ("pdf1", "dxf", "png"):
            occ.append({"kind": kind, "quote": cat.phrase(item_id, old, 0),
                        "role": "superseded", "superseded_value": old})
        extra["old_value"] = old
        return occ, value, "confirmed", extra
    if dtype == "C":
        vals = cat.ITEMS[item_id]["values"]
        old = vals[(vals.index(value) + 1) % len(vals)]
        for kind, ph in (("pdf1", 0), ("dxf", 1), ("png", 0)):
            occ.append({"kind": kind, "quote": cat.phrase(item_id, old, ph),
                        "role": "superseded", "superseded_value": old})
        occ.append({"kind": "eml2", "quote": cat.phrase(item_id, value, 3), "role": "authoritative"})
        extra["old_value"] = old
        return occ, value, "confirmed", extra
    if dtype == "D":
        vals = cat.ITEMS[item_id]["values"]
        other = vals[(vals.index(value) + 1) % len(vals)]
        occ.append({"kind": "pdf1", "quote": cat.phrase(item_id, value, 0), "role": "secondary"})
        occ.append({"kind": "dxf", "quote": cat.phrase(item_id, other, 1), "role": "secondary"})
        extra["other_value"] = other
        return occ, "unresolved", "needs_review", extra
    if dtype == "E":
        return [], "not mentioned", "needs_review", extra
    kind = ("dxf", "pcb", "png", "eml1", "eml2")[i % 5]
    occ.append({"kind": "pdf1", "quote": cat.phrase(item_id, value, 0), "role": "authoritative"})
    occ.append({"kind": kind, "quote": cat.phrase(item_id, value, 1 + (i % 3)), "role": "secondary"})
    return occ, value, "confirmed", extra


def note_text(pid, i, diff, values):
    for dtype in ("A", "B", "C", "D", "E"):
        if dtype not in diff:
            continue
        item = diff[dtype]
        v = values[item]
        if dtype == "A":
            return "{0} {1} OK\nCONFIRMED BY CUSTOMER".format(item.replace("_", " ").upper(), v.upper())
        if dtype == "B":
            return "PLEASE USE {0}\nOLD VALUE ON DRAWING IS WRONG".format(v.upper())
        if dtype == "C":
            return "USE {0}\nSEE MAIL 2 - DRAWING IS STALE".format(v.upper())
        if dtype == "D":
            return "PLEASE CONFIRM {0}\nWE SEE TWO DIFFERENT VALUES".format(item.replace("_", " ").upper())
        return "SHIP TO DOCK 3\nATTN WAREHOUSE RECEIVING"
    return "REV {0} OK TO BUILD".format("C")


def build_pack(pid, i, out_root):
    meta = meta_for(pid, i)
    diff = choose_difficulty(i, pid)
    items = pick_items(i, diff)
    values = {it: value_for(it, i) for it in items}
    meta["layers"] = values.get("layer_count", "4") if "layer_count" in values else "4"
    if diff.get("D") == "layer_count":
        meta["layers"] = "4"

    pack_dir = out_root / "packs" / pid
    if pack_dir.exists():
        shutil.rmtree(pack_dir)
    pack_dir.mkdir(parents=True)

    files = {"pcb": [], "dxf": [], "pdf1": [], "pdf2": [], "png": [], "eml1": [], "eml2": []}
    item_plan = {}
    for item_id in items:
        dtype = None
        for k, v in diff.items():
            if v == item_id:
                dtype = k
        occ, key_value, status, extra = build_occurrences(item_id, i, values[item_id], dtype, meta["rev"])
        item_plan[item_id] = {"difficulty": dtype, "occurrences": occ, "value": key_value,
                              "status": status, "extra": extra, "refs": []}
        for o in occ:
            ref = dict(o, item=item_id)
            ref["pos"] = len(files[o["kind"]])
            files[o["kind"]].append(ref)
            item_plan[item_id]["refs"].append(ref)

    note_lines = note_text(pid, i, diff, values)
    note_line1 = note_lines.split("\n")[0]
    if diff.get("A"):
        files["note"] = [{"kind": "note", "quote": note_line1, "item": diff["A"], "role": "secondary"}]
    elif diff.get("B"):
        files["note"] = [{"kind": "note", "quote": note_line1, "item": diff["B"], "role": "authoritative"}]
    elif diff.get("C"):
        files["note"] = [{"kind": "note", "quote": note_line1, "item": diff["C"], "role": "secondary"}]
    else:
        files["note"] = []

    names = {
        "pcb": "{0}_board.PcbDoc".format(pid),
        "dxf": "{0}_drawing.dxf".format(pid),
        "pdf": "{0}_spec.pdf".format(pid),
        "png": "{0}_sheet.png".format(pid),
        "eml1": "{0}_mail_01.eml".format(pid),
        "eml2": "{0}_mail_02.eml".format(pid),
        "note": "{0}_note_handwritten.png".format(pid),
    }

    sender = SENDERS[i % len(SENDERS)]
    sender = {"name": sender[0], "title": sender[1], "mail": "{0}@{1}.example".format(
        sender[2], meta["customer"].lower().replace(" ", "-")), "date": meta["date"] + " 09:12:44 +0100"}

    locs = {}
    locs["pcb"] = rd.build_pcb(pack_dir / names["pcb"], meta, [o["quote"] for o in files["pcb"]])
    locs["dxf"] = rd.build_dxf(pack_dir / names["dxf"], meta, [o["quote"] for o in files["dxf"]])
    locs["pdf1"], locs["pdf2"] = rd.build_pdf(
        pack_dir / names["pdf"], meta,
        [o["quote"] for o in files["pdf1"]] + [f.format(w=meta["outline_dim"], h=meta["outline_dim2"]) for f in FILLER_PDF],
        [o["quote"] for o in files["pdf2"]] or ["See page 1 for the requirement list."])

    pen = []
    for n, o in enumerate(files["png"]):
        if "superseded_value" in o:
            pen.append({"x0": 66, "x1": 66 + int(len(o["quote"]) * 9.2), "y": 830 + n * 30,
                        "text": o["quote"].split(":")[-1].strip().upper()})
    note_locs, title_locs = rd.build_drawing(
        pack_dir / names["png"], meta,
        [o["quote"] for o in files["png"]] + ["Min. annular ring 4 mil", "No scratch or dent on pads"],
        [("PROJECT", meta["project"]), ("P/N", meta["pn"]), ("TITLE", meta["board"].upper()),
         ("REV", meta["rev"]), ("SCALE", "1:1"), ("DATE", meta["date"]), ("DRAWN", "ENG-04")],
        pen)
    locs["png"] = note_locs

    locs["eml1"] = rd.build_eml(
        pack_dir / names["eml1"], meta, 1,
        "[{0}] fab spec for {1}".format(meta["project"], meta["board"]),
        ["Hi team,", "please build the attached {0} to the spec below. Drawing is rev {1}.".format(
            meta["board"], meta["rev"])],
        [o["quote"] for o in files["eml1"]], sender)
    locs["eml2"] = rd.build_eml(
        pack_dir / names["eml2"], meta, 2,
        "RE: [{0}] {1}".format(meta["project"], REV_SUBJECT[meta["rev"]]),
        ["Hi team,", "two things from our design review this morning:"],
        [o["quote"] for o in files["eml2"]], sender)

    note_info = handfont.render_note(note_lines, str(pack_dir / names["note"]), size=38, seed=1000 + i,
                                     strike=False)
    hw_sha = hashlib.sha256((pack_dir / names["note"]).read_bytes()).hexdigest()
    locs["note"] = ["手写注释 PNG {0}x{1} 第 {2} 行（y={3}-{4}）".format(
        note_info["width"], note_info["height"], b["line"], b["y0"], b["y1"]) for b in note_info["lines"]]

    kind_to_file = {"pcb": names["pcb"], "dxf": names["dxf"], "pdf1": names["pdf"],
                    "pdf2": names["pdf"], "png": names["png"], "eml1": names["eml1"],
                    "eml2": names["eml2"], "note": names["note"]}
    seen_count = {}
    for kind, olist in files.items():
        for idx, o in enumerate(olist):
            key = (kind, idx)
            seen_count[key] = locs[kind][idx]

    key_items = []
    for n, item_id in enumerate(items):
        plan = item_plan[item_id]
        sources = []
        for o in plan["refs"]:
            idx = o["pos"]
            entry = {"file": kind_to_file[o["kind"]], "kind": o["kind"], "loc": locs[o["kind"]][idx],
                     "quote": o["quote"], "role": o["role"]}
            if "superseded_value" in o:
                entry["superseded_value"] = o["superseded_value"]
            sources.append(entry)
        if plan["difficulty"] in ("A", "B", "C") and plan["difficulty"]:
            for o in files["note"]:
                if o["item"] == item_id:
                    sources.append({"file": names["note"], "kind": "note",
                                    "loc": locs["note"][0], "quote": o["quote"],
                                    "role": "authoritative" if plan["difficulty"] == "B" else "secondary"})
        status = plan["status"]
        value = plan["value"]
        note = ""
        if plan["difficulty"] == "A":
            note = "同一要求在本资料包的 8 处以上位置以不同写法出现，取值一致"
        elif plan["difficulty"] == "B":
            note = "图纸/规格书印的是 {0}，客户手写批注划掉并改为 {1}，以手写为准".format(
                plan["extra"]["old_value"], value)
        elif plan["difficulty"] == "C":
            note = "图纸与规格书写 {0}，客户第二封邮件改为 {1}，以邮件为准".format(
                plan["extra"]["old_value"], value)
        elif plan["difficulty"] == "D":
            value = "unresolved: {0} vs {1}".format(value, plan["extra"]["other_value"])
            note = "两处说法互相矛盾且无先后次序，必须标 needs_review 交人工确认"
        elif plan["difficulty"] == "E":
            note = "六种来源全文检索均未提及该项，须标 needs_review 并注明缺失"
        key_items.append({
            "id": "{0}-{1:02d}".format(pid, n + 1),
            "item": item_id,
            "label": cat.ITEMS[item_id]["label"],
            "value": value,
            "status": status,
            "difficulty": [plan["difficulty"]] if plan["difficulty"] else [],
            "note": note,
            "sources": sources,
        })

    conflicts = []
    if diff.get("D"):
        d_item = diff["D"]
        plan = item_plan[d_item]
        conflicts.append({
            "item": d_item,
            "a": {"file": names["pdf"], "value": values[d_item]},
            "b": {"file": names["dxf"], "value": plan["extra"]["other_value"]},
            "desc": "规格书 PDF 与 CAD 图纸对同一项给出不同取值，资料里没有第三方判定谁更新",
        })

    key = {
        "pack_id": pid,
        "title": "{0} - {1} 试产资料包".format(meta["customer"], meta["board"]),
        "customer": meta["customer"],
        "project": meta["project"],
        "rev": meta["rev"],
        "generated_by": "tools/generate_packs.py",
        "source_files": [{"file": names[k], "kind": k} for k in
                         ("pcb", "dxf", "pdf", "png", "eml1", "eml2", "note")],
        "difficulties": {k: v for k, v in sorted(diff.items())},
        "items": key_items,
        "conflicts": conflicts,
        "missing_items": [diff["E"]] if diff.get("E") else [],
        "handwriting": {
            "file": names["note"],
            "renderer": "stroke-vector (tools/handfont.py), not a human scan",
            "text": note_lines,
            "seed": 1000 + i,
            "size_pt": 38,
            "lines": note_info["lines"],
            "size": [note_info["width"], note_info["height"]],
            "sha256": hw_sha,
        },
        "counts": {
            "items": len(key_items),
            "sources": sum(len(x["sources"]) for x in key_items),
            "confirmed": sum(1 for x in key_items if x["status"] == "confirmed"),
            "needs_review": sum(1 for x in key_items if x["status"] == "needs_review"),
        },
    }
    return key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE.parent))
    ap.add_argument("--packs", default="")
    args = ap.parse_args()
    out_root = Path(args.out).resolve()
    wanted = [p.strip() for p in args.packs.split(",") if p.strip()]
    manifest = []
    handwriting = []
    for n, pid in enumerate(sorted(cat.DIFFICULTY_PLAN)):
        i = n
        if wanted and pid not in wanted:
            continue
        key = build_pack(pid, i, out_root)
        keys_dir = out_root / "keys"
        keys_dir.mkdir(exist_ok=True)
        (keys_dir / "{0}.json".format(pid)).write_text(
            json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        manifest.append({"pack_id": pid, "items": key["counts"]["items"],
                         "sources": key["counts"]["sources"],
                         "difficulties": key["difficulties"], "files": len(key["source_files"])})
        handwriting.append({"pack_id": pid, "file": key["handwriting"]["file"],
                            "text": key["handwriting"]["text"], "seed": key["handwriting"]["seed"],
                            "size_pt": key["handwriting"]["size_pt"],
                            "size": key["handwriting"]["size"],
                            "lines": key["handwriting"]["lines"],
                            "sha256": key["handwriting"]["sha256"]})
        print("{0}: {1} items, {2} source mentions, difficulties {3}".format(
            pid, key["counts"]["items"], key["counts"]["sources"], key["difficulties"]))
    (out_root / "manifests").mkdir(exist_ok=True)
    (out_root / "manifests" / "packs.json").write_text(
        json.dumps({"packs": manifest, "packs_total": len(manifest)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out_root / "manifests" / "handwriting.json").write_text(
        json.dumps({"renderer": "stroke-vector", "notes": handwriting}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print("total packs:", len(manifest))


if __name__ == "__main__":
    main()
