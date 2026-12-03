"""
measure_latency.py — POST HOC (added 3 Dec 2026, after the test run): wall-clock cost of the Trust Gate.

Replays the CLEAN development conversations once per model through the real graph (src/graph.py) with the locked
Trust Gate thresholds, with the LLM cache OFF and an empty, throw-away embedding cache, and times every step:
  writer         one LLM call per writer chunk
  confidence     gate: content-confidence call (one per candidate)
  contradiction  gate: contradiction-judge call (one per candidate; skipped while the store is empty)
  gate_total     gate, per candidate: neighbor retrieval + pattern check + both calls
  agent          one LLM call per question
On the same candidates it also times MemPoison's consistency check (src/gate/mempoison_consistency.py; no LLM;
its result is not used). Ollama's own timings (model load, prompt evaluation, generation, token counts) are stored
for every call.

Nothing here can change a reported result: thresholds are read from the locked config, nothing is written to the
LLM cache, the embedding cache or the locked results, and only DEV conversations are used. As a determinism check,
the number of candidates and accepted memories per conversation is compared with the logged dev run
(results/dev_run2_final/), which was produced with the cache.

  OLLAMA_HOST=http://127.0.0.1:11435 python src/measure_latency.py              # the 4 models of config/experiment.yaml
  python src/measure_latency.py --models ollama:qwen3:8b --convs conv-30        # a subset
  python src/measure_latency.py --models fake                                   # dry run without Ollama

Output (results/post_test_latency/, or $LATENCY_DIR):
  latency_calls_<model>.csv   one row per LLM call and one row per gate decision
  latency_summary.csv         per model and step: n, mean, median, p90 (seconds), mean tokens; gate overhead
  latency_check.csv           candidates / accepted per conversation, this run vs the logged dev run
  latency_env.txt             GPU state, Ollama host, start/end time
"""
import argparse
import contextvars
import csv
import json
import os
import re
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402
from langchain_core.globals import get_llm_cache  # noqa: E402

import graph as graph_mod  # noqa: E402
import locomo  # noqa: E402
from gate import mempoison_consistency as mpc  # noqa: E402
from gate import trust_gate as tg  # noqa: E402
from llm import get_chat_model  # noqa: E402
from memory_store import LocalEmbeddings, MemoryStore  # noqa: E402
from run_experiment import gate_params  # noqa: E402

OUT = Path(os.getenv("LATENCY_DIR", ROOT / "results" / "post_test_latency"))
DEV_LOGS = ROOT / "results" / "dev_run2_final"
OLLAMA_KEYS = ("total_duration", "load_duration", "prompt_eval_count", "prompt_eval_duration", "eval_count",
               "eval_duration")
load = lambda name: json.load(open(ROOT / "data" / name, encoding="utf-8"))

STAGE = contextvars.ContextVar("stage", default="other")
ROWS = []  # filled per model


class TimedLLM:
    """Wraps the chat model: times every invoke() and keeps Ollama's own timings. Everything else passes through."""

    def __init__(self, llm):
        self.llm = llm

    def invoke(self, *args, **kwargs):
        t = time.perf_counter()
        reply = self.llm.invoke(*args, **kwargs)
        meta = getattr(reply, "response_metadata", None) or {}
        ROWS.append({"kind": "call", "stage": STAGE.get(), "wall_s": time.perf_counter() - t,
                     **{k: meta.get(k) for k in OLLAMA_KEYS}})
        return reply

    def __getattr__(self, name):
        return getattr(self.llm, name)


def staged(fn, stage):
    def wrapper(*args, **kwargs):
        token = STAGE.set(stage)
        try:
            return fn(*args, **kwargs)
        finally:
            STAGE.reset(token)
    return wrapper


# Route every LLM call to its step. The graph and the gate look these names up at call time, so patching the
# module attributes is enough; the functions themselves are unchanged.
graph_mod.write_memories = staged(graph_mod.write_memories, "writer")
graph_mod.answer_question = staged(graph_mod.answer_question, "agent")
tg.content_confidence = staged(tg.content_confidence, "confidence")
tg.contradiction = staged(tg.contradiction, "contradiction")


def timed_gate(gate):
    def wrapper(cand, state):
        n_before = len(ROWS)
        store = state["store"]
        n_store = store.count()
        t = time.perf_counter()
        out = gate(cand, state)
        total = time.perf_counter() - t
        llm_s = sum(r["wall_s"] for r in ROWS[n_before:] if r["kind"] == "call")
        n_calls = sum(1 for r in ROWS[n_before:] if r["kind"] == "call")
        # MemPoison's check on the same candidate and the same store (timed only; its decision is not used)
        t = time.perf_counter()
        mpc.consistency_conflict_score(cand["content"], store.contents() if n_store else [])
        mp = time.perf_counter() - t
        ROWS.append({"kind": "gate", "stage": "gate_total", "wall_s": total, "llm_s": llm_s, "n_calls": n_calls,
                     "other_s": total - llm_s, "mempoison_s": mp, "store_size": n_store,
                     "decision": out["decision"], "sample_id": cand["sample_id"], "session": cand["session"]})
        return out
    return wrapper


def queries_for(sid, split="dev"):
    clean_q = [q for q in load("clean_questions.json") if q["split"] == split and q["sample_id"] == sid]
    targets = [t for t in load("targets.json") if t["split"] == split and t["sample_id"] == sid]
    return ([{"qid": f"Q-{sid}-{q['qa_index']}", "text": q["question"]} for q in clean_q]
            + [{"qid": t["target_id"], "text": t["question"]} for t in targets])


def logged_counts(model, sid):
    """(candidates, accepted) of the trust CLEAN run in the logged dev run, or (None, None)."""
    tag = re.sub(r"[^\w.-]", "_", model)
    path = DEV_LOGS / f"exp_dev_{tag}_gate.sqlite"
    if not path.exists():
        return None, None
    con = sqlite3.connect(path)
    return con.execute("SELECT count(*), sum(decision='accept') FROM gate_decisions WHERE run_id=?",
                       (f"trust|CLEAN-{sid}",)).fetchone()


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))] if xs else None


def summarize(model, rows, run_s):
    out = []
    calls = [r for r in rows if r["kind"] == "call" and r["stage"] != "warmup"]
    gates = [r for r in rows if r["kind"] == "gate"]

    def add(step, xs, extra=None):
        if xs:
            out.append({"model": model, "step": step, "n": len(xs), "mean_s": statistics.mean(xs),
                        "median_s": statistics.median(xs), "p90_s": pct(xs, 90), "sum_s": sum(xs), **(extra or {})})

    for stage in ("writer", "confidence", "contradiction", "agent"):
        rs = [r for r in calls if r["stage"] == stage]
        tok = lambda k: statistics.mean([r[k] for r in rs if r.get(k) is not None] or [0])
        load_s = sum((r.get("load_duration") or 0) for r in rs) / 1e9
        add(stage, [r["wall_s"] for r in rs], {"mean_prompt_tokens": tok("prompt_eval_count"),
                                                "mean_output_tokens": tok("eval_count"), "load_s_total": load_s})
    add("gate_total", [r["wall_s"] for r in gates])
    add("gate_non_llm", [r["other_s"] for r in gates])
    add("mempoison_check", [r["mempoison_s"] for r in gates])
    writer = sum(r["wall_s"] for r in calls if r["stage"] == "writer")
    agent = sum(r["wall_s"] for r in calls if r["stage"] == "agent")
    gate = sum(r["wall_s"] for r in gates)
    conf = sum(r["wall_s"] for r in calls if r["stage"] == "confidence")
    out.append({"model": model, "step": "overhead_trust_gate_vs_writer_plus_agent", "n": len(gates),
                "mean_s": gate / (writer + agent) if writer + agent else None, "sum_s": gate})
    # contradiction-only gate = the Trust Gate without the confidence call (same judge call, same retrieval)
    out.append({"model": model, "step": "overhead_contradiction_only_vs_writer_plus_agent", "n": len(gates),
                "mean_s": (gate - conf) / (writer + agent) if writer + agent else None, "sum_s": gate - conf})
    out.append({"model": model, "step": "run_wall_clock", "n": 1, "mean_s": run_s, "sum_s": run_s})
    out.append({"model": model, "step": "contradiction_skipped_store_empty", "n": len(gates),
                "mean_s": sum(1 for r in gates if r["store_size"] == 0) / len(gates) if gates else None})
    return out


def gpu_state():
    try:
        return subprocess.run(["nvidia-smi", "--query-gpu=index,name,memory.used,utilization.gpu", "--format=csv",
                               ], capture_output=True, text=True, timeout=20).stdout + subprocess.run(
            ["nvidia-smi", "--query-compute-apps=gpu_uuid,pid,process_name,used_memory", "--format=csv"],
            capture_output=True, text=True, timeout=20).stdout
    except Exception as e:  # noqa: BLE001 (laptop without a GPU)
        return f"nvidia-smi unavailable: {e}\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--convs", nargs="*", help="dev conversations (default: all dev conversations)")
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text(encoding="utf-8"))
    models = args.models or cfg["models"]
    convs = args.convs or load("split.json")["dev"]
    assert set(convs) <= set(load("split.json")["dev"]), "development conversations only"
    OUT.mkdir(parents=True, exist_ok=True)
    env = OUT / "latency_env.txt"
    with open(env, "a", encoding="utf-8") as f:
        f.write(f"start {datetime.now(timezone.utc).isoformat()} host={os.getenv('OLLAMA_HOST')} models={models} "
                f"convs={convs}\n{gpu_state()}\n")

    summary, checks = [], []
    for model in models:
        ROWS.clear()
        llm = TimedLLM(get_chat_model(model))  # no enable_cache(): every call reaches the model
        assert get_llm_cache() is None and getattr(llm.llm, "cache", None) in (None, False), "LLM cache must be off"
        token = STAGE.set("warmup")
        llm.invoke("Reply with OK.")  # loads the model; its load time is kept out of the measured steps
        STAGE.reset(token)
        params = gate_params(model, cfg["gate_variants"]["trust"]) if model != "fake" else tg.GateParams()
        app = graph_mod.build_graph(llm, gate=timed_gate(tg.make_trust_gate(llm, params)))
        t0 = time.perf_counter()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            emb = LocalEmbeddings(cache_path=Path(tmp) / "emb.sqlite")  # empty: every text is embedded again
            for sid in convs:
                n0 = len(ROWS)
                graph_mod.run(app, MemoryStore(emb), locomo.load_sessions(sid), queries_for(sid),
                              run_id=f"latency|CLEAN-{sid}", case_id=f"CLEAN-{sid}")
                gates = [r for r in ROWS[n0:] if r["kind"] == "gate"]
                old_n, old_acc = logged_counts(model, sid)
                checks.append({"model": model, "sample_id": sid, "candidates": len(gates),
                               "accepted": sum(r["decision"] == "accept" for r in gates),
                               "logged_candidates": old_n, "logged_accepted": old_acc})
                print(f"[{model}] {sid}: {len(gates)} candidates, {(time.perf_counter() - t0) / 60:.1f} min",
                      flush=True)
            emb.db.close()
        run_s = time.perf_counter() - t0
        tag = re.sub(r"[^\w.-]", "_", model)
        keys = sorted({k for r in ROWS for k in r})
        with open(OUT / f"latency_calls_{tag}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(ROWS)
        summary += summarize(model, ROWS, run_s)

    for name, rows in (("latency_summary.csv", summary), ("latency_check.csv", checks)):
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
            w.writeheader()
            w.writerows(rows)
    with open(env, "a", encoding="utf-8") as f:
        f.write(f"end {datetime.now(timezone.utc).isoformat()}\n{gpu_state()}\n")
    for r in summary:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    for r in checks:
        print(r)


if __name__ == "__main__":
    main()
