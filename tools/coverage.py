"""Build the 30 x 6 x 5 coverage matrix.

Rows are packs, columns are the six source types and the five difficulty
classes. The script is the machine-readable proof for the AC statements
"every pack carries at least three sources, all six appear across the set" and
"each difficulty class hits at least five packs".

Usage: python tools/coverage.py [--keys keys] [--packs packs] [--md evidence/coverage-matrix.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SOURCES = [("altium", ".PcbDoc"), ("cad", ".dxf"), ("pdf", ".pdf"),
           ("image", "_sheet.png"), ("email", ".eml"), ("handwriting", "_note_handwritten.png")]
DIFFS = list("ABCDE")


def kinds_of(files):
    out = set()
    for name in files:
        for kind, suffix in SOURCES:
            if name.endswith(suffix):
                out.add(kind)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keys", default="keys")
    ap.add_argument("--packs", default="packs")
    ap.add_argument("--md", default="")
    args = ap.parse_args(argv)
    keys_dir, packs_dir = Path(args.keys), Path(args.packs)
    rows = []
    for kf in sorted(keys_dir.glob("*.json")):
        key = json.loads(kf.read_text(encoding="utf-8"))
        files = [p.name for p in sorted((packs_dir / key["pack_id"]).iterdir())]
        diffs = set(key.get("difficulties", {}))
        rows.append({"pack": key["pack_id"], "kinds": kinds_of(files), "diffs": diffs,
                     "items": len(key["items"]), "files": len(files)})

    head = "| pack | " + " | ".join(k for k, _ in SOURCES) + " | " + " | ".join(DIFFS) + " | items |"
    sep = "| --- |" + " --- |" * (len(SOURCES) + len(DIFFS) + 1)
    lines = ["# Coverage matrix", "", head, sep]
    totals = {k: 0 for k, _ in SOURCES}
    dtot = {d: 0 for d in DIFFS}
    for r in rows:
        cells = []
        for kind, _ in SOURCES:
            cells.append("Y" if kind in r["kinds"] else "-")
            totals[kind] += 1 if kind in r["kinds"] else 0
        dcells = []
        for d in DIFFS:
            dcells.append(d if d in r["diffs"] else "-")
            dtot[d] += 1 if d in r["diffs"] else 0
        lines.append("| {} | {} | {} | {} |".format(r["pack"], " | ".join(cells),
                                                    " | ".join(dcells), r["items"]))
    lines.append("| **total** | {} | {} | {} |".format(
        " | ".join(str(totals[k]) for k, _ in SOURCES),
        " | ".join(str(dtot[d]) for d in DIFFS), sum(r["items"] for r in rows)))
    thin = [r["pack"] for r in rows if len(r["kinds"]) < 3]
    lines += ["", "Packs with fewer than three source types: {}".format(", ".join(thin) or "none"),
              "Source types present in every pack: {}".format(
                  ", ".join(k for k, _ in SOURCES if totals[k] == len(rows)) or "none"),
              "Difficulty classes with at least five packs: {}".format(
                  ", ".join(d for d in DIFFS if dtot[d] >= 5) or "none"), ""]
    report = "\n".join(lines)
    if args.md:
        Path(args.md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md).write_text(report, encoding="utf-8")
    print(report)
    ok = not thin and all(totals[k] == len(rows) for k, _ in SOURCES) and all(dtot[d] >= 5 for d in DIFFS)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
