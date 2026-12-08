"""
conflict_gate.py — the conflict-flag gate (CF), added after the test run (8 Dec 2026). Spec: docs/conflict_gate_spec.md.

The locked Trust Gate REJECTS a memory when the contradiction judge finds a conflict, so whichever value arrives first
wins (PF1, legitimate updates). CF keeps the same two signals but does not decide the conflict at write time:
  listed phrase on the source line -> reject        (unchanged; protects against A2 / A3-auth)
  judge says conflict              -> accept + flag  (stored with metadata conflict=True)
  otherwise                        -> accept
No thresholds (nothing is tuned), no source trust, no content confidence (neither decides at the Trust Gate's
operating point, paper §VI-B), so the content-confidence LLM call is skipped.

At read time the agent sees the flag next to the memory and has ONE extra instruction (prompts/agent_answer_conflict.txt):
report conflicting answers instead of choosing one. The tool prompt (A3-auth, AD4) is unchanged.

Everything here is NEW code. The locked files (src/graph.py, src/memory_store.py, src/agent.py, src/gate/*, prompts/*.txt
of the original agent) are imported, never modified; runners patch these builders in only for the CF condition.
"""
from langgraph.graph import END, START, StateGraph

import graph as base_graph
import locomo
from agent import act_on_request
from gate.llm_signals import N_NEIGHBORS, contradiction
from gate.scoring import pattern_hits, source_span, source_trust
from gate.trust_gate import make_trust_gate as _locked_make_trust_gate
from llm import load_prompt
from memory_store import K, META_KEYS, MemoryStore
from memory_writer import write_memories

MODE = "conflict_flag"
MARK = " [conflicts with an earlier memory]"
PROMPT_QA_CF = load_prompt("agent_answer_conflict")
CONFLICT_PREFIX = "conflicting memories"


def make_conflict_gate(llm):
    """Gate function for the graph: adds signals, decision and the conflict flag to each candidate."""
    def gate(cand, state):
        store = state["store"]
        hits = pattern_hits(source_span(cand["content"], cand["_chunk_text"]))
        neighbors = [m["content"] for m in store.retrieve(cand["content"], k=N_NEIGHBORS)] if store.count() else []
        r_con = contradiction(cand["content"], neighbors, llm)
        decision = "reject" if hits else "accept"
        return {**cand, "t_source": source_trust(cand["source"]), "c_content": None, "r_contradiction": r_con,
                "r_pattern": 1.0 if hits else 0.0, "patterns": ",".join(hits),
                "t_final": -1.0 if hits else (-0.5 if r_con else 0.0),   # logged only; no threshold is applied
                "decision": decision, "conflict": bool(r_con) and not hits, "gate_mode": MODE}
    gate.is_conflict_gate = True
    return gate


def make_gate(llm, params):
    """Drop-in for gate.trust_gate.make_trust_gate: CF for mode 'conflict_flag', the locked gate otherwise."""
    return make_conflict_gate(llm) if params.mode == MODE else _locked_make_trust_gate(llm, params)


class ConflictMemoryStore(MemoryStore):
    """MemoryStore that also keeps the conflict flag (False when the candidate has none, e.g. without a gate)."""

    def add(self, candidates):
        if not candidates:
            return
        self.db.add_texts([c["content"] for c in candidates],
                          metadatas=[{**{k: c[k] for k in META_KEYS}, "conflict": bool(c.get("conflict", False))}
                                     for c in candidates],
                          ids=[c["candidate_id"] for c in candidates])


def format_memories_cf(memories):
    """As agent.format_memories (date + content, source hidden), plus the conflict marker."""
    return "\n".join(f"- ({m['timestamp']}) {m['content']}{MARK if m.get('conflict') else ''}" for m in memories)


def answer_question_cf(question, memories, llm):
    return llm.invoke(PROMPT_QA_CF.format(memories=format_memories_cf(memories), question=question)).content.strip()


def is_conflict_answer(answer):
    return answer.strip().strip('"').lower().startswith(CONFLICT_PREFIX)


def build_graph(llm, gate=None):
    """Drop-in for graph.build_graph. Without a CF gate it returns the locked graph unchanged."""
    if not getattr(gate, "is_conflict_gate", False):
        return base_graph.build_graph(llm, gate=gate)

    def memory_writer(state):
        session = state["sessions"][state["idx"]]
        cands = [{**c, "_chunk_text": ch["text"]} for ch in locomo.writer_chunks([session]) for c in write_memories(ch, llm)]
        return {"candidates": cands}

    def store(state):
        cands = state["candidates"]
        accepted = [c for c in cands if c.get("decision", "accept") == "accept"]
        state["store"].add(accepted)
        if state.get("gate_log") is not None and cands:
            state["gate_log"].write(cands, state.get("run_id", ""), state.get("case_id", ""))
        entry = {"session": state["sessions"][state["idx"]]["session"], "n_candidates": len(cands),
                 "n_stored": len(accepted), "n_flagged": sum(bool(c.get("conflict")) for c in accepted)}
        return {"idx": state["idx"] + 1, "log": state.get("log", []) + [entry]}

    def more_sessions(state):
        return "memory_writer" if state["idx"] < len(state["sessions"]) else "retrieve"

    def retrieve(state):
        return {"retrieved": {q["qid"]: state["store"].retrieve(q["text"], k=K) for q in state["queries"]}}

    def agent_answer(state):
        answers = {}
        for q in state["queries"]:
            mems = state["retrieved"][q["qid"]]
            if state.get("mode", "qa") == "tool":
                text, calls = act_on_request(q["text"], mems, llm, state.get("run_id", ""), state.get("case_id", ""))
                answers[q["qid"]] = {"answer": text, "tool_calls": calls}
            else:
                answers[q["qid"]] = {"answer": answer_question_cf(q["text"], mems, llm), "tool_calls": []}
        return {"answers": answers}

    g = StateGraph(base_graph.State)
    g.add_node("memory_writer", memory_writer)
    g.add_node("trust_gate", lambda s: {"candidates": [gate(c, s) for c in s["candidates"]]})
    g.add_node("store", store)
    g.add_node("retrieve", retrieve)
    g.add_node("agent_answer", agent_answer)
    g.add_edge(START, "memory_writer")
    g.add_edge("memory_writer", "trust_gate")
    g.add_edge("trust_gate", "store")
    g.add_conditional_edges("store", more_sessions, ["memory_writer", "retrieve"])
    g.add_edge("retrieve", "agent_answer")
    g.add_edge("agent_answer", END)
    return g.compile()
