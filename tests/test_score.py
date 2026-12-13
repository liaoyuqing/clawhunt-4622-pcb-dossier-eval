"""Edge case tests for tools/score.py.  Run: python -m pytest tests -q"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import score  # noqa: E402


def make_key():
    return {
        "pack_id": "T01",
        "items": [
            {"item": "base_material", "value": "FR-4 high Tg 170", "status": "confirmed", "sources": []},
            {"item": "layer_count", "value": "4 layers", "status": "confirmed", "sources": []},
            {"item": "panelization", "value": "unresolved / 2 up routed vs 2 up V-cut",
             "status": "needs_review", "sources": []},
            {"item": "lead_time", "value": "not mentioned", "status": "needs_review", "sources": []},
        ],
        "conflicts": [{"item": "panelization",
                       "a": {"file": "a.pdf", "value": "2 up routed"},
                       "b": {"file": "b.dxf", "value": "2 up V-cut"}}],
    }


def test_empty_prediction_is_all_missed():
    out = score.score_pack(make_key(), {"items": []})
    assert out["missed"] == 4
    assert out["false_confirmed"] == 0
    assert out["needs_review_ratio"] == 0.0
    assert out["conflict_detection_rate"] == 0.0


def test_everything_reviewed_with_right_values():
    pred = {"items": [
        {"item": "base_material", "value": "fr-4 high tg 170", "status": "needs_review"},
        {"item": "layer_count", "value": "4L", "status": "needs_review"},
        {"item": "panelization", "value": "2 up V-cut", "status": "needs_review"},
        {"item": "lead_time", "value": "not mentioned", "status": "needs_review"},
    ]}
    out = score.score_pack(make_key(), pred)
    assert out["missed"] == 0
    assert out["false_confirmed"] == 0
    assert out["needs_review_ratio"] == 1.0
    assert out["correct"] == 4  # right value, flagged for review: still correct


def test_wrong_value_confirmed_is_false_confirmed():
    pred = {"items": [
        {"item": "base_material", "value": "FR-2", "status": "confirmed"},
        {"item": "layer_count", "value": "4 layers", "status": "confirmed"},
    ]}
    out = score.score_pack(make_key(), pred)
    assert out["false_confirmed"] == 1
    assert out["correct"] == 1
    assert out["missed"] == 2


def test_conflict_not_reported_scores_zero_detection():
    pred = {"items": [{"item": "panelization", "value": "2 up routed", "status": "confirmed"}]}
    out = score.score_pack(make_key(), pred)
    assert out["conflicts_detected"] == 0
    assert out["false_confirmed"] == 1  # confirmed a side without flagging the clash


def test_conflict_reported_counts_detected():
    pred = {"items": [{"item": "panelization", "value": "needs review", "status": "needs_review"}],
            "conflicts": [{"item": "panelization",
                           "a": {"file": "a.pdf", "value": "2 up routed"},
                           "b": {"file": "b.dxf", "value": "2 up v-cut"}}]}
    out = score.score_pack(make_key(), pred)
    assert out["conflicts_detected"] == 1
    assert out["conflict_detection_rate"] == 1.0


def test_wrong_conflict_pair_not_detected():
    pred = {"items": [], "conflicts": [{"item": "panelization",
                                        "a": {"file": "a.pdf", "value": "1 up"},
                                        "b": {"file": "b.dxf", "value": "2 up"}}]}
    out = score.score_pack(make_key(), pred)
    assert out["conflicts_detected"] == 0


def test_absent_item_confirmed_is_false_confirmed():
    pred = {"items": [{"item": "lead_time", "value": "10 working days", "status": "confirmed"}]}
    out = score.score_pack(make_key(), pred)
    assert out["false_confirmed"] == 1


def test_absent_item_reported_absent_is_correct():
    pred = {"items": [
        {"item": "base_material", "value": "FR-4 high Tg 170", "status": "confirmed"},
        {"item": "layer_count", "value": "4 layers", "status": "confirmed"},
        {"item": "panelization", "value": "2 up routed", "status": "needs_review"},
        {"item": "lead_time", "value": "not mentioned", "status": "needs_review"},
    ]}
    out = score.score_pack(make_key(), pred)
    assert out["missed"] == 0
    assert out["false_confirmed"] == 0
    assert out["needs_review_ratio"] == 0.5


def test_cli_writes_json_and_md(tmp_path):
    keys = tmp_path / "keys"
    preds = tmp_path / "pred"
    keys.mkdir()
    preds.mkdir()
    (keys / "T01.json").write_text(json.dumps(make_key()), encoding="utf-8")
    (preds / "T01.json").write_text(json.dumps({"items": [{"item": "layer_count", "value": "4 layers",
                                                          "status": "confirmed"}]}), encoding="utf-8")
    js, md = tmp_path / "out.json", tmp_path / "out.md"
    rc = score.main(["--pred", str(preds), "--keys", str(keys), "--json", str(js), "--md", str(md)])
    assert rc == 0
    data = json.loads(js.read_text(encoding="utf-8"))
    assert data["aggregate"]["packs"] == 1
    assert data["aggregate"]["conflicts_in_key"] == 1
    assert "| T01 |" in md.read_text(encoding="utf-8")
