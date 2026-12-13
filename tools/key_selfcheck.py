"""Self-check: turn keys/ into predictions and score them.

The standard answers, fed back as a submission, must score 100%: no missed
item, no false confirmation, every conflict detected. If this ever drops below
100% the keys or the scorer disagree, and the eval set is not trustworthy.

Usage: python tools/key_selfcheck.py [--keys keys] [--md evidence/key-selfcheck.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import score  # noqa: E402


def key_to_pred(key: dict) -> dict:
    items = []
    for it in key.get("items", []):
        if str(it.get("value", "")).strip().lower() == "not mentioned":
            items.append({"item": it["item"], "value": "not mentioned", "status": "needs_review"})
            continue
        items.append({"item": it["item"], "value": it["value"], "status": it["status"],
                      "sources": [{"file": s.get("file"), "loc": s.get("loc")}
                                  for s in it.get("sources", [])]})
    return {"pack_id": key.get("pack_id"), "items": items, "conflicts": key.get("conflicts", [])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keys", default="keys")
    ap.add_argument("--md", default="")
    args = ap.parse_args(argv)
    results = []
    for kf in sorted(Path(args.keys).glob("*.json")):
        key = json.loads(kf.read_text(encoding="utf-8"))
        results.append(score.score_pack(key, key_to_pred(key)))
    agg = score.aggregate(results)
    lines = ["# Key self-check", "",
             "The standard answers scored against themselves.", "",
             "- packs: {}".format(agg["packs"]),
             "- items: {}".format(agg["items"]),
             "- missed: {}".format(agg["missed"]),
             "- false_confirmed: {}".format(agg["false_confirmed"]),
             "- accuracy: {:.1%}".format(agg["accuracy"] or 0),
             "- conflicts detected: {}/{}".format(agg["conflicts_detected"], agg["conflicts_in_key"]),
             "",
             "Expected: 0 missed, 0 false_confirmed, 100% accuracy, all conflicts detected.",
             ""]
    report = "\n".join(lines)
    if args.md:
        Path(args.md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md).write_text(report, encoding="utf-8")
    print(report)
    ok = agg["missed"] == 0 and agg["false_confirmed"] == 0 and \
        agg["conflicts_detected"] == agg["conflicts_in_key"] and agg["accuracy"] == 1.0
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
