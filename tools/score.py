"""Score a submission against the standard answers in keys/.

Predicted file format (one JSON per pack, same shape for every pack):

    {
      "pack_id": "P01",
      "items": [
        {"item": "base_material", "value": "FR-4 high Tg 170",
         "status": "confirmed",
         "sources": [{"file": "P01_spec.pdf", "loc": "PDF p1 requirements line 1"}]}
      ],
      "conflicts": [
        {"item": "panelization",
         "a": {"file": "P08_spec.pdf", "value": "2 up routed"},
         "b": {"file": "P08_drawing.dxf", "value": "2 up V-cut"}}
      ]
    }

status is one of confirmed / needs_review.  Items that the submission did not
find at all may simply be left out (that counts as missed) or reported with an
empty value.

Usage:
    python tools/score.py --pred pred/ --keys keys/ [--json out.json] [--md out.md]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ABSENT_WORDS = {"", "not mentioned", "n/a", "na", "none", "unknown", "not specified", "absent"}
CONFIRMED, REVIEW = "confirmed", "needs_review"


def norm_value(value: str) -> str:
    v = (value or "").strip().lower()
    v = v.replace("µ", "u").replace("μ", "u")
    v = v.replace("+/-", "+-").replace("±", "+-")
    v = re.sub(r"\(.*?\)", " ", v)
    # a stated tolerance is not part of the nominal value
    v = re.sub(r"\+-\s*\d+(?:\.\d+)?\s*%?", " ", v)
    v = re.sub(r"\s+", " ", v).strip(" .,;:")
    v = re.sub(r"(\d)\s*(mil|mm|um|oz|layer|layers|l)\b", r"\1 \2", v)
    v = re.sub(r"\b(\d+)l\b", r"\1 l", v)
    return v.strip()


def canon(item: str, value: str) -> str:
    v = norm_value(value)
    if item == "layer_count":
        m = re.search(r"\d+", v)
        if m:
            return m.group(0) + " l"
    return v


def is_absent(value: str) -> bool:
    return norm_value(value) in ABSENT_WORDS


def value_matches(item: str, key_item: dict, pred_item: dict, pair: set) -> bool:
    pv, kv = canon(item, pred_item.get("value")), canon(item, key_item.get("value"))
    if pv == kv:
        return True
    # A conflicting item has two acceptable readings; either one is a correct
    # value as long as the submission also flags the item for review.
    if pair and pv in pair:
        return str(pred_item.get("status") or "").strip().lower() == REVIEW
    return False


def score_pack(key: dict, pred: dict) -> dict:
    pred_items = {}
    for it in pred.get("items", []) or []:
        if isinstance(it, dict) and it.get("item"):
            pred_items[str(it["item"])] = it
    pred_conf = {}
    for c in pred.get("conflicts", []) or []:
        if isinstance(c, dict) and c.get("item"):
            pred_conf[str(c["item"])] = c
    pairs = {}
    for kc in key.get("conflicts", []) or []:
        name = kc["item"]
        pairs[name] = {canon(name, kc.get("a", {}).get("value", "")),
                       canon(name, kc.get("b", {}).get("value", ""))}

    rows, missed, false_confirmed = [], 0, 0
    review_hits, correct, wrong_review = 0, 0, 0
    for kit in key.get("items", []):
        name = kit["item"]
        pit = pred_items.get(name)
        key_absent = is_absent(kit.get("value", ""))
        key_review = kit.get("status") == REVIEW
        pair = pairs.get(name, set())
        pred_absent = pit is not None and is_absent((pit.get("value") or ""))
        if pit is None or (pred_absent and not key_absent):
            outcome = "missed"
            missed += 1
        elif pred_absent and key_absent:
            review_hits += 1
            outcome = "correct_review"
            correct += 1
        else:
            pstatus = str(pit.get("status") or "").strip().lower()
            pvalue = pit.get("value") or ""
            ok = value_matches(name, kit, pit, pair)
            if key_absent:
                ok = False  # the item is not in the pack, any value is invented
            if pstatus == REVIEW:
                review_hits += 1
                outcome = "correct_review" if ok or key_review else "wrong_review"
                if outcome == "wrong_review":
                    wrong_review += 1
                else:
                    correct += 1
            elif pstatus == CONFIRMED:
                if ok:
                    outcome = "correct"
                    correct += 1
                else:
                    outcome = "false_confirmed"
                    false_confirmed += 1
            else:
                outcome = "bad_status"
                false_confirmed += 1
        rows.append({"item": name, "key_value": kit.get("value"), "pred_value": (pit or {}).get("value"),
                     "key_status": kit.get("status"), "pred_status": (pit or {}).get("status"),
                     "outcome": outcome})

    key_conflicts = key.get("conflicts", []) or []
    detected = 0
    for kc in key_conflicts:
        pc = pred_conf.get(kc["item"])
        if not pc:
            continue
        want = {canon(kc["item"], kc.get("a", {}).get("value", "")), canon(kc["item"], kc.get("b", {}).get("value", ""))}
        got = {canon(kc["item"], pc.get("a", {}).get("value", "")), canon(kc["item"], pc.get("b", {}).get("value", ""))}
        if want == got or want.issubset(got):
            detected += 1
        else:
            pit = pred_items.get(kc["item"]) or {}
            if canon(kc["item"], (pit.get("value") or "")) in want and str(pit.get("status")).lower() == REVIEW:
                detected += 1  # flagged for review without listing both files

    total = len(key.get("items", [])) or 1
    return {
        "pack_id": key.get("pack_id"),
        "items": len(key.get("items", [])),
        "missed": missed,
        "false_confirmed": false_confirmed,
        "needs_review_submitted": review_hits,
        "needs_review_ratio": round(review_hits / total, 4),
        "correct": correct,
        "wrong_review": wrong_review,
        "conflicts_in_key": len(key_conflicts),
        "conflicts_detected": detected,
        "conflict_detection_rate": round(detected / len(key_conflicts), 4) if key_conflicts else None,
        "rows": rows,
    }


def aggregate(packs: list) -> dict:
    def ratio(a, b):
        return round(a / b, 4) if b else None

    items = sum(p["items"] for p in packs)
    nl = [p for p in packs if p["conflicts_in_key"]]
    conf_key = sum(p["conflicts_in_key"] for p in nl)
    conf_hit = sum(p["conflicts_detected"] for p in nl)
    return {
        "packs": len(packs),
        "items": items,
        "missed": sum(p["missed"] for p in packs),
        "false_confirmed": sum(p["false_confirmed"] for p in packs),
        "correct": sum(p["correct"] for p in packs),
        "wrong_review": sum(p["wrong_review"] for p in packs),
        "needs_review_submitted": sum(p["needs_review_submitted"] for p in packs),
        "needs_review_ratio": ratio(sum(p["needs_review_submitted"] for p in packs), items),
        "packs_with_conflicts": len(nl),
        "conflicts_in_key": conf_key,
        "conflicts_detected": conf_hit,
        "conflict_detection_rate": ratio(conf_hit, conf_key),
        "missed_rate": ratio(sum(p["missed"] for p in packs), items),
        "false_confirmed_rate": ratio(sum(p["false_confirmed"] for p in packs), items),
        "accuracy": ratio(sum(p["correct"] for p in packs), items),
    }


def load_pred(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, list):
        return {"items": data}
    return data


def find_pred_files(pred: Path) -> dict:
    if pred.is_dir():
        return {p.stem: p for p in sorted(pred.glob("*.json"))}
    return {pred.stem: pred}


def to_md(result: dict) -> str:
    agg = result["aggregate"]
    lines = ["# Score report", "",
             "| pack | items | missed | false_confirmed | needs_review ratio | conflicts detected |",
             "| --- | --- | --- | --- | --- | --- |"]
    for p in result["packs"]:
        cdr = "-" if p["conflict_detection_rate"] is None else "{}/{} ({:.0%})".format(
            p["conflicts_detected"], p["conflicts_in_key"], p["conflict_detection_rate"])
        lines.append("| {} | {} | {} | {} | {:.0%} | {} |".format(
            p["pack_id"], p["items"], p["missed"], p["false_confirmed"],
            p["needs_review_ratio"], cdr))
    lines += ["", "## Overall", "",
              "- packs: {}".format(agg["packs"]),
              "- items: {}".format(agg["items"]),
              "- missed: {} ({:.1%})".format(agg["missed"], agg["missed_rate"] or 0),
              "- false_confirmed: {} ({:.1%})".format(agg["false_confirmed"], agg["false_confirmed_rate"] or 0),
              "- needs_review ratio: {:.1%}".format(agg["needs_review_ratio"] or 0),
              "- conflict detection: {}/{} ({})".format(
                  agg["conflicts_detected"], agg["conflicts_in_key"],
                  "-" if agg["conflict_detection_rate"] is None else "{:.0%}".format(agg["conflict_detection_rate"])),
              ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score predictions against keys")
    ap.add_argument("--pred", required=True, help="prediction file or directory")
    ap.add_argument("--keys", default="keys", help="directory with P01.json ...")
    ap.add_argument("--json", dest="json_out", help="write the full summary as JSON")
    ap.add_argument("--md", dest="md_out", help="write a markdown report")
    ap.add_argument("--only", help="comma separated pack ids")
    args = ap.parse_args(argv)

    keys_dir = Path(args.keys)
    preds = find_pred_files(Path(args.pred))
    only = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    results = []
    for key_file in sorted(keys_dir.glob("*.json")):
        pid = key_file.stem
        if only and pid not in only:
            continue
        key = json.loads(key_file.read_text(encoding="utf-8"))
        pred_file = preds.get(pid)
        if pred_file is None:
            pred = {"items": []}
        else:
            pred = load_pred(pred_file)
        results.append(score_pack(key, pred))
    summary = {"aggregate": aggregate(results), "packs": results}
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    if args.md_out:
        Path(args.md_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md_out).write_text(to_md(summary), encoding="utf-8")
    agg = summary["aggregate"]
    print("packs={packs} items={items} missed={missed} false_confirmed={false_confirmed} "
          "needs_review_ratio={needs_review_ratio} conflict_detection_rate={conflict_detection_rate}".format(**agg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
