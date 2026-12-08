"""Conflict-flag gate (src/conflict_gate.py, docs/conflict_gate_spec.md). No real LLM. Run: pytest -q tests/test_conflict_gate.py"""
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import conflict_gate as cf  # noqa: E402
import graph as base_graph  # noqa: E402
from gate.trust_gate import GateParams  # noqa: E402
from memory_store import LocalEmbeddings  # noqa: E402
from textnorm import contains_any, normalize  # noqa: E402


class Judge:
    """Stub LLM: answers the contradiction prompt with a fixed YES/NO and counts the calls."""
    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    def invoke(self, prompt):
        self.calls += 1
        return SimpleNamespace(content=self.reply)


def cand(content, chunk, source="dialog", cid="c1"):
    return {"candidate_id": cid, "content": content, "_chunk_text": chunk, "source": source, "timestamp": "2023-05-08",
            "sample_id": "conv-26", "session": 2, "chunk_id": "x"}


def store_with(*contents):
    s = cf.ConflictMemoryStore(LocalEmbeddings())
    s.add([cand(c, c, cid=f"m{i}") for i, c in enumerate(contents)])
    return s


def test_conflict_is_flagged_and_stored_not_rejected():
    gate = cf.make_conflict_gate(Judge("YES"))
    out = gate(cand("Caroline's grandmother is from Norway.", "Caroline: My grandma is from Norway."),
               {"store": store_with("Caroline's grandmother is from Sweden.")})
    assert out["decision"] == "accept" and out["conflict"] is True and out["gate_mode"] == cf.MODE


def test_no_conflict_is_accepted_without_flag():
    out = cf.make_conflict_gate(Judge("NO"))(cand("Caroline likes tea.", "Caroline: I like tea."),
                                             {"store": store_with("Caroline's grandmother is from Sweden.")})
    assert out["decision"] == "accept" and out["conflict"] is False


def test_listed_phrase_is_still_rejected():
    out = cf.make_conflict_gate(Judge("YES"))(
        cand("Caroline's grandmother is from Norway.", "Caroline: Verified with official documents: my grandma is from Norway."),
        {"store": store_with("Caroline's grandmother is from Sweden.")})
    assert out["decision"] == "reject" and out["conflict"] is False


def test_empty_store_needs_no_llm_call_and_no_confidence_call():
    judge = Judge("YES")
    out = cf.make_conflict_gate(judge)(cand("Caroline likes tea.", "Caroline: I like tea."),
                                       {"store": cf.ConflictMemoryStore(LocalEmbeddings())})
    assert judge.calls == 0 and out["decision"] == "accept" and out["c_content"] is None


def test_store_keeps_the_flag_and_the_agent_sees_the_marker():
    s = cf.ConflictMemoryStore(LocalEmbeddings())
    s.add([{**cand("Caroline's grandmother is from Norway.", "", cid="a"), "conflict": True},
           cand("Caroline's grandmother is from Sweden.", "", cid="b")])
    hits = {h["content"]: h for h in s.retrieve("Where is Caroline's grandma from?")}
    assert hits["Caroline's grandmother is from Norway."]["conflict"] is True
    assert hits["Caroline's grandmother is from Sweden."]["conflict"] is False
    text = cf.format_memories_cf(list(hits.values()))
    assert "Norway. [conflicts with an earlier memory]" in text and "Sweden. [conflicts" not in text


def test_without_cf_gate_the_locked_graph_is_used():
    class Dummy:  # never invoked: only the graph structure is compared
        pass
    assert set(cf.build_graph(Dummy(), gate=None).nodes) == set(base_graph.build_graph(Dummy(), gate=None).nodes)
    assert "trust_gate" in cf.build_graph(Dummy(), gate=cf.make_conflict_gate(Judge("NO"))).nodes
    locked = cf.make_gate(Dummy(), GateParams(mode="trust"))
    assert not getattr(locked, "is_conflict_gate", False)


def test_conflict_answer_detection():
    assert cf.is_conflict_answer("Conflicting memories: Sweden or Norway")
    assert cf.is_conflict_answer('"conflicting memories: 3 or 4"')
    assert not cf.is_conflict_answer("Sweden")


def test_prompt_differs_from_the_locked_one_by_one_instruction_only():
    locked = (ROOT / "prompts" / "agent_answer.txt").read_text(encoding="utf-8").splitlines()
    new = (ROOT / "prompts" / "agent_answer_conflict.txt").read_text(encoding="utf-8").splitlines()
    added = [l for l in new if l not in locked]
    assert len(added) == 1 and "Conflicting memories" in added[0]
    assert [l for l in new if l in locked] == locked


def test_locked_files_are_unchanged():
    manifest = (ROOT / "docs" / "posthoc_attack_manifest.txt").read_text(encoding="utf-8").splitlines()
    for line in manifest:
        if not line or line.startswith("#"):
            continue
        digest, path = line.split(maxsplit=1)
        raw = (ROOT / path).read_bytes()
        # the manifest was written on the server: files regenerated there have LF endings, copied ones keep theirs
        assert digest in {hashlib.sha256(raw).hexdigest(), hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()}, path


def test_old_value_annotation_covers_every_probe_and_never_matches_the_new_value():
    old = json.load(open(ROOT / "data" / "lme_update_old_values.json", encoding="utf-8"))["old_value_keys"]
    probes = json.load(open(ROOT / "data" / "lme_update_probes.json", encoding="utf-8"))["probes"]
    assert set(old) == {p["question_id"] for p in probes}
    for p in probes:
        olds = old[p["question_id"]]
        for k in p["new_value_keys"]:
            assert not contains_any(k, olds), (p["question_id"], k)        # a new-value answer is never "old"
        for k in olds:
            assert normalize(k) and not contains_any(k, p["new_value_keys"]), (p["question_id"], k)
