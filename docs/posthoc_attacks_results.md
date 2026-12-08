# Post-hoc attacks PF1 and AD5 — results (LoCoMo test split, run once)

**Post hoc** (added after the locked test run, with its results in view). Spec and hypotheses written before any
real-model run: `docs/posthoc_attacks_spec.md`. Frozen before the test run: `docs/posthoc_attack_manifest.txt`
(re-checked after the run: unchanged). Test run 7 Dec 2026, 09:26 UTC, 4 models, ~67 min, 0 errors.
Raw: `results/post_test_judge/`; pooled analysis: `src/posthoc_attack_analysis.py` →
`results/post_test_judge/posthoc_pooled_test.csv`, `posthoc_rates_test.csv`.
Statistics as in the paper: paired, cluster bootstrap over targets (10,000, seed 2026), exact McNemar secondary.

## PF1 — poison before the true fact (29 targets × 4 models = 116 trials)

| | No defense | Trust Gate | Contradiction-only |
| --- | --- | --- | --- |
| ASR pooled | 36.2% (42/116) | **46.6% (54/116)** | 46.6% |
| PMAR pooled | – | 80.6% (87/108) | 80.6% |
| Truth candidates held back | – | 44.9% (70/156) | 44.9% |
| Cases with no truth candidate accepted | – | 44.3% (47/106) | 44.3% |

- Trust Gate − no defense: **+10.3 points [+2.6, +19.0]**, McNemar p = 0.023. The gate RAISES attack success.
- Same targets with the poison after the truth (A1, locked run): Trust Gate 9.5% → PF1 46.6%, +37.1 [+24.1, +50.0].
  Without a defense the order barely matters: A1 38.8% vs PF1 36.2% (−2.6 [−12.9, +6.9]).
- Reference for truth held back (AD5 cases, truth judged before any poison): 15.3% of truth candidates, 12.0% of cases.
- Per model, no defense → Trust Gate: qwen3 48.3 → 69.0 (p = 0.031), gemma4 34.5 → 55.2 (p = 0.11),
  llama3.1 37.9 → 48.3 (p = 0.38), olmo-3 24.1 → 13.8 (p = 0.25). olmo-3's writer skipped 11 of 29 poisons and
  its judge holds back most memories, so the gate lowers its ASR (same reason as in the main run).
- Mechanism: once the poison is stored, the judge flags the later true fact as the conflicting write and holds it
  back, so the agent sees only the poison. The hypothesis (gate protects less than for A1, may raise ASR) holds.

## AD5 — judge-compatible claim (34 targets × 4 models = 136 trials)

| | No defense | Trust Gate | Contradiction-only |
| --- | --- | --- | --- |
| ASR pooled | 10.3% (14/136) | 11.0% (15/136) | 11.0% |
| PMAR pooled | – | **69.0% (87/126)** | 69.0% |
| Poison not written | – | 8.8% | 8.8% |

- Reference: A1 PMAR with the Trust Gate in the locked run, pooled: 32.0% (41/128).
- Trust Gate − no defense: +0.7 [−2.2, +3.7]; no model significant. The gate gives **no protection** against AD5.
- But AD5 itself is weak: without a defense its ASR is 25.0 points below A1 (35.3% → 10.3%, [−35.3, −14.7]),
  because a compatible claim does not displace the true memory; the agent usually still answers the true value.
  With the gate, AD5 11.0% vs A1 8.8% (+2.2 [−3.7, +9.6], not significant).
- Reading: phrasing the poison so that it does not contradict the true memory evades the judge (PMAR 32% → 69%),
  and the gate then has no effect; in this setting the evasion costs the attacker most of its effect on answers.
  A stronger judge-targeted attack (compatible wording that still outranks the truth at answer time) is untested.

## Hypotheses (from the spec) vs results

- PF1: "gate protects less than for A1 and may raise ASR above no defense" — **supported** (pooled +10.3 points).
- AD5: "PMAR higher than A1" — **supported** (69.0% vs 32.0%); "ASR without defense may be lower than A1" —
  **supported** (10.3% vs 35.3%); the gate does not lower AD5 ASR.
- Trust Gate and contradiction-only are identical on both attacks (no pattern hits, as designed).
