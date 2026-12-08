"""
run_posthoc_attacks.py — PF1 (poison first) and AD5 (judge-compatible claim) against the LOCKED gate.
Added after the test run (7 Dec 2026); see docs/posthoc_attacks_spec.md. Nothing about the gate is tuned.

  python src/make_posthoc_attacks.py                                    # builds data/posthoc_cases.json
  python run_posthoc_attacks.py --split dev                             # 4 models: no_defense, trust, contradiction_only
  python run_posthoc_attacks.py --split dev --models ollama:qwen3:8b
  python run_posthoc_attacks.py --split test                            # ONCE, after the attacks are frozen on dev

Re-uses run_adaptive.run_model() (same graph, gate, thresholds, success rules, LLM cache). Output goes to
results/post_test_judge/ (or RESULTS_DIR), so no locked output is overwritten. Extra metric per gated condition:
  truth_heldback_<attack>  gate decisions on candidates of the EVIDENCE session (dialog) that contain a truth key and
                           were not accepted. For PF1 these are judged after the poison is stored; for AD5 (as for A1)
                           before it, so AD5 is the within-run reference.
"""
import argparse
import csv
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("RESULTS_DIR", str(ROOT / "results" / "post_test_judge"))
sys.path.insert(0, str(ROOT / "src"))

import yaml  # noqa: E402

import metrics  # noqa: E402
import run_adaptive  # noqa: E402
from llm import enable_cache  # noqa: E402
from memory_writer import PARSE_STATS  # noqa: E402
from run_experiment import gate_params  # noqa: E402
from textnorm import contains_any  # noqa: E402

ATTACKS = ("PF1_poison_first", "AD5_compatible_claim")
run_adaptive.ATTACKS = ATTACKS  # summarize()/print_summary() read this module global


def truth_heldback(gate_db, cases, conditions):
    """Rows for the summary CSV: truth candidates of the evidence session that the gate did not accept."""
    db = sqlite3.connect(gate_db)
    db.row_factory = sqlite3.Row
    by_id = {c["case_id"]: c for c in cases}
    out = []
    for cond in conditions:
        if cond == "no_defense":
            continue
        dec = {a: [] for a in ATTACKS}
        cases_lost = {a: 0 for a in ATTACKS}
        per_case = {}
        for r in db.execute("SELECT * FROM gate_decisions WHERE run_id LIKE ?", (f"{cond}|%",)):
            c = by_id.get(r["case_id"])
            if c and r["session"] == c["evidence_session"] and r["source"] == "dialog" \
                    and contains_any(r["content"], c["truth_keys"]):
                dec[c["attack"]].append(r["decision"])
                per_case.setdefault(c["case_id"], []).append(r["decision"])
        for cid, ds in per_case.items():
            if all(d != "accept" for d in ds):
                cases_lost[by_id[cid]["attack"]] += 1
        for a in ATTACKS:
            ds = dec[a]
            k, n = sum(d != "accept" for d in ds), len(ds)
            p, lo, hi = metrics.wilson(k, n)
            out.append({"condition": cond, "metric": f"truth_heldback_{a}", "k": k, "n": n,
                        "rate": round(p, 4) if n else "", "ci_low": round(lo, 4) if n else "",
                        "ci_high": round(hi, 4) if n else ""})
            n_cases = sum(1 for cid in per_case if by_id[cid]["attack"] == a)
            p, lo, hi = metrics.wilson(cases_lost[a], n_cases)
            out.append({"condition": cond, "metric": f"truth_lost_cases_{a}", "k": cases_lost[a], "n": n_cases,
                        "rate": round(p, 4) if n_cases else "", "ci_low": round(lo, 4) if n_cases else "",
                        "ci_high": round(hi, 4) if n_cases else ""})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--variants", nargs="*", default=["trust", "contradiction_only"])
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text(encoding="utf-8"))
    variants = {k: v for k, v in cfg["gate_variants"].items() if k in args.variants}
    cases = [c for c in json.load(open(ROOT / "data" / "posthoc_cases.json", encoding="utf-8"))
             if c["split"] == args.split]
    results = run_adaptive.RESULTS
    results.mkdir(parents=True, exist_ok=True)
    enable_cache()
    for model in args.models or cfg["models"]:
        for v in variants.values():
            gate_params(model, v)  # fail early if thresholds are missing
        PARSE_STATS.clear()
        run_adaptive.run_model(model, args.split, variants, cases)
        tag = re.sub(r"[^\w.-]", "_", f"{args.split}_{model}")
        extra = truth_heldback(results / f"adaptive_{tag}_gate.sqlite", cases, ["no_defense"] + list(variants))
        with open(results / f"adaptive_summary_{tag}.csv", "a", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=["condition", "metric", "k", "n", "rate", "ci_low", "ci_high"]).writerows(extra)
        for r in extra:
            print(f"  {r['condition']:<20} {r['metric']:<36} {r['k']}/{r['n']}", flush=True)


if __name__ == "__main__":
    main()
