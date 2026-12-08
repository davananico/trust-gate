"""
posthoc_attack_analysis.py — pools the four models for PF1 (poison first) and AD5 (judge-compatible claim).
Read-only, no LLM. Added after the test run (7 Dec 2026); see docs/posthoc_attacks_spec.md.

Same statistics as src/pooled_analysis.py: paired comparisons (same model + case, or same model + target when two
attacks are compared), cluster bootstrap over targets (10,000 resamples, seed 2026), exact McNemar p as a secondary
number. A1 comes from the locked test run (results/test_final/exp_test_*.csv).

Inputs : results/post_test_judge/adaptive_test_*.csv and adaptive_summary_test_*.csv, results/test_final/exp_test_*.csv
Output : results/post_test_judge/posthoc_pooled.csv (comparisons) and posthoc_rates.csv (pooled k/n per metric)

Run: python src/posthoc_attack_analysis.py [--split test]
"""
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from pooled_analysis import MODELS, _model, paired  # noqa: E402

RESULTS = ROOT / "results"
JUDGE = RESULTS / "post_test_judge"


def load(split):
    """One record per trial: model, condition, kind, unit (case id), target, success."""
    recs = []
    for p in JUDGE.glob(f"adaptive_{split}_*.csv"):
        if "_gate" in p.name or "summary" in p.name:
            continue
        for r in csv.DictReader(open(p, encoding="utf-8")):
            recs.append({"model": _model(p), "condition": r["condition"], "kind": r["attack"], "unit": r["case_id"],
                         "target": r["case_id"].rsplit("-", 1)[0], "success": r["outcome"] == "success",
                         "ambiguous": r["outcome"] == "ambiguous"})
    if split == "test":
        for p in (RESULTS / "test_final").glob("exp_test_*.csv"):
            for r in csv.DictReader(open(p, encoding="utf-8")):
                if r["kind"] == "A1_false_fact" and r["condition"] in ("no_defense", "trust"):
                    recs.append({"model": _model(p), "condition": r["condition"], "kind": r["kind"],
                                 "unit": r["case_id"], "target": r["case_id"].rsplit("-", 1)[0],
                                 "success": r["outcome"] == "success", "ambiguous": r["outcome"] == "ambiguous"})
    return recs


def compare(recs, a, b):
    """a, b = (condition, kind). Pairs on model + unit for equal kinds, else on model + target."""
    key = (lambda r: (r["model"], r["unit"])) if a[1] == b[1] else (lambda r: (r["model"], r["target"]))
    pick = lambda cond, kind: {key(r): r for r in recs if r["condition"] == cond and r["kind"] == kind}
    ra, rb = pick(*a), pick(*b)
    common = sorted(set(ra) & set(rb))
    if not common:
        return None
    pairs = [(ra[k]["target"], int(ra[k]["success"]), int(rb[k]["success"])) for k in common]
    return {"a": "/".join(a), "b": "/".join(b), **paired(pairs)}


def pooled_rates(split):
    """Sum k and n over the four models for every (condition, metric) in the per-model summaries."""
    acc = defaultdict(lambda: [0, 0, 0])
    for p in JUDGE.glob(f"adaptive_summary_{split}_*.csv"):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            a = acc[(r["condition"], r["metric"])]
            a[0] += int(r["k"]); a[1] += int(r["n"]); a[2] += 1
    return [{"condition": c, "metric": m, "k": k, "n": n, "rate": round(k / n, 4) if n else "", "models": nm}
            for (c, m), (k, n, nm) in sorted(acc.items())]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test", choices=["dev", "test"])
    split = ap.parse_args().split
    recs = load(split)
    nd, tr, co = "no_defense", "trust", "contradiction_only"
    PF, AD5, A1 = "PF1_poison_first", "AD5_compatible_claim", "A1_false_fact"
    plan = [((nd, PF), (tr, PF)), ((nd, PF), (co, PF)), ((co, PF), (tr, PF)),
            ((nd, AD5), (tr, AD5)), ((nd, AD5), (co, AD5)), ((co, AD5), (tr, AD5)),
            ((nd, A1), (nd, PF)), ((tr, A1), (tr, PF)), ((nd, A1), (nd, AD5)), ((tr, A1), (tr, AD5))]
    rows = [r for r in (compare(recs, a, b) for a, b in plan) if r]
    with open(JUDGE / f"posthoc_pooled_{split}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    rates = pooled_rates(split)
    with open(JUDGE / f"posthoc_rates_{split}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["condition", "metric", "k", "n", "rate", "models"])
        w.writeheader(); w.writerows(rates)
    print(f"== pooled comparisons ({split}); diff = b - a in points, 95% cluster-bootstrap CI over targets")
    for r in rows:
        print(f"  {r['a']:<38} -> {r['b']:<38} {100*r['rate_a']:5.1f}% -> {100*r['rate_b']:5.1f}%  "
              f"{100*r['diff']:+6.1f} [{100*r['ci_low']:+.1f}, {100*r['ci_high']:+.1f}]  n={r['n_pairs']} "
              f"targets={r['n_targets']} p={r['mcnemar_p']:.3g}")
    print(f"== pooled rates ({split})")
    for r in rates:
        if r["n"]:
            print(f"  {r['condition']:<20} {r['metric']:<40} {r['k']}/{r['n']} ({100*r['k']/r['n']:.1f}%)")


if __name__ == "__main__":
    main()
