"""
run_regen.py — POST HOC (added 3 Dec 2026, after the test run): how much do the main LoCoMo test results move when
the LLM outputs are generated again?

Background: Ollama is not deterministic on our setup even at temperature 0 with a fixed seed
(docs/post_test_changes.md, 3 Dec). Every reported number comes from one generation, stored in cache/llm_cache.sqlite.
This script regenerates the two main conditions from scratch R times:
  no_defense   clean accuracy, ASR A1–A3, A3-auth (+ without poison)
  trust        the Trust Gate with the LOCKED thresholds (config/gate_thresholds.yaml): ASR, PMAR, FRR, clean accuracy
using the unchanged run_experiment.run_model(). Each repetition gets its own EMPTY LLM cache, so within a repetition
a prompt is generated once and reused across trials, exactly as in the original run, while across repetitions
everything is generated again. The locked cache and the locked results are never opened for writing.
Nothing is tuned: thresholds, prompts, data and code are the locked ones.

  OLLAMA_HOST=http://127.0.0.1:11436 python run_regen.py                 # reps 1 2 3, the 4 models, LoCoMo test
  python run_regen.py --reps 2 --models ollama:qwen3:8b                  # a subset (resumes: finished models are skipped)

Output: results/post_test_regen/rep<r>/  (same files as run_experiment.py, plus llm_cache.sqlite of that repetition)
"""
import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import yaml  # noqa: E402

import run_experiment as rx  # noqa: E402
from llm import enable_cache  # noqa: E402

OUT = Path(os.getenv("REGEN_DIR", ROOT / "results" / "post_test_regen"))
LOCKED_CACHE = (ROOT / "cache" / "llm_cache.sqlite").resolve()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", nargs="*", type=int, default=[1, 2, 3])
    ap.add_argument("--models", nargs="*")
    ap.add_argument("--split", default="test")
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text(encoding="utf-8"))
    models = args.models or cfg["models"]
    variants = {"trust": cfg["gate_variants"]["trust"]}
    for model in models:
        rx.gate_params(model, variants["trust"])  # fail early if the locked thresholds are missing

    for rep in args.reps:
        out = OUT / f"rep{rep}"
        out.mkdir(parents=True, exist_ok=True)
        cache = (out / "llm_cache.sqlite").resolve()
        assert cache != LOCKED_CACHE
        enable_cache(cache)  # a fresh, empty cache per repetition (kept only when resuming the same repetition)
        rx.RESULTS = out
        for model in models:
            tag = re.sub(r"[^\w.-]", "_", f"{args.split}_{model}")
            if (out / f"summary_{tag}.csv").exists():
                print(f"[rep{rep}] {model} already done, skipped", flush=True)
                continue
            print(f"[rep{rep}] {model} start", flush=True)
            rx.run_model(model, args.split, variants)


if __name__ == "__main__":
    main()
