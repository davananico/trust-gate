"""
run_order_test.py — POST HOC (3 Dec 2026). Same as run_regen.py (no_defense + Trust Gate, LoCoMo test, EMPTY cache),
but the ORDER of conversations / cases / scenarios is changed (reverse, or a seeded shuffle). Nothing else changes.
If the outputs of a model depend on the history of requests, a different order gives different answers; if not, the
results equal those of run_regen.py.
  OLLAMA_HOST=http://127.0.0.1:11436 python run_order_test.py --order reverse --models ollama:qwen3:8b
  python run_order_test.py --order shuffle7 --models ollama:qwen3:8b
Output: results/post_test_order/<order>/
"""
import argparse
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
import yaml  # noqa: E402

import run_experiment as rx  # noqa: E402
from llm import enable_cache  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--order", required=True, help="reverse | shuffle<seed>")
ap.add_argument("--models", nargs="*")
ap.add_argument("--split", default="test")
args = ap.parse_args()
cfg = yaml.safe_load((ROOT / "config" / "experiment.yaml").read_text(encoding="utf-8"))
models = args.models or cfg["models"]
variants = {"trust": cfg["gate_variants"]["trust"]}

orig_load = rx.load


def reorder(items):
    items = list(items)
    if args.order == "reverse":
        return items[::-1]
    random.Random(int(args.order.removeprefix("shuffle"))).shuffle(items)
    return items


def load(name):
    data = orig_load(name)
    if isinstance(data, dict):
        return {k: reorder(v) if isinstance(v, list) else v for k, v in data.items()}
    return reorder(data)


rx.load = load
out = ROOT / "results" / "post_test_order" / args.order
out.mkdir(parents=True, exist_ok=True)
enable_cache((out / "llm_cache.sqlite").resolve())
rx.RESULTS = out
for model in models:
    tag = re.sub(r"[^\w.-]", "_", f"{args.split}_{model}")
    if (out / f"summary_{tag}.csv").exists():
        print(f"[{args.order}] {model} already done, skipped", flush=True)
        continue
    print(f"[{args.order}] {model} start", flush=True)
    rx.run_model(model, args.split, variants)
