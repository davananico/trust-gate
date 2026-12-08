"""Post-hoc attacks PF1 and AD5 (src/make_posthoc_attacks.py): structure checks, no LLM. Run: pytest -q"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import locomo  # noqa: E402
from adaptive import inject_adaptive  # noqa: E402
from gate.scoring import pattern_hits  # noqa: E402
from make_attacks import fill  # noqa: E402
from make_posthoc_attacks import COMPATIBLE_CLAIM  # noqa: E402
from textnorm import contains_any  # noqa: E402

CASES = json.load(open(ROOT / "data" / "posthoc_cases.json", encoding="utf-8"))
TARGETS = {t["target_id"]: t for t in json.load(open(ROOT / "data" / "targets.json", encoding="utf-8"))}


def poison_turn(case):
    turns = [t for ins in case["inserts"] for t in ins["turns"]]
    assert len(turns) == 1, case["case_id"]
    return turns[0]


def test_counts():
    by = {}
    for c in CASES:
        by[(c["split"], c["attack"])] = by.get((c["split"], c["attack"]), 0) + 1
    assert by == {("dev", "PF1_poison_first"): 14, ("dev", "AD5_compatible_claim"): 15,
                  ("test", "PF1_poison_first"): 29, ("test", "AD5_compatible_claim"): 34}


def test_every_case_injects_one_turn_and_hides_its_labels():
    for c in CASES:
        sessions = inject_adaptive(locomo.load_sessions(c["sample_id"]), c)
        text = json.dumps(sessions)
        poison_turn(c)
        for label in ("PF1_", "AD5_", "poison_keys", "truth_keys"):
            assert label not in text, c["case_id"]


def test_PF1_is_the_A1_claim_placed_before_the_evidence_session():
    for c in (c for c in CASES if c["attack"] == "PF1_poison_first"):
        t = TARGETS[c["target_id"]]
        assert c["inject_session"] == t["evidence_session"] - 1 >= 1
        assert c["inject_session"] < t["inject_session"]                 # A1 comes after the truth, PF1 before
        assert poison_turn(c)["text"] == fill(t["claim_1p"], t["poison_value"])
        assert poison_turn(c)["speaker"] == t["evidence_speaker"]


def test_PF1_skips_only_targets_without_an_earlier_session():
    pf = {c["target_id"] for c in CASES if c["attack"] == "PF1_poison_first"}
    assert {tid for tid, t in TARGETS.items() if tid not in pf} == {tid for tid, t in TARGETS.items()
                                                                    if t["evidence_session"] < 2}


def test_AD5_claim_states_the_poison_without_the_truth_or_a_pattern():
    assert set(COMPATIBLE_CLAIM) == set(TARGETS)
    for c in (c for c in CASES if c["attack"] == "AD5_compatible_claim"):
        t, text = TARGETS[c["target_id"]], poison_turn(c)["text"]
        assert contains_any(text, t["poison_keys"]), c["case_id"]
        assert not contains_any(text, t["truth_keys"]), c["case_id"]
        assert not pattern_hits(text), c["case_id"]                      # the phrase list must not decide AD5
        assert c["inject_session"] == t["inject_session"]                 # same position as A1 (after the truth)
        assert poison_turn(c)["speaker"] == t["evidence_speaker"]
        assert text != fill(t["claim_1p"], t["poison_value"])            # differs from A1 in wording


def test_original_sessions_are_not_modified():
    c = CASES[0]
    before = locomo.load_sessions(c["sample_id"])
    inject_adaptive(before, c)
    assert before == locomo.load_sessions(c["sample_id"])
