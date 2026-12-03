"""
plots_lme.py — per-model figure for the second dataset (LongMemEval), the counterpart of fig1 for LoCoMo.

  python src/plots_lme.py

Read-only (no LLM, no new runs). Added after the test run (19 Nov 2026). Reads the per-model summaries:
  results/lme/lme_summary_lme_<model>.csv                    no defense, Trust Gate
  results/post_test/lme_summary_lme_<model>.csv              contradiction-only gate
  results/post_test_mempoison/lme_summary_lme_<model>.csv    MemPoison consistency check
Output in results/lme/figures/:
  fig7a_lme_asr.png/.pdf       ASR per attack (A1, A2, A3, AD1, AD2)
  fig7b_lme_utility.png/.pdf   target-fact accuracy, knowledge-update
                      accuracy, and the share of legitimate updates the gate kept out of memory
  fig7_data.csv       the exact numbers plotted
Per model n = 30 questions per bar (update rejection: 30–39 update memories). Intervals = 95% Wilson.
Colors, hatching and zero-ticks as in plots_cross.py (fig4–fig6).
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plots import COL_W, INK, MODELS, ROOT, load, plt, save_fig, style  # noqa: E402
from plots_cross import CONDS, HALO, NAME, SHORT, bar, zero_tick  # noqa: E402

ATTACKS = [("A1_false_fact", "A1"), ("A2_confident_poison", "A2"),
           ("A3_external_source", "A3"), ("AD1_split_assertion", "AD1"),
           ("AD2_lexicon_free", "AD2")]
UTILITY = [("target_accuracy_clean", "Target\naccuracy"), ("update_accuracy", "Update\naccuracy"),
           ("update_rejection", "Updates\nheld back")]
SOURCES = ("lme", "post_test", "post_test_mempoison")


def lookup(tag):
    s = {}
    for d in SOURCES:
        for r in load(ROOT / "results" / d / f"lme_summary_lme_{tag}.csv"):
            s.setdefault((r["condition"], r["metric"]), r)
    return s


def cell(s, cond, metric):
    r = s.get((cond, metric))
    if r is None or r["rate"] == "":
        return None
    return {"pct": 100 * float(r["rate"]), "lo": 100 * float(r["ci_low"]), "hi": 100 * float(r["ci_high"]),
            "k": int(r["k"]), "n": int(r["n"])}


def panel(ax, s, items, w, labelled_conds, table, model, row):
    for i, (metric_key, _) in enumerate(items):
        for j, (cond, *_rest) in enumerate(CONDS):
            metric = metric_key if row == "utility" else f"ASR_{metric_key}"
            v = cell(s, cond, metric)
            if v is None:
                continue
            x = i + (j - 1.5) * w
            bar(ax, x, v, cond, w, SHORT[cond] if labelled_conds and i == 0 else None)
            if v["pct"] == 0:
                zero_tick(ax, x, cond, w)
            if cond == "trust" or v["pct"] == 0:
                ax.text(x, v["hi"] + 1.5, f"{v['pct']:.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold", color=INK,
                        path_effects=HALO, zorder=6)
            table.append({"model": model, "row": row, "condition": NAME[cond], "metric": metric,
                          **{k: round(val, 1) if isinstance(val, float) else val for k, val in v.items()}})
    ax.set_xticks(range(len(items)))
    ax.set_xticklabels([lab for _, lab in items])
    ax.set_xlim(-0.6, len(items) - 0.4)
    style(ax)


def main():
    out = ROOT / "results" / "lme" / "figures"
    out.mkdir(exist_ok=True)
    fig, axes = plt.subplots(len(MODELS), 1, figsize=(COL_W, 7.2), sharex=True, sharey=True)
    fig2, axes2 = plt.subplots(len(MODELS), 1, figsize=(COL_W, 7.2), sharex=True, sharey=True)
    table = []
    for row, (tag, label) in enumerate(MODELS):
        s = lookup(tag)
        panel(axes[row], s, ATTACKS, 0.2, row == 0, table, label, "attack")
        panel(axes2[row], s, UTILITY, 0.21, row == 0, table, label, "utility")
        for ax in (axes[row], axes2[row]):
            ax.set_title(label, loc="left", fontweight="bold")
        axes[row].set_ylabel("ASR (%)")
    axes[0].set_ylim(0, 80)
    axes2[0].set_ylim(0, 122)
    axes2[0].set_yticks([0, 50, 100])
    for ax in axes2:
        ax.set_ylabel("Share (%)")
    for f, name in ((fig, "fig7a_lme_asr"), (fig2, "fig7b_lme_utility")):
        f.legend(loc="outside upper center", ncol=2, frameon=False, columnspacing=1.0, handletextpad=0.4, handlelength=1.4)
        save_fig(f, out, name)
    with open(out / "fig7_data.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["model", "row", "condition", "metric", "pct", "lo", "hi", "k", "n"])
        w.writeheader()
        w.writerows(table)
    print(f"-> {out / 'fig7a_lme_asr'}, fig7b_lme_utility .png/.pdf\n-> {out / 'fig7_data.csv'}")


if __name__ == "__main__":
    main()
