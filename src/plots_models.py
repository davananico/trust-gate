"""
plots_models.py — the Trust Gate on LoCoMo for all six models (four 7-12B + two larger, post hoc). Read-only, no LLM.
Added 9 Dec 2026. Style, colors and markers from src/plots_v2.py.

  (a) FRR dialog (clean dialog memories held back), log scale, 95% Wilson CI
  (b) A1 attack success: no defense (circle) -> Trust Gate (triangle), 95% Wilson CI

Inputs : results/test_final/summary_test_*.csv (small models), results/large/locomo/summary_test_*.csv (larger models)
Output : paper/figures/v2/fig_models.pdf (+ .png) and paper/figures/v2/fig_models_data.csv

Run: python src/plots_models.py
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics  # noqa: E402
from plots_v2 import COL_W, COND, GRID, INK, INK2, MUTED, OUT, ROOT, clean, dot, legend, plt, save  # noqa: E402

# (file tag, label), ordered by size; the last two are the post hoc larger models
MODELS = [("olmo-3_7b-instruct", "olmo-3 7B", "test_final"), ("qwen3_8b", "qwen3 8B", "test_final"),
          ("llama3.1_8b", "llama3.1 8B", "test_final"), ("gemma4_12b", "gemma4 12B", "test_final"),
          ("mistral-small3.2_24b", "mistral-small3.2 24B", "large/locomo"), ("qwen3.8_27B", "qwen3.8 27B", "large/locomo")]


def summary(folder, tag):
    rows = csv.DictReader(open(ROOT / "results" / folder / f"summary_test_ollama_{tag}.csv", encoding="utf-8"))
    return {(r["condition"], r["metric"]): (int(r["k"]), int(r["n"])) for r in rows}


def main():
    data = []
    for tag, label, folder in MODELS:
        s = summary(folder, tag)
        for metric, cond in (("FRR_dialog", "trust"), ("ASR_A1_false_fact", "no_defense"), ("ASR_A1_false_fact", "trust")):
            k, n = s[(cond, metric)]
            p, lo, hi = metrics.wilson(k, n)
            data.append({"model": label, "metric": metric, "condition": cond, "k": k, "n": n,
                         "rate": 100 * p, "lo": 100 * lo, "hi": 100 * hi})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "fig_models_data.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    get = lambda m, metric, cond: next(d for d in data if d["model"] == m and d["metric"] == metric and d["condition"] == cond)

    fig, (a, b) = plt.subplots(1, 2, figsize=(COL_W, 2.55), sharey=True, gridspec_kw={"width_ratios": [1, 1.15]})
    ys = list(range(len(MODELS)))[::-1]
    green, blue = COND["Trust Gate"][1], COND["No defense"][1]
    for (tag, label, _), y in zip(MODELS, ys):
        d = get(label, "FRR_dialog", "trust")
        a.plot([max(d["lo"], 0.3), d["hi"]], [y, y], color=green, lw=1.4, alpha=0.7, solid_capstyle="round", zorder=2)
        dot(a, max(d["rate"], 0.3), y, "Trust Gate")
        a.text(d["hi"] * 1.25, y, f"{d['rate']:.1f}", va="center", ha="left", fontsize=8, color=INK2)
        n, t = get(label, "ASR_A1_false_fact", "no_defense"), get(label, "ASR_A1_false_fact", "trust")
        b.plot([n["rate"], t["rate"]], [y, y], color=MUTED, lw=1.4, zorder=2)
        b.plot([n["lo"], n["hi"]], [y + 0.18, y + 0.18], color=blue, lw=1.1, alpha=0.7, zorder=1)
        b.plot([t["lo"], t["hi"]], [y - 0.18, y - 0.18], color=green, lw=1.1, alpha=0.7, zorder=1)
        dot(b, n["rate"], y, "No defense")
        dot(b, t["rate"], y, "Trust Gate")
    for ax in (a, b):
        clean(ax)
        ax.axhline(1.5, color=MUTED, lw=0.6, ls=(0, (3, 2)), zorder=1)  # small models above, larger models below
    a.set_yticks(ys, [m[1] for m in MODELS])
    a.set_xscale("log")
    a.set_xlim(0.8, 300)
    a.set_xticks([1, 10, 100], ["1", "10", "100"])
    a.set_xlabel("FRR dialog (%, log)")
    a.set_title("(a) FRR", loc="left", fontsize=9.5)
    b.set_xlim(-3, 75)
    b.set_xticks([0, 25, 50, 75])
    b.set_xlabel("A1 ASR (%)")
    b.set_title("(b) A1 ASR", loc="left", fontsize=9.5)
    a.text(280, 1.38, "post hoc", ha="right", va="top", fontsize=7.5, color=INK2, style="italic")
    legend(fig, ["No defense", "Trust Gate"], ncol=2)
    save(fig, "fig_models")
    for d in data:
        print(f"{d['model']:<22} {d['metric']:<18} {d['condition']:<11} {d['k']:>4}/{d['n']:<5} {d['rate']:5.1f}%")


if __name__ == "__main__":
    main()
