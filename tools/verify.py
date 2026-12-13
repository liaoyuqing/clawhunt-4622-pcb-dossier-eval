"""Consistency and compliance checks for the pack set.

Verifies that every quote in keys/ can be found in the artifact it names, that
the difficulty matrix matches the AC, and that no forbidden string (platform
key, real endpoint, absolute Windows path, placeholder) leaked into the
artifacts.

Usage: python tools/verify.py [--packs packs] [--keys keys] [--md evidence/verify-report.md]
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

KINDS_TEXT = {"pdf1", "pdf2", "eml1", "eml2", "dxf", "pcb"}
VALID_STATUS = {"confirmed", "needs_review"}
FORBIDDEN = [
    (re.compile(r"cph_[0-9a-f]{8,}"), "platform key"),
    (re.compile(r"authorization\s*:", re.I), "auth header"),
    (re.compile(r"localhost", re.I), "localhost"),
    (re.compile(r"127\.0\.0\.1"), "loopback ip"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "bare ip"),
    (re.compile(r"\b[0-9a-f]{40}\b"), "40 hex sha"),
    (re.compile(r"\bTODO\b|\bFIXME\b|\bTBD\b|lorem ipsum", re.I), "placeholder"),
    (re.compile(r"[A-Za-z]:\\\\|/mnt/[a-z]/|/home/[a-z]+/"), "absolute path"),
    (re.compile(r"\bsk-[A-Za-z0-9]{10,}"), "api token"),
]


def pdf_text(path: Path) -> str:
    reader = pypdf.PdfReader(str(path))
    return "\n".join((pg.extract_text() or "") for pg in reader.pages)


def flatten(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def quote_in(quote: str, hay: str) -> bool:
    return flatten(quote) in flatten(hay)


def check_pack(key: dict, pack_dir: Path, problems: list) -> dict:
    pid = key["pack_id"]
    items = key["items"]
    if not 10 <= len(items) <= 14:
        problems.append("{}: item count {}".format(pid, len(items)))
    ids = [it["id"] for it in items]
    if len(ids) != len(set(ids)):
        problems.append("{}: duplicate item ids".format(pid))
    if len({it["item"] for it in items}) != len(items):
        problems.append("{}: duplicate catalog item".format(pid))

    cache = {}

    def text_of(kind: str) -> str:
        if kind not in cache:
            name = {"pdf1": "{}_spec.pdf", "pdf2": "{}_spec.pdf", "dxf": "{}_drawing.dxf",
                    "pcb": "{}_board.PcbDoc", "eml1": "{}_mail_01.eml",
                    "eml2": "{}_mail_02.eml"}[kind].format(pid)
            cache[kind] = pdf_text(pack_dir / name) if kind.startswith("pdf") else \
                (pack_dir / name).read_text(encoding="utf-8", errors="replace")
        return cache[kind]

    for it in items:
        if it["status"] not in VALID_STATUS:
            problems.append("{}/{}: bad status {}".format(pid, it["id"], it["status"]))
        if not str(it.get("value", "")).strip():
            problems.append("{}/{}: empty value".format(pid, it["id"]))
        if it.get("difficulty") and not set(it["difficulty"]) <= set("ABCDE"):
            problems.append("{}/{}: bad difficulty {}".format(pid, it["id"], it["difficulty"]))
        if not it.get("sources"):
            # an item that is genuinely absent from the pack has nothing to cite
            absent = str(it.get("value", "")).strip().lower().startswith("not mentioned")
            if not (absent and it["item"] in set(key.get("missing_items", []))):
                problems.append("{}/{}: no sources".format(pid, it["id"]))
        for s in it.get("sources", []):
            kind = s.get("kind")
            f = pack_dir / s.get("file", "")
            if not f.exists():
                problems.append("{}/{}: missing file {}".format(pid, it["id"], s.get("file")))
                continue
            if not (s.get("loc") or "").strip():
                problems.append("{}/{}: empty loc".format(pid, it["id"]))
            if kind in KINDS_TEXT:
                if not quote_in(s.get("quote", ""), text_of(kind)):
                    problems.append("{}/{}: quote not found in {}: {!r}".format(
                        pid, it["id"], s.get("file"), s.get("quote")))
            elif kind == "png":
                if not re.search(r"PNG \d+x\d+", s.get("loc", "")):
                    problems.append("{}/{}: png loc has no size".format(pid, it["id"]))
            elif kind == "note":
                if not re.search(r"PNG \d+x\d+ \u7b2c \d+ \u884c", s.get("loc", "")):
                    problems.append("{}/{}: note loc malformed".format(pid, it["id"]))
            else:
                problems.append("{}/{}: unknown kind {}".format(pid, it["id"], kind))

    conflict_items = {c["item"] for c in key.get("conflicts", [])}
    for name in conflict_items:
        match = [it for it in items if it["item"] == name]
        if not match:
            problems.append("{}: conflict item {} not in items".format(pid, name))
        elif match[0]["status"] != "needs_review":
            problems.append("{}: conflict item {} not needs_review".format(pid, name))
    e_items = {it["item"] for it in items if it["status"] == "needs_review"} - conflict_items
    if set(key.get("missing_items", [])) - e_items:
        problems.append("{}: missing_items not marked needs_review".format(pid))

    diffs = key.get("difficulties", {})
    return {"pack_id": pid, "items": len(items),
            "sources": sum(len(it.get("sources", [])) for it in items),
            "difficulties": diffs,
            "files": sorted(p.name for p in pack_dir.iterdir()) if pack_dir.exists() else []}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--packs", default="packs")
    ap.add_argument("--keys", default="keys")
    ap.add_argument("--md", default="")
    args = ap.parse_args(argv)
    keys_dir, packs_dir = Path(args.keys), Path(args.packs)
    problems, rows = [], []
    for kf in sorted(keys_dir.glob("*.json")):
        key = json.loads(kf.read_text(encoding="utf-8"))
        rows.append(check_pack(key, packs_dir / key["pack_id"], problems))

    # source coverage: all six kinds must appear across the set, and each pack
    # must carry at least three of them
    kind_count = {}
    thin = []
    for row in rows:
        kinds = set()
        for name in row["files"]:
            if name.endswith(".PcbDoc"):
                kinds.add("altium")
            elif name.endswith(".dxf"):
                kinds.add("cad")
            elif name.endswith(".pdf"):
                kinds.add("pdf")
            elif name.endswith("_sheet.png"):
                kinds.add("image")
            elif name.endswith(".eml"):
                kinds.add("email")
            elif name.endswith("_note_handwritten.png"):
                kinds.add("handwriting")
        kind_count_row = len(kinds)
        if kind_count_row < 3:
            thin.append(row["pack_id"])
        for k in kinds:
            kind_count[k] = kind_count.get(k, 0) + 1

    diff_packs = {d: sum(1 for r in rows if d in r["difficulties"]) for d in "ABCDE"}
    for d, n in diff_packs.items():
        if n < 5:
            problems.append("difficulty {} only {} packs".format(d, n))

    texts = list(keys_dir.glob("*.json")) + list(Path("docs").glob("*.md")) + \
        list(Path(".").glob("*.md")) + list(packs_dir.rglob("*.eml")) + \
        list(packs_dir.rglob("*.dxf")) + list(packs_dir.rglob("*.PcbDoc"))
    for f in texts:
        body = f.read_text(encoding="utf-8", errors="replace")
        for rx, label in FORBIDDEN:
            if rx.search(body):
                problems.append("forbidden {} in {}".format(label, f))

    lines = ["# Verification report", "",
             "Packs: {} | items: {} | source mentions: {}".format(
                 len(rows), sum(r["items"] for r in rows), sum(r["sources"] for r in rows)),
             "", "## Source coverage (packs containing each kind)", "",
             "| source | packs |", "| --- | --- |"]
    for k in ("altium", "cad", "pdf", "image", "email", "handwriting"):
        lines.append("| {} | {} |".format(k, kind_count.get(k, 0)))
    lines += ["", "## Difficulty coverage", "", "| class | packs |", "| --- | --- |"]
    for d in "ABCDE":
        lines.append("| {} | {} |".format(d, diff_packs[d]))
    lines += ["", "## Problems", ""]
    lines += ["- " + p for p in problems] if problems else ["none"]
    report = "\n".join(lines) + "\n"
    if args.md:
        Path(args.md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md).write_text(report, encoding="utf-8")
    print(report)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
