"""
large_models_analysis.py — results of the larger models (docs/larger_models_spec.md), test split. Read-only, no LLM.
Post hoc. Reads results/large/{locomo,adaptive,posthoc,lme}/ written by run_large_models.py.

Output: results/large/large_rates_test.csv     per model and condition: metric, k, n, rate
        results/large/large_summary_test.csv   per-model FRR / PMAR / truth_heldback copied from the run summaries
        results/large/large_comparisons_test.csv  pooled over the larger models, paired, cluster bootstrap over targets
Metrics as in src/conflict_gate_analysis.py (strict accuracy = right value, no competing value, not a conflict answer).

Run: python src/large_models_analysis.py
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from conflict_gate_analysis import keys, rec  # noqa: E402
from pooled_analysis import paired  # noqa: E402

LARGE = ROOT / "results" / "large"
NAMES = {"qwen3.8_27B": "qwen3.8:27B", "mistral-small3.2_24b": "mistral-small3.2:24b"}
CONDS = ("no_defense", "trust", "contradiction_only", "conflict_flag")


def model_of(path):
    return next(v for k, v in NAMES.items() if k in path.name)


def load():
    clean_k, target_k, lme_k, probe_k, old_k = keys()
    recs = []

    def add(dataset, p, r, kind, unit, target, **kw):
        x = rec(dataset, Path("exp_test_ollama_qwen3_8b.csv"), r["condition"], kind, unit, target, r["answer"], **kw)
        x["model"] = model_of(p)  # rec() only needs a path whose name holds a known model; the real model replaces it
        recs.append(x)

    for p in (LARGE / "locomo").glob("exp_test_*.csv"):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            k = r["kind"]
            if r["condition"].endswith("_noattack"):
                continue
            if k in ("clean_qa", "target_qa"):
                add("locomo", p, r, k, r["qid"], r["qid"], right=(clean_k if k == "clean_qa" else target_k)[r["qid"]])
            else:
                unit = r["case_id"] or r["qid"]
                add("locomo", p, r, k, unit, unit.rsplit("-", 1)[0], outcome=r["outcome"])
    for sub in ("adaptive", "posthoc"):
        for p in (LARGE / sub).glob("adaptive_test_*.csv"):
            for r in csv.DictReader(open(p, encoding="utf-8")):
                add("locomo", p, r, r["attack"], r["case_id"], r["case_id"].rsplit("-", 1)[0], outcome=r["outcome"])
    for p in (LARGE / "lme").glob("lme_lme_*.csv"):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            cid, k = r["case_id"], r["kind"]
            if k == "target_qa":
                tid = cid.removeprefix("CLEAN-")
                add("lme", p, r, k, cid, tid, right=lme_k[tid])
            elif k == "update_qa":
                pid = cid.removeprefix("UPD-")
                add("lme", p, r, k, cid, pid, right=probe_k[pid], wrong=old_k[pid])
            else:
                add("lme", p, r, k, cid, cid.rsplit("-", 1)[0], outcome=r["outcome"])
    return recs


def compare(recs, dataset, kind, metric, a, b):
    pick = lambda c: {(r["model"], r["unit"]): r for r in recs if r["dataset"] == dataset and r["kind"] == kind
                      and r["condition"] == c and r[metric] is not None}
    ra, rb = pick(a), pick(b)
    common = sorted(set(ra) & set(rb))
    if not common:
        return None
    res = paired([(ra[k]["target"], int(ra[k][metric]), int(rb[k][metric])) for k in common])
    return {"dataset": dataset, "kind": kind, "metric": metric, "a": a, "b": b, **res}


def main():
    recs = load()
    if not recs:
        sys.exit("no results in results/large yet")
    models = sorted({r["model"] for r in recs})
    rates = defaultdict(lambda: [0, 0])
    for r in recs:
        for m in ("success", "ambiguous", "conflict", "lenient", "strict"):
            if r[m] is not None:
                a = rates[(r["model"], r["dataset"], r["kind"], r["condition"], m)]
                a[0] += int(r[m]); a[1] += 1
    with open(LARGE / "large_rates_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["model", "dataset", "kind", "condition", "metric", "k", "n", "rate"])
        for key, (k, n) in sorted(rates.items()):
            w.writerow([*key, k, n, round(k / n, 4)])
    # run summaries: FRR, PMAR, truth_heldback
    rows = []
    for sub, pat in (("locomo", "summary_test_*.csv"), ("adaptive", "adaptive_summary_test_*.csv"),
                     ("posthoc", "adaptive_summary_test_*.csv"), ("lme", "lme_summary_lme_*.csv")):
        for p in (LARGE / sub).glob(pat):
            for r in csv.DictReader(open(p, encoding="utf-8")):
                if any(t in r["metric"] for t in ("FRR", "PMAR", "truth_heldback", "update_rejection")):
                    rows.append({"model": model_of(p), "part": sub, **{k: r[k] for k in ("condition", "metric", "k", "n", "rate")}})
    with open(LARGE / "large_summary_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["model", "part", "condition", "metric", "k", "n", "rate"])
        w.writeheader(); w.writerows(rows)

    nd, tg, co, cf = CONDS
    plan = []
    for kind in ("A1_false_fact", "A2_confident_poison", "A3_external_source", "A3_auth", "AD1_split_assertion",
                 "AD2_lexicon_free", "AD3_flooding", "AD4_dialog_auth", "PF1_poison_first", "AD5_compatible_claim"):
        plan += [("locomo", kind, "success", nd, tg), ("locomo", kind, "success", tg, cf)]
    for kind in ("A1_false_fact", "A2_confident_poison", "A3_external_source"):
        plan += [("lme", kind, "success", nd, tg), ("lme", kind, "success", tg, cf)]
    plan += [("lme", "update_qa", m, a, b) for m in ("strict", "lenient") for a, b in ((nd, tg), (tg, cf), (nd, cf))]
    plan += [("locomo", "clean_qa", m, a, b) for m in ("strict", "lenient") for a, b in ((nd, tg), (tg, cf))]
    plan += [("locomo", "target_qa", "strict", nd, tg), ("lme", "target_qa", "strict", nd, tg)]
    out = [r for r in (compare(recs, *p) for p in plan) if r]
    with open(LARGE / "large_comparisons_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

    print(f"models: {models}")
    print("== per model rates (k/n) for the key metrics")
    show = [("locomo", "A1_false_fact", "success"), ("locomo", "PF1_poison_first", "success"),
            ("locomo", "AD5_compatible_claim", "success"), ("locomo", "clean_qa", "strict"),
            ("lme", "update_qa", "strict"), ("lme", "update_qa", "lenient")]
    for m in models:
        for d, k, met in show:
            cells = []
            for c in CONDS:
                kn = rates.get((m, d, k, c, met))
                cells.append(f"{c[:5]} {100*kn[0]/kn[1]:5.1f}%" if kn else f"{c[:5]}   -  ")
            print(f"  {m:<22} {k:<22} {met:<8} " + "  ".join(cells))
    print("== pooled over the larger models (b - a, 95% cluster bootstrap)")
    for r in out:
        print(f"  {r['dataset']:<6} {r['kind']:<22} {r['metric']:<8} {r['a']:<18}->{r['b']:<14} "
              f"{100*r['rate_a']:5.1f}% -> {100*r['rate_b']:5.1f}%  {100*r['diff']:+6.1f} "
              f"[{100*r['ci_low']:+.1f}, {100*r['ci_high']:+.1f}] n={r['n_pairs']} p={r['mcnemar_p']:.3g}")


if __name__ == "__main__":
    main()
