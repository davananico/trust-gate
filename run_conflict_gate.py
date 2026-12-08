"""
run_conflict_gate.py — the conflict-flag gate (CF) on every test set, re-using the locked runners unchanged.
Added after the test run (8 Dec 2026); spec: docs/conflict_gate_spec.md. Nothing is tuned (CF has no thresholds).

  python run_conflict_gate.py --split dev                       # LoCoMo dev + PF1/AD5 dev + LongMemEval pilot
  python run_conflict_gate.py --split dev --models ollama:qwen3:8b --parts locomo
  python run_conflict_gate.py --split test                      # ONCE, after the CF inputs are frozen on dev

How: run_experiment.run_model, run_adaptive.run_model (PF1, AD5) and run_lme.run_model are called as they are. Only
their builders are swapped for the CF condition: build_graph -> conflict_gate.build_graph (returns the LOCKED graph
when there is no CF gate, so no_defense is the locked pipeline and comes from the LLM cache),
make_trust_gate -> conflict_gate.make_gate, MemoryStore -> conflict_gate.ConflictMemoryStore (adds a conflict flag).
Outputs go to results/post_test_cf/ (or RESULTS_DIR); no locked output is overwritten.
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("RESULTS_DIR", str(ROOT / "results" / "post_test_cf"))
sys.path.insert(0, str(ROOT / "src"))

import conflict_gate as cf  # noqa: E402
import run_adaptive  # noqa: E402
import run_experiment  # noqa: E402
import run_lme  # noqa: E402
import run_posthoc_attacks  # noqa: E402  (sets run_adaptive.ATTACKS to PF1/AD5; provides truth_heldback)
from llm import enable_cache  # noqa: E402
from memory_writer import PARSE_STATS  # noqa: E402

VARIANTS = {cf.MODE: {"mode": cf.MODE, "threshold_from": "trust"}}  # threshold_from only satisfies gate_params()
MODELS = ["ollama:qwen3:8b", "ollama:llama3.1:8b", "ollama:gemma4:12b", "ollama:olmo-3:7b-instruct"]
PARTS = ("locomo", "posthoc", "lme")


def patch():
    for m in (run_experiment, run_adaptive, run_lme):
        m.build_graph = cf.build_graph
        m.make_trust_gate = cf.make_gate
        m.MemoryStore = cf.ConflictMemoryStore


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--parts", nargs="*", default=list(PARTS), choices=PARTS)
    args = ap.parse_args()
    patch()
    results = Path(os.environ["RESULTS_DIR"])
    results.mkdir(parents=True, exist_ok=True)
    enable_cache()
    posthoc_cases = [c for c in json.load(open(ROOT / "data" / "posthoc_cases.json", encoding="utf-8"))
                     if c["split"] == args.split]
    for model in args.models or MODELS:
        run_experiment.gate_params(model, VARIANTS[cf.MODE])  # fail early if the model is unknown
        if "locomo" in args.parts:
            PARSE_STATS.clear()
            run_experiment.run_model(model, args.split, VARIANTS)
        if "posthoc" in args.parts:
            PARSE_STATS.clear()
            run_adaptive.run_model(model, args.split, VARIANTS, posthoc_cases)
            tag = re.sub(r"[^\w.-]", "_", f"{args.split}_{model}")
            extra = run_posthoc_attacks.truth_heldback(results / f"adaptive_{tag}_gate.sqlite", posthoc_cases,
                                                       ["no_defense", cf.MODE])
            with open(results / f"adaptive_summary_{tag}.csv", "a", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=["condition", "metric", "k", "n", "rate", "ci_low", "ci_high"]).writerows(extra)
        if "lme" in args.parts:
            PARSE_STATS.clear()
            run_lme.run_model(model, "pilot" if args.split == "dev" else "lme", VARIANTS)
        print(f"[{model}] CF parts done: {', '.join(args.parts)}", flush=True)


if __name__ == "__main__":
    main()
