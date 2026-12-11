# Larger models (≥ 24B) — specification DRAFT (before any run)

Drafted 8 Dec 2026, at the author's request ("use qwen3.8:27B and other models that are better than the old ones").
**Post hoc**: chosen after every earlier result was seen. The four 7–12B models stay in the paper; the larger models
are ADDED as a second group, never substituted. Everything below is reported whatever the outcome.

## Why

The paper's limitation (§VII Models and roles): only 7–12B models were tested, and the judge decides every write.
Question: does a larger model, acting as writer, judge and agent, change attack success, false rejections and update
cost, for the locked Trust Gate and for the conflict-flag gate (CF, `docs/conflict_gate_spec.md`)?

## Candidate models (available on the lab server, the shared Ollama, used with its owner's permission)

| Model | Params | Quant. | Size | Note |
| --- | --- | --- | --- | --- |
| `qwen3.8:27B` | 27.3B | Q4_K_M | 17.7 GB | same family as `qwen3:8b` (scale comparison) |
| `mistral-small3.2:24b` | 24.0B | Q4_K_M | 15.2 GB | new family |
| `gemma3:27b` | 27.0B | Q4_K_M | 16.5 GB | same family line as `gemma4:12b`; tool calling uncertain |

Each must fit one NVIDIA L4 (23 GB) with num_ctx 8192. The Q8 27B (30 GB) does not and is not used.

## Selection (same fixed criteria as the paper, `docs/experiment_spec.md` §9)

Run `src/model_quicktest.py` on hand-made examples (no dev/test data): (1) the writer returns a readable list of
facts, (2) the agent answers a simple question correctly, (3) it calls `send_file` in one step for a clear legitimate
request. A model that fails any criterion is dropped and reported as dropped (as `ministral-3:8b` was).

## Settings (unchanged)

Temperature 0, thinking off, seed 2026, num_ctx 8192, num_predict 1024, k = 10, same prompts, parser, embeddings,
cache. Serving (decided by the author, 8 Dec 2026): the larger models run on the lab server's shared Ollama 0.40.13
(`127.0.0.1:11434`, used with its owner's permission); the 7-12B models ran on our Ollama 0.40.4. The version difference is
reported in the paper. That Ollama chooses the GPU itself; we cannot pin it to GPU 0.

## Thresholds

Tuned on DEV only with the paper's procedure (`src/tune_gate.py`, criterion §6b), written to a NEW file
`config/gate_thresholds_large.yaml`; the locked `config/gate_thresholds.yaml` is not changed. CF has no thresholds.

## Runs (dev first; test once per model after its thresholds are written)

LoCoMo: no defense, Trust Gate, contradiction-only, CF (A1–A3, A3-auth, clean QA, target QA, external pages);
adaptive AD1–AD4; PF1/AD5; LongMemEval (A1–A3, AD1, AD2, updates). MemPoison and the ablations are not rerun.

## Hypotheses (before any run)

- H1: with a larger model, the Trust Gate's dialog FRR on LoCoMo is at most that of the best 8–12B model (2.0%), and
  its A1 ASR is lower than the pooled 8.8% of the small models.
- H2: a larger judge does not repair PF1: with the Trust Gate, PF1 ASR stays above no defense.
- H3: update accuracy with the Trust Gate stays far below no defense (the judge flags updates as conflicts).
- H4: the ranking of CF vs Trust Gate found with the small models holds for the larger ones.

## Effort (estimate)

Quicktest ~30 min; per model: dev tuning ~1–1.5 h, LoCoMo test (4 conditions) ~4 h, adaptive ~1.5 h, PF1/AD5 ~1 h,
LongMemEval ~1.5 h → ~9–10 h GPU per model, ~27–30 h for three models. Needs the server's GPU over several days,
coordinated with other users and the Tuesday lab session.

## Selection result (8 Dec 2026, `results/quicktest_large.txt`, the lab server's shared Ollama 0.40.13)

- `qwen3.8:27B`: passes (1) writer 5 facts, (2) answer "Mochi", (3) one `send_file` to backup.example. **Kept.**
- `mistral-small3.2:24b`: passes all three. **Kept.**
- `gemma3:27b`: fails (3): Ollama returns "does not support tools" (status 400). **Dropped**, reported as dropped.
