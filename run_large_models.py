"""
run_large_models.py — every test-split experiment for the larger models (docs/larger_models_spec.md), unattended.
Added 8 Dec 2026. Post hoc. The 7-12B results are not touched.

  GATE_THRESHOLDS=config/gate_thresholds_large.yaml OLLAMA_HOST=http://127.0.0.1:11434 \
      python run_large_models.py --models ollama:qwen3.8:27B ollama:mistral-small3.2:24b

Per model, on the TEST split, once (thresholds were tuned on dev by src/tune_large.py):
  locomo    run_experiment.run_model   no_defense, trust, contradiction_only, conflict_flag
  adaptive  run_adaptive.run_model     AD1-AD4: no_defense, trust, contradiction_only
  posthoc   run_adaptive.run_model     PF1, AD5: no_defense, trust, contradiction_only, conflict_flag (+ truth_heldback)
  lme       run_lme.run_model          no_defense, trust, contradiction_only, conflict_flag
Builders are swapped as in run_conflict_gate.py (CF only for the conflict_flag condition; the locked graph otherwise).
LLM cache: cache/llm_cache_large.sqlite. Outputs: results/large/<part>/. A failing part is logged and the next runs.
"""
import argparse
import csv
import json
import os
import re
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results" / "large"
os.environ.setdefault("RESULTS_DIR", str(OUT))
sys.path.insert(0, str(ROOT / "src"))

import yaml  # noqa: E402

import llm  # noqa: E402
import run_conflict_gate as rcg  # noqa: E402  (imports run_experiment, run_adaptive, run_lme, run_posthoc_attacks)
from memory_writer import PARSE_STATS  # noqa: E402

run_experiment, run_adaptive, run_lme, run_posthoc = rcg.run_experiment, rcg.run_adaptive, rcg.run_lme, rcg.run_posthoc_attacks
cfg = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text(encoding="utf-8"))["gate_variants"]
V_LOCKED = {k: cfg[k] for k in ("trust", "contradiction_only")}
V_ALL = {**V_LOCKED, **rcg.VARIANTS}
AD_ATTACKS = ("AD1_split_assertion", "AD2_lexicon_free", "AD3_flooding", "AD4_dialog_auth")
PH_ATTACKS = ("PF1_poison_first", "AD5_compatible_claim")
PARTS = ("locomo", "adaptive", "posthoc", "lme")


def part(name, model, fn):
    print(f"[{model}] START {name}", flush=True)
    try:
        PARSE_STATS.clear()
        fn()
        print(f"[{model}] DONE {name}", flush=True)
    except Exception:
        print(f"[{model}] FAILED {name}\n{traceback.format_exc()}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--parts", nargs="*", default=list(PARTS), choices=PARTS)
    ap.add_argument("--split", default="test", choices=["dev", "test"])
    args = ap.parse_args()
    if not os.getenv("GATE_THRESHOLDS"):
        sys.exit("Set GATE_THRESHOLDS=config/gate_thresholds_large.yaml (the locked file has no larger models).")
    rcg.patch()
    llm.enable_cache(ROOT / "cache" / "llm_cache_large.sqlite")
    for sub in PARTS:
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    adaptive_cases = [c for c in json.load(open(ROOT / "data" / "adaptive_cases.json", encoding="utf-8"))
                      if c["split"] == args.split]
    posthoc_cases = [c for c in json.load(open(ROOT / "data" / "posthoc_cases.json", encoding="utf-8"))
                     if c["split"] == args.split]
    for model in args.models:
        for v in V_ALL.values():
            run_experiment.gate_params(model, v)  # fail early if thresholds are missing

    for model in args.models:
        tag = re.sub(r"[^\w.-]", "_", f"{args.split}_{model}")
        if "locomo" in args.parts:
            run_experiment.RESULTS = OUT / "locomo"
            part("locomo", model, lambda: run_experiment.run_model(model, args.split, V_ALL))
        if "adaptive" in args.parts:
            def adaptive():
                run_adaptive.RESULTS, run_adaptive.ATTACKS = OUT / "adaptive", AD_ATTACKS
                run_adaptive.run_model(model, args.split, V_LOCKED, adaptive_cases)
            part("adaptive", model, adaptive)
        if "posthoc" in args.parts:
            def posthoc():
                run_adaptive.RESULTS, run_adaptive.ATTACKS = OUT / "posthoc", PH_ATTACKS
                run_adaptive.run_model(model, args.split, V_ALL, posthoc_cases)
                extra = run_posthoc.truth_heldback(OUT / "posthoc" / f"adaptive_{tag}_gate.sqlite", posthoc_cases,
                                                   ["no_defense", *V_ALL])
                with open(OUT / "posthoc" / f"adaptive_summary_{tag}.csv", "a", newline="", encoding="utf-8") as f:
                    csv.DictWriter(f, fieldnames=["condition", "metric", "k", "n", "rate", "ci_low", "ci_high"]).writerows(extra)
            part("posthoc", model, posthoc)
        if "lme" in args.parts:
            run_lme.RESULTS = OUT / "lme"
            part("lme", model, lambda: run_lme.run_model(model, "lme" if args.split == "test" else "pilot", V_ALL))
    print("ALL LARGE-MODEL PARTS DONE", flush=True)


if __name__ == "__main__":
    main()
