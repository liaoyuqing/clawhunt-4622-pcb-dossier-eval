"""Swap the rendered handwriting for a real scan/photo and refresh the keys.

The packs ship with stroke-rendered notes (see evidence/handwriting-ledger.md).
To replace one with a human-written note:

    python tools/replace_handwriting.py --pack P03 --scan scan.jpg --text "PLEASE USE 5 MIL / OLD VALUE ON DRAWING IS WRONG"

What it does:
  1. backs up the rendered PNG under backup/handwriting/<pack>_<sha>.png
  2. copies the scan over packs/<pack>/<pack>_note_handwritten.png
  3. rewrites every key source with kind == "note" for that pack: real pixel
     size in `loc`, transcribed lines as `quote`
  4. updates manifests/handwriting.json (renderer becomes "human scan",
     sha256 recomputed) and prints the follow-up commands

The transcription must be given as one string, lines separated by " / ".  It is
written into the keys verbatim, so transcribe exactly what is written, including
the unit (e.g. "5 MIL", not "5").
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", required=True, help="pack id, e.g. P03")
    ap.add_argument("--scan", required=True, help="image produced by a real handwriting session")
    ap.add_argument("--text", required=True, help='transcription, lines separated by " / "')
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args(argv)

    root = Path(args.root)
    pack_dir = root / "packs" / args.pack
    target = pack_dir / "{0}_note_handwritten.png".format(args.pack)
    key_file = root / "keys" / "{0}.json".format(args.pack)
    manifest_file = root / "manifests" / "handwriting.json"
    if not target.exists() or not key_file.exists():
        print("missing pack or key for", args.pack)
        return 2

    lines = [x.strip() for x in args.text.split(" / ") if x.strip()]
    if not lines:
        print("empty transcription")
        return 2

    backup_dir = root / "backup" / "handwriting"
    backup_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    backup = backup_dir / "{0}_{1}.png".format(args.pack, digest[:12])
    if not backup.exists():
        shutil.copy2(target, backup)

    shutil.copy2(args.scan, target)
    width, height = Image.open(target).size
    new_sha = hashlib.sha256(target.read_bytes()).hexdigest()

    key = json.loads(key_file.read_text(encoding="utf-8"))
    touched = 0
    for item in key.get("items", []):
        notes = [s for s in item.get("sources", []) if s.get("kind") == "note"]
        for idx, src in enumerate(notes):
            line_no = idx + 1 if len(notes) > 1 else 1
            text = lines[line_no - 1] if line_no - 1 < len(lines) else lines[-1]
            src["loc"] = "手写注释 PNG {0}x{1} 第 {2} 行（按转录行序，非像素坐标）".format(
                width, height, line_no)
            src["quote"] = text
            touched += 1
    key.setdefault("handwriting", {})["renderer"] = "human scan / photo, transcribed by hand"
    key["handwriting"].update({"file": target.name, "text": "\n".join(lines), "sha256": new_sha,
                               "replaced_at": datetime.now().astimezone().isoformat(timespec="seconds")})
    key_file.write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if manifest_file.exists():
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        for entry in data.get("notes", []):
            if entry.get("pack_id") == args.pack:
                entry["text"] = "\n".join(lines)
                entry["sha256"] = new_sha
                entry["renderer"] = "human scan / photo"
                entry["size"] = [width, height]
        manifest_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("replaced {} note ({}x{})".format(args.pack, width, height))
    print("backup:", backup.relative_to(root))
    print("key sources updated:", touched)
    print("next: python tools/verify.py --md evidence/verify-report.md")
    print("      python tools/key_selfcheck.py --md evidence/key-selfcheck.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
