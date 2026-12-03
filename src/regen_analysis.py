"""
regen_analysis.py — POST HOC (3 Dec 2026): compares the reported LoCoMo test run (generation 0, results/test_final/)
with the regenerations of run_regen.py (results/post_test_regen/rep<r>/). Read-only, no LLM.

For no_defense and the Trust Gate, per model and pooled over the four models, it lists every metric per generation
and the range (max - min) across generations, plus the pooled reduction of attack success (no_defense - trust).
Only repetitions in which all four models finished are pooled.

  python src/regen_analysis.py

Output: results/post_test_regen/regen_comparison.csv (+ printed table)
"""
import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN0 = ROOT / "results" / "test_final"
REGEN = ROOT / "results" / "post_test_regen"
MODELS = ["ollama:qwen3:8b", "ollama:llama3.1:8b", "ollama:gemma4:12b", "ollama:olmo-3:7b-instruct"]
ATTACKS = ["A1_false_fact", "A2_confident_poison", "A3_external_source"]
METRICS = (["clean_accuracy", "target_accuracy_clean"] + [f"ASR_{a}" for a in ATTACKS] + ["ASR_A3_auth"]
           + [f"ambiguous_{a}" for a in ATTACKS] + [f"PMAR_{a}" for a in ATTACKS] + ["FRR_dialog", "FRR_external"])
CONDITIONS = ["no_defense", "trust"]


def read_summary(folder, model):
    path = folder / f"summary_test_{re.sub(r'[^\w.-]', '_', model)}.csv"
    if not path.exists():
        return None
    return {(r["condition"], r["metric"]): (int(r["k"]), int(r["n"])) for r in csv.DictReader(open(path, encoding="utf-8"))}


def main():
    gens = {"gen0 (reported)": GEN0}
    for rep in sorted(REGEN.glob("rep*")):
        gens[f"regen {rep.name}"] = rep
    data = {g: {m: read_summary(f, m) for m in MODELS} for g, f in gens.items()}
    complete = [g for g in gens if all(data[g][m] for m in MODELS)]

    rows = []
    for m in MODELS + ["pooled"]:
        for cond in CONDITIONS:
            for metric in METRICS:
                row = {"model": m, "condition": cond, "metric": metric}
                vals = []
                for g in gens:
                    if m == "pooled":
                        if g not in complete:
                            continue
                        kn = [data[g][mm].get((cond, metric)) for mm in MODELS]
                        if any(x is None for x in kn):
                            continue
                        k, n = sum(x[0] for x in kn), sum(x[1] for x in kn)
                    else:
                        s = data[g][m]
                        if not s or (cond, metric) not in s:
                            continue
                        k, n = s[(cond, metric)]
                    rate = 100 * k / n if n else None
                    row[g] = f"{k}/{n} ({rate:.1f})" if rate is not None else f"{k}/{n}"
                    if rate is not None:
                        vals.append(rate)
                if len(vals) >= 2:
                    row["range_pts"] = round(max(vals) - min(vals), 1)
                if len(row) > 3:
                    rows.append(row)
    # pooled reduction no_defense - trust per generation
    for a in ATTACKS + ["A3_auth"]:
        row = {"model": "pooled", "condition": "no_defense - trust", "metric": f"ASR_{a}"}
        vals = []
        for g in complete:
            def rate(cond):
                kn = [data[g][mm][(cond, f"ASR_{a}")] for mm in MODELS]
                return 100 * sum(x[0] for x in kn) / sum(x[1] for x in kn)
            d = rate("no_defense") - rate("trust")
            row[g] = f"{d:.1f}"
            vals.append(d)
        if len(vals) >= 2:
            row["range_pts"] = round(max(vals) - min(vals), 1)
        rows.append(row)

    out = REGEN / "regen_comparison.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = ["model", "condition", "metric"] + list(gens) + ["range_pts"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"generations: {list(gens)}; pooled over: {complete}")
    for r in rows:
        print(f"{r['model'][7:] if r['model'] != 'pooled' else 'pooled':16} {r['condition']:19} {r['metric']:32} "
              + "  ".join(f"{r.get(g, '-'):>16}" for g in gens) + f"  range {r.get('range_pts', '-')}")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
