"""
tune_large.py — the paper's threshold tuning (src/tune_gate.py, unchanged) for the larger models, on DEV only,
writing to config/gate_thresholds_large.yaml so that the locked config/gate_thresholds.yaml is never touched.
Added 8 Dec 2026 (docs/larger_models_spec.md).

  LLM_MODEL=ollama:qwen3.8:27B OLLAMA_HOST=http://127.0.0.1:11434 python src/tune_large.py collect
  LLM_MODEL=ollama:qwen3.8:27B python src/tune_large.py tune

Later runs read these thresholds with GATE_THRESHOLDS=config/gate_thresholds_large.yaml.
LLM cache: cache/llm_cache_large.sqlite (not the main cache), also for the later larger-model runs.
"""
import argparse

import llm
import tune_gate

tune_gate.THRESHOLDS = tune_gate.ROOT / "config" / "gate_thresholds_large.yaml"
# Separate LLM cache for the larger models: another run may write the main cache at the same time (SQLite locks).
LARGE_CACHE = tune_gate.ROOT / "cache" / "llm_cache_large.sqlite"
_enable_cache = llm.enable_cache
llm.enable_cache = lambda path=LARGE_CACHE: _enable_cache(path)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["collect", "tune"])
    {"collect": tune_gate.collect, "tune": tune_gate.tune}[ap.parse_args().step]()
