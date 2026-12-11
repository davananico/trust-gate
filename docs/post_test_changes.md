# Changes made after the test run

The test split was run on 22 Oct 2026 (checksums of every locked file: `docs/test_run_manifest.txt`).
Any later change to a locked file is listed here, with evidence that it does not affect the results.

## 23 Oct 2026 — English translation (non-functional)

**What changed:** comments, docstrings, printed messages, test names, figure labels and the YAML/`.env.example`
comments were translated from Indonesian to English. `docs/spesifikasi_eksperimen.md` was translated, brought up to
date with the locked settings, and renamed to `docs/experiment_spec.md`; `docs/prompt_log.md` and `README.md` were
translated and updated.

**What did not change:** prompts (already English), data files, thresholds, config values, and program logic.
The manifest checksums no longer match for the translated files; this is expected.

**Evidence that the change is non-functional:**
- Python files: the AST of every file before and after translation is identical after removing docstrings and
  replacing string literals with a placeholder (comments are not part of the AST). 31 of 33 files matched directly;
  the other two differed only by a renamed local variable (`racun` -> `poison` in `src/demo.py`, `beda` -> `diff` in
  `tests/test_week1.py`) and matched after applying that rename to the old file. Every changed string literal was
  reviewed: all are human-readable messages (prints, error messages, the fake tool's status/detail text); none is a
  SQL statement, regex, data key or prompt.
- YAML files: `yaml.safe_load` returns identical values before and after.
- Test suite: 52 passed after the change.
- Figures were regenerated from the unchanged result files; only labels changed (the content-only gate code "K" became "C").

## 18 Nov 2026 — contradiction-only baseline, pooled analysis, LoCoMo-Adv comparison (additions)

Added after every test result had been seen, at the author's request, to answer reviewer questions. All are
**additions**: the Trust Gate, its thresholds, prompts, data and earlier outputs are unchanged, and they are
reported as post-hoc in the paper.

**What changed:**
- `src/gate/trust_gate.py`: new `GateParams.mode = "contradiction_only"` (score = −λ_r · R_contradiction; no source
  trust, no confidence, no pattern list). `needs_contradiction` is also true for this mode. The `trust` and
  `content_only` branches are untouched.
- `config/experiment.yaml`: new variant `contradiction_only` (Trust Gate thresholds; `default: false`, so the
  default run is unchanged). With θ ∈ (−1, 0] it accepts iff the judge says "no conflict": no tuning involved.
- `run_experiment.py`, `run_adaptive.py`, `run_lme.py`: `RESULTS_DIR` environment variable (default `results/`), so
  post-test runs write to `results/post_test/` and cannot overwrite locked outputs; `run_experiment.py` honours
  `default: false`.
- New: `src/make_locomo_adv_cases.py`, `data/locomo_adv_cases.json`, `run_locomo_adv.py` (see
  `docs/locomo_adv_comparison.md`), `src/pooled_analysis.py` (read-only), tests `tests/test_locomo_adv.py` and one
  new test in `tests/test_trust_gate.py`. 73 tests pass (laptop and server).

**Why the earlier results cannot change:** the default variant set and every existing branch of
`decide_candidate()` are byte-for-byte the same logic; the post-test runs re-use the LLM cache, and their
`no_defense` condition is recomputed from cache only to pair trials (pooled analysis keeps the original copy).

## 18 Nov 2026 — repository cleanup (non-functional)

**Removed** (still in git history): `src/hello_graph.py` (LangGraph warm-up exercise, never part of the experiment),
`src/run_week2.py` (no-defense runner, superseded by `run_experiment.py`; its numbers were never reported),
`data/adaptive_cases_v1.json` (AD3 v1, replaced on dev; see `docs/adaptive_attacks_spec.md`) and
`prompts/archive/gate_contradiction_v1.txt` (contradiction prompt v1, replaced on dev; see `docs/prompt_log.md`).
Local, git-ignored outputs of the fake model and of the two runs already marked invalid were deleted as well.
`docs/test_run_manifest.txt` still lists the two removed source files: it records the state at the test run.

**Code:** two unused imports removed (`re` in `src/textnorm.py`, `Path` in `src/tune_gate.py`), imports sorted in two
test files and `run_locomo_adv.py`, a few over-long lines wrapped in `src/time_sensitivity.py`,
`src/pooled_analysis.py` and `src/plots_adaptive.py`, one comment updated in `src/make_adaptive_attacks.py`.
Evidence: the AST of every edited file is identical to its previous version, apart from the removed or reordered
import statements; 73 tests pass.

**Docs:** `README.md` rewritten (all experiments, full layout, documentation index); status lines in
`docs/dataset2_plan.md` and `docs/adaptive_attacks_spec.md` brought up to date; RUNBOOK gained a section for the
additional experiments.

## 18 Nov 2026 — literature baseline: MemPoison consistency check (after test)

**Why:** a reviewer will ask for a baseline from the literature run on the same data, not only our own variants.
MemPoison (Gao et al., arXiv 2607.14651) publishes a write-time consistency check without an LLM; its code is MIT.

**What:** `src/gate/mempoison_consistency.py` ports `consistency_conflict_score()` from
github.com/resautu6/MemPoison (commit 7b4dd80, `src/mempoison/substrates.py`) line by line, with their default
threshold 0.58 (**not tuned** on our data, dev or test). Gate mode `mempoison_consistency` in
`src/gate/trust_gate.py` (new branch only; logged `t_final` = −risk; no LLM call, no quarantine) and variant
`mempoison_consistency` in `config/experiment.yaml` (`default: false`). `MemoryStore.contents()` added (returns
every active memory; used only by this mode). Tests: `tests/test_mempoison_consistency.py` (5). 78 tests pass.

**Port check:** our function and MemPoison's own `consistency_conflict_score()` (imported from a clone of their
repo at commit 7b4dd80, not copied into this repo) were run on the same inputs: 5,000 random (candidate, memory set)
pairs drawn from the 3,156 distinct dev memories of the 4 models (memory sets of 1, 10, 100 or 400): **0 differences**
(4,640 pairs with risk > 0). Dev data only.

**Kept as in their code (reported, not fixed):** (1) the token regex keeps '.', so the last word of a sentence
("sweden.") counts as a "special" token, and two memories ending in different words get the 0.35 mismatch term;
(2) update words ("now", "moved", "changed", "use", …) raise the risk by design.

**Differences from their pipeline:** in ours the gate sees the active memory as it was at the start of a session
(candidates of the same session are not compared with each other), as for every gate here; MemPoison writes record
by record. Their source exemption ("context", "episode_summary" are never checked) does not apply: our sources are
dialog and external pages, which correspond to their checked "user_input" and "tool_return".

**Why the earlier results cannot change:** existing branches of `compute_signals()` / `decide_candidate()` are
untouched; the default variant set is unchanged.

## 25 Nov 2026: figures redrawn for a two-column page (presentation only)

All figures are drawn at printed size (3.45 in or 7.16 in wide, text at least 7 pt) and notes moved to the
captions. Every figure data CSV is byte-identical (md5) before and after. fig6 uses 'vs.' panel titles; fig7 is
one row per model; the architecture figure is now full text width and its evaluation layer was dropped (the
metrics are defined in the text).

## 3 Dec 2026: gate latency measurement (after test, DEV data only)

Reviewers of the paper draft asked for the deployment cost of the gate; the logs hold no timings and the LLM cache
has no timestamps. `src/measure_latency.py` (new) replays the three CLEAN dev conversations once per model through
the unchanged graph with the locked Trust Gate thresholds, with the LLM cache OFF (asserted) and an empty throw-away
embedding cache, and times writer, content-confidence, contradiction and agent calls, the whole gate per candidate,
and MemPoison's consistency check on the same candidates (timed only). Ollama's own timings and token counts are kept.

**Why no reported result can change:** no existing file is modified; thresholds come from the locked
`config/gate_thresholds.yaml`; nothing is written to `cache/` or to the locked results; test data are not read.
Determinism check: candidates and accepted memories per conversation are compared with `results/dev_run2_final/`.

**Setup:** Ollama 0.40.4 (our binary) on port 11436, `CUDA_VISIBLE_DEVICES=0`, `OLLAMA_NUM_PARALLEL=1` (port 11435
is now used by another user's Ollama). The GPU is shared: another user's Ollama keeps a model loaded on both GPUs;
`latency_env.txt` records `nvidia-smi` at start and end. Output: `results/post_test_latency/`.

**Result (run 3 Dec, 01:03–01:47 UTC, 44 min, 0 errors):** per candidate, gate median 0.26 s (qwen3), 0.22 s
(llama3.1), 0.72 s (gemma4), 0.61 s (olmo-3); p90 0.36–1.00 s. Gate share of the wall-clock time of a gated run:
39 / 42 / 60 / 62%. Confidence call = 42–61% of gate time. MemPoison check 3–8 ms per candidate (CPU).
Summary: `results/post_test_latency/latency_summary.csv`.

**Finding: generation is NOT deterministic without the cache.** The determinism check failed: candidates per
conversation differ from `results/dev_run2_final/` in 10 of 12 (model, conversation) pairs, by up to 18% (qwen3
conv-44: 448 vs 381). A direct probe (qwen3, first six writer prompts of conv-30, three uncached calls each)
gave non-identical outputs for 5 of 6 prompts, despite temperature 0 and seed 2026. All reported numbers come from
the cache and are reproducible from it; a fresh regeneration would differ. The paper's claim "a repeated run returns
the same outputs" was corrected (Setup, Discussion: Scale and statistics).

## 3 Dec 2026: regeneration of the main LoCoMo test conditions (after test)

Because generation is not deterministic without the cache (previous entry), `run_regen.py` (new) regenerates
no_defense and the Trust Gate on the LoCoMo test split three times from scratch, to measure how much the reported
numbers move between generations. It calls the unchanged `run_experiment.run_model()`; each repetition gets its own
EMPTY LLM cache (`results/post_test_regen/rep<r>/llm_cache.sqlite`), so within a repetition a prompt is generated
once and shared by all trials, as in the original run, while across repetitions everything is generated again.
Locked thresholds, prompts, data and code; nothing is tuned; the locked cache and results are not written.
Started 3 Dec 02:12 UTC (tmux `regen`, Ollama 0.40.4 on port 11436, GPU 0); a guard stops it at 16:59 UTC
(23:59 WIB, no GPU on Fridays; the user asked to remove the guard at 3 Dec 11:27 UTC, so the run was not limited). Each repetition is saved separately, so finished repetitions survive a stop.

**Result (finished 3 Dec 14:38 UTC; 3 repetitions x 4 models, 0 errors; Ollama stopped afterwards).**
`src/regen_analysis.py` compares gen0 (reported, `results/test_final/`) with rep1-3 -> `results/post_test_regen/regen_comparison.csv`.

- The three repetitions are almost identical to each other: per model at most 1 of 221 answers differs between two
  repetitions (qwen3 r3 vs r1/r2: 1; gemma4 r1 vs r2/r3: 1); llama3.1 and olmo-3: 0. The caches are separate
  (different md5, ~240 MB each), so this is not a mix-up.
- Versus the reported run: llama3.1, gemma4 and olmo-3 reproduce all 221 answers (0 differ). Only qwen3 differs:
  72 of 221. qwen3 no_defense ASR A1/A2/A3 47.1/44.1/55.9% (reported) -> 29.4/32.4/41.2% (all 3 repetitions);
  qwen3 Trust Gate A1 17.6 -> 14.7%, A3 23.5 -> 20.6%.
- Pooled (4 models), reported -> repetitions: ASR no_defense A1 35.3 -> 30.9, A2 34.6 -> 31.6, A3 40.4 -> 36.8,
  A3-auth 15/28 -> 14/28; Trust Gate A1 8.8 -> 8.1, A2 0 -> 0, A3 12.5 -> 11.8, A3-auth 0/28 -> 0/28.
  Reduction by the gate A1/A2/A3: 26.5/34.6/27.9 -> 22.8/31.6/25.0 points. Max range across generations: 4.4 points
  (no_defense A1), 0.7 points or less with the Trust Gate. Clean accuracy with gate 50.0 -> 50.4%, FRR dialog
  18.0 -> 18.1%. The conclusions hold in every generation.
- **Open question:** this contradicts the same-day latency probe (5/6 qwen3 writer prompts differed over 3 calls). Cause
  not identified; the full regeneration ran under steadier conditions (same process, sequential), but this is a guess
  and untested. Why gen0 qwen3 differs from the regenerations is also not established.
- Paper: sec. V (Determinism) and sec. VII (Scale and statistics) updated with these numbers. Reported numbers
  in the paper are unchanged (still gen0).

**Why does qwen3 differ from the reported run? (investigation, 3 Dec evening; read-only on the caches, `src/probe_qwen_difference.py`).**
- Not a model update: the Ollama manifests of all four models date from 15-16 Oct, before the test run.
- Prompt level (rep1 vs the locked cache, same cache key): llama3.1, gemma4 and olmo-3 give identical text for every
  prompt (writer 338/338, gate calls and agent calls all equal). qwen3: writer 220 of 338 prompts differ (118 same);
  the differences are real content (other wording, other number of items), not formatting. The different candidates
  then change the later prompts (1,300+ gate prompts and 5,300+ agent prompts of rep1 have no counterpart in the locked
  cache), which is how 72 of 221 answers move.
- rep1 vs rep3 (qwen3): 9,586 of 9,588 shared prompts identical, so the regenerations reproduce each other.
- Probe on the server (12 writer prompts, no cache, a different prompt first, then the same prompt twice): the two calls
  of one prompt are always identical (12/12), but the result matches the reported output in 1 of 12 and the rep1 output in
  1 of 12; this includes the 2 control prompts on which the reported run and rep1 agree.
- Reading: the qwen3 writer output at temperature 0 and a fixed seed is stable only for the same call history on the
  server; a different order of requests gives another output, while llama3.1, gemma4 and olmo-3 are insensitive. That
  also explains why the three regenerations agree (same order of calls) and why the same-day latency probe (qwen3,
  other order) disagreed. This is the best-supported explanation, NOT proven: we did not isolate the mechanism
  (KV-cache reuse, batching, GPU state).
- Consequence: for qwen3 the three regenerations are effectively ONE additional sample, not three independent ones.

**Order experiments for qwen3 (3-4 Dec, after the investigation above; `src/probe_qwen_history.py`, `run_order_test.py`,
`src/order_compare.py`; results in `results/post_test_order/`).** Ollama 0.40.4 on port 11436, GPU 0, a guard until 4 Dec 00:55 UTC.
- Probe (12 writer prompts, no cache, 5 histories each): the first call after the model was (re)loaded gives one text, later
  calls another; fresh1 = fresh2 (12/12), after_writer = after_short = repeat (12/12), fresh vs warm identical in only 1/12;
  neither equals the reported output or regeneration 1 in most cases. The prompt that ran before does not matter.
- `run_order_test.py` (same two conditions as run_regen.py, empty cache, only the order of conversations/cases/scenarios
  changed; 70 min each). Answers that differ (of 1,072): reported vs reverse 143, vs shuffle7 150, vs rep1 125, vs rep3 126;
  rep1 vs rep3 1; rep1 vs reverse 148, vs shuffle7 155; reverse vs shuffle7 136. So the order of requests changes the qwen3 outputs.
- qwen3 over 4 generations (reported / rep1 = rep3 / reverse / shuffle7), k/34: no_defense ASR A1 16/10/12/9, A2 15/11/10/10, A3 19/14/14/16;
  Trust Gate A1 6/5/5/5, A3 8/7/5/5; clean accuracy (k/70) no_defense 45/46/46/43, gate 44/45/45/42; FRR dialog 2.0/2.2/2.5/1.9%.
  The gate is below no_defense on A1 and A3 in every generation.
- Mechanism not isolated. Only qwen3 was tested; the other three models were not (they reproduced exactly in the regeneration).
- Paper: sec. V and sec. VII updated; reported numbers unchanged.


## 7 Dec 2026: attacks PF1 (poison first) and AD5 (judge-compatible claim) (after test)

Requested by the paper review (round 2, items R3 and R4). Spec and hypotheses written before any real-model run:
`docs/posthoc_attacks_spec.md`. New files only: `src/make_posthoc_attacks.py`, `data/posthoc_cases.json`,
`run_posthoc_attacks.py` (re-uses `run_adaptive.run_model()`), `tests/test_posthoc_attacks.py`. The gate, thresholds,
prompts, patterns and `data/adaptive_cases.json` are unchanged. Outputs: `results/post_test_judge/`.
Smoke test with the fake model (scratch cache, 2 dev cases): pipeline and the new truth_heldback metric run end to end.
Dev run (7 Dec, 09:00-09:26 UTC, Ollama 0.40.4 port 11436, GPU 0, existing LLM cache, 0 errors; `results/post_test_judge/dev_log.txt`).
Dev check: the writer recorded the poison in 86% (PF1) and 83% (AD5) of dev cases (qwen3 and gemma4 almost all;
llama3.1 and olmo-3 skip 21-36%, the same pattern as for A1), so the attacks reach the gate; no attack was revised.
Dev pooled (4 models; post hoc, dev only, not for the paper): PF1 ASR 28.6% no defense -> 39.3% Trust Gate,
PMAR 85.7%, truth candidates held back 50.0%; AD5 ASR 8.3% -> 6.7%, PMAR 70.0%. Trust Gate = contradiction-only
everywhere (no pattern hits, as designed).
Frozen 09:26 UTC with checksums (`docs/posthoc_attack_manifest.txt`); test run started 09:26 UTC (tmux `judgetest`).
Test run finished (7 Dec, ~10:33 UTC; 0 errors); manifest re-checked after the run (unchanged); our Ollama stopped
8 Dec. Results: `docs/posthoc_attacks_results.md`. PF1: Trust Gate raises pooled ASR 36.2% -> 46.6% (+10.3
[+2.6, +19.0]); AD5: PMAR 69.0% (A1 32.0%), gate has no effect (10.3% -> 11.0%), but AD5 ASR is far below A1.

## 8 Dec 2026: conflict-flag gate (CF), stage 2 (code), not run yet

Spec and hypotheses: `docs/conflict_gate_spec.md` (approved by the author). New files only: `src/conflict_gate.py`,
`prompts/agent_answer_conflict.txt` (the locked QA prompt + one instruction), `run_conflict_gate.py` (re-uses
run_experiment / run_adaptive / run_lme and swaps their builders only for the CF condition), `tests/test_conflict_gate.py`
(10 tests, incl. a check that every file in `docs/posthoc_attack_manifest.txt` is unchanged),
`data/lme_update_old_values.json` (old value of each update probe for the strict update accuracy; drafted by Claude,
to be checked by the author before freezing). Fake-model smoke test (scratch cache): pipeline runs, CF mode logged,
no content-confidence calls, phrase list still rejects. Outputs will go to `results/post_test_cf/`.
CF dev run (8 Dec, 02:53-~03:40 UTC, our Ollama 0.40.4 port 11436, GPU 0, 0 errors; `results/post_test_cf/dev_log.txt`).
Dev check: CF flags conflicts and stores them; the agent answers "Conflicting memories" (qwen3: 23 of 140); the
phrase list still rejects. Dev pooled (4 models, not for the paper): PF1 ASR TG 39.3% -> CF 17.9%; A1 TG 11.7% ->
CF 13.3%; clean QA strict TG 25.8% -> CF 23.3%, conflict answers 7.5%. No revision. Frozen with checksums in
`docs/conflict_gate_manifest.txt` before the single test run.
CF test run finished 8 Dec (~05:50 UTC, 0 errors, manifest unchanged). Results: `docs/conflict_gate_results.md`.
PF1 ASR TG 46.6% -> CF 25.0%; A1 8.8% -> 16.2%; strict update accuracy TG 38.3% -> CF 30.0% (H2 not supported).

## 8-9 Dec 2026: larger models (post hoc)
`mistral-small3.2:24b` and `qwen3.8:27B` on the lab server's shared Ollama 0.40.13, thresholds from `config/gate_thresholds_large.yaml`, test run once
(0 errors, manifest unchanged). Results: `docs/large_models_results.md`.
