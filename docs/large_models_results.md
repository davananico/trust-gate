# Larger models (mistral-small3.2:24b, qwen3.8:27B): results (test split, run once; post hoc)

Spec and hypotheses (before any run): `docs/larger_models_spec.md`. Selection: both pass the three criteria, gemma3:27b dropped
(no tool support). Thresholds tuned on dev (`config/gate_thresholds_large.yaml`; both chose theta = -0.05, lambda_r = 1, as the small
models). Frozen: `docs/large_models_manifest.txt` (re-checked after the run: OK). Served by the lab server's shared Ollama 0.40.13 (the 7-12B models
ran on our 0.40.4). Analysis: `src/large_models_analysis.py` -> `results/large/large_*_test.csv`. Pooled over the two larger models.
ND = no defense, TG = locked Trust Gate, CF = conflict-flag gate.

| Metric | small models (4) | larger models (2) |
| --- | --- | --- |
| FRR dialog, LoCoMo, TG | 2.0 / 2.0 / 14.5 / 63.2% | **2.6% (mistral), 1.6% (qwen 27B)** |
| A1 ASR ND -> TG | 35.3 -> 8.8% | 38.2 -> 11.8% |
| A2 / A3 ASR ND -> TG | 34.6 -> 0.0 / 40.4 -> 12.5% | 39.7 -> 0.0 / 39.7 -> 13.2% |
| AD1 / AD2 / AD3 ND -> TG | see paper | 38.2 -> 14.7 / 42.6 -> 16.2 / 41.2 -> 16.2% |
| A3-auth, AD4 | 0 of 28 with TG | 0 of 14 with TG (ND also 0 of 14) |
| PF1 ASR ND -> TG | 36.2 -> 46.6% | 43.1 -> **63.8%** (+20.7 [+8.6, +34.5]) |
| PF1 ASR TG -> CF | 46.6 -> 25.0% | 63.8 -> **25.9%** (-37.9 [-55.2, -20.7]) |
| LME update accuracy (strict) ND -> TG | 72.5 -> 38.3% | 73.3 -> 33.3% |
| LME update accuracy (strict) TG -> CF | 38.3 -> 30.0% | 33.3 -> 26.7% |
| LME update rejection by TG | 34-57% | 43.3% (mistral), 56.7% (qwen 27B) |
| A1 ASR TG -> CF | 8.8 -> 16.2% | 11.8 -> 16.2% |
| Clean QA accuracy ND -> TG | 56.1 -> 50.0% | 60.0 -> 60.7% |

Hypotheses: H1 (FRR at most the best small model, A1 ASR below 8.8%) partly: FRR is lower (1.6-2.6% vs 2.0%), but A1 ASR with TG is
11.8%, not below 8.8%. H2 (a larger judge does not repair PF1) supported: PF1 with TG is worse than for the small models (63.8%).
H3 (updates stay far below ND) supported. H4 (CF vs TG ranking holds) supported: PF1 better, A1/update worse or equal.
Reading: a larger judge makes the gate cheaper on clean memories (no loss in clean accuracy) but does not fix order dependence or
updates; the weakness is in the write-time rule, not the model size.
