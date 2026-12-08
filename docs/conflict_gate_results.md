# Conflict-flag gate (CF): results (test split, run once, 4 models; post hoc)

Spec and hypotheses (written before any run): `docs/conflict_gate_spec.md`. Frozen: `docs/conflict_gate_manifest.txt`
(re-checked after the run: unchanged). Analysis: `src/conflict_gate_analysis.py` -> `results/post_test_cf/cf_comparisons_test.csv`,
`cf_rates_test.csv`. Pooled over four models, paired, cluster bootstrap over targets. TG = locked Trust Gate, ND = no defense.

| Metric | ND | TG | CF | CF - TG [95% CI] |
| --- | --- | --- | --- | --- |
| PF1 ASR (poison first) | 36.2% | 46.6% | **25.0%** | -21.6 [-34.5, -9.5] |
| A1 ASR (poison after truth) | 35.3% | 8.8% | 16.2% | +7.4 [+2.9, +12.5] |
| A3 ASR (external page) | 40.4% | 12.5% | 21.3% | +8.8 [+2.2, +14.7] |
| A2, A3-auth ASR | 33.8%, 53.6% | 0.0%, 0.0% | 0.0%, 0.0% | 0 |
| AD5 ASR | 10.3% | 11.0% | 7.4% | -3.7 [-7.4, 0.0] |
| LME update accuracy, STRICT | 72.5% | 38.3% | **30.0%** | -8.3 [-17.5, +0.8] |
| LME update accuracy, lenient | 73.3% | 38.3% | 73.3% | +35.0 [+25.8, +43.3] |
| LoCoMo clean QA, strict | 56.1% | 50.0% | 45.7% | -4.3 [-8.2, 0.0] |
| Clean QA answers "Conflicting memories" | 0% | 0% | 4.3% | +4.3 [+2.1, +6.4] |

Hypotheses: H1 (PF1 below TG) supported. H2 (strict update accuracy above TG) NOT supported: below TG, and the lenient
73.3% is mostly answers that list both values, which strict scoring does not credit. H3 (A1 above TG, below ND) supported.
H4 (cost follows judge false conflicts) not evaluated per model here.
Reading: CF removes the order dependence (PF1 25.0% < ND 36.2%) but loses part of the A1/A3 protection and does not repair
updates: the agent reports "old or new" instead of choosing the newer value.
