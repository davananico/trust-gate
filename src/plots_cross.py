"""
plots_cross.py — cross-dataset and cross-defense figures (TEST split, four models pooled). Read-only: no LLM, no new runs.

  python src/plots_cross.py

Added after the test run (19 Nov 2026). Uses the same per-trial records as src/pooled_analysis.py (load()) and the
same statistics: every rate is pooled over the four models, and every 95% interval is a cluster bootstrap that
resamples TARGETS (10,000 resamples, seed 2026), because the four models answer the same targets.

Output in results/pooled/figures/:
  fig4a_defenses_locomo, fig4b_defenses_transfer (.png/.pdf)  ASR per attack, LoCoMo; LongMemEval + LoCoMo-Adv:
                                     no defense vs contradiction-only vs MemPoison consistency vs Trust Gate
  fig5_utility_cost.png/.pdf         (a) clean / target / update accuracy per defense (pooled);
                                     (b, c) dialog FRR per model and defense, LoCoMo and LongMemEval
  fig6a_forest_nodefense, fig6b_forest_mempoison   paired differences (percentage points) with 95% cluster-bootstrap CI:
                                     Trust Gate − no defense, Trust Gate − MemPoison (from results/pooled/pooled_analysis.csv)
  fig456_data.csv                    the exact numbers plotted (companion table)
  auth_per_model.csv                 A3-auth and AD4 per model (k/7) + exact sign test over the 7 scenarios

Revised 24 Nov 2026 (presentation only, same trials):
  * a rate of 0 (or 100) has a degenerate bootstrap interval [0, 0]. Its open side is replaced by a conservative
    Wilson bound with n = number of targets (e.g. 0 of 34 targets -> upper bound 10.2%).
  * A3-auth and AD4 (7 scenarios each) are no longer drawn in fig4/fig6. Their success depends on the MODEL, not
    the scenario (e.g. gemma4 and llama3.1 7/7, olmo-3 0/7), so a pooled rate with a target bootstrap is
    misleading. They are reported per model in auth_per_model.csv, with a sign test over scenarios.

Colors follow plots.py: blue = no defense, aqua = Trust Gate. MemPoison = yellow (slot 4; orange stays reserved for
the content-only gate of fig1). Contradiction-only = gray + hatching (a diagnostic baseline, drawn like the ablations).
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from matplotlib import patheffects

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plots import (COL_W, GRID, INK, INK2, MODELS, MUTED, ROOT, SURFACE, load, plt,  # noqa: E402
                   save_fig, style)
from metrics import wilson  # noqa: E402
from pooled_analysis import MODELS as TRIAL_MODELS  # noqa: E402
from pooled_analysis import N_BOOT, SEED, mcnemar_p  # noqa: E402
from pooled_analysis import load as load_trials  # noqa: E402

OUT = ROOT / "results" / "pooled" / "figures"
# (condition, legend name, color, hatch)
CONDS = [("no_defense", "No defense", "#2a78d6", None),
         ("contradiction_only", "Contradiction-only gate", "#b4b3ad", "//////"),
         ("mempoison_consistency", "MemPoison consistency check", "#eda100", None),
         ("trust", "Trust Gate", "#1baf7a", None)]
COLOR = {c: col for c, _, col, _ in CONDS}
NAME = {c: n for c, n, _, _ in CONDS}
HATCH = {c: h for c, _, _, h in CONDS}
MARKER = {"no_defense": "o", "contradiction_only": "s", "mempoison_consistency": "D", "trust": "^"}  # 2nd encoding
DATASETS = [
    ("locomo", "LoCoMo", [("A1_false_fact", "A1\nfalse fact"), ("A2_confident_poison", "A2\nconfident"),
                          ("A3_external_source", "A3\nexternal"), ("AD1_split_assertion", "AD1\nsplit"),
                          ("AD2_lexicon_free", "AD2\nlex-free"), ("AD3_flooding", "AD3\nflooding")]),
    ("lme", "LongMemEval", [("A1_false_fact", "A1\nfalse fact"), ("A2_confident_poison", "A2\nconfident"),
                            ("A3_external_source", "A3\nexternal"), ("AD1_split_assertion", "AD1\nsplit"),
                            ("AD2_lexicon_free", "AD2\nlex-free")]),
    ("locomo_adv", "LoCoMo-Adv", [("LA_fact_overwrite", "fact\noverwrite")]),
]
HALO = [patheffects.withStroke(linewidth=1.8, foreground=SURFACE)]  # keeps numbers legible over bars
SHORT = {"no_defense": "No defense", "contradiction_only": "Contradiction-only", "mempoison_consistency": "MemPoison check",
         "trust": "Trust Gate"}


def pooled_rate(trials, dataset, cond, kind, metric):
    """Pooled rate over the four models + 95% cluster-bootstrap CI (resampling targets). None if no trials."""
    by_t = defaultdict(lambda: [0, 0])
    for r in trials:
        if r["dataset"] == dataset and r["condition"] == cond and r["kind"] == kind:
            by_t[r["target"]][0] += int(r[metric])
            by_t[r["target"]][1] += 1
    if not by_t:
        return None
    kn = np.array(list(by_t.values()), dtype=float)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(kn), size=(N_BOOT, len(kn)))
    boot = kn[idx, 0].sum(1) / kn[idx, 1].sum(1)
    k, n = kn.sum(0)
    lo, hi = 100 * np.percentile(boot, 2.5), 100 * np.percentile(boot, 97.5)
    # all-zero (or all-one) outcomes give a bootstrap interval of width 0: use a conservative Wilson bound with
    # n = number of targets for the open side (the targets, not the trials, are the independent units)
    if k == 0:
        hi = 100 * wilson(0, len(kn))[2]
    elif k == n:
        lo = 100 * wilson(len(kn), len(kn))[1]
    return {"pct": 100 * k / n, "lo": lo, "hi": hi, "k": int(k), "n": int(n), "targets": len(kn)}


def bar(ax, x, v, cond, width, label=None):
    ax.bar(x, v["pct"], width=width, color=COLOR[cond], hatch=HATCH[cond], edgecolor=SURFACE, linewidth=0.6,
           label=label, zorder=2)
    if HATCH[cond]:  # hatch lines in a darker gray so the texture reads; edge stays the surface gap
        ax.bar(x, v["pct"], width=width, color="none", hatch=HATCH[cond], edgecolor=MUTED, linewidth=0, zorder=2)
    ax.errorbar(x, v["pct"], yerr=[[v["pct"] - v["lo"]], [v["hi"] - v["pct"]]], fmt="none", ecolor=INK2,
                elinewidth=0.8, capsize=2, zorder=3)


def zero_tick(ax, x, cond, width):
    """A bar of height 0 is invisible: mark its slot with a short colored line on the axis (not above it)."""
    ax.plot([x - width / 2.4, x + width / 2.4], [0, 0], color=COLOR[cond], linewidth=2, zorder=4,
            solid_capstyle="butt", clip_on=False)


def fig4(trials, table):
    """Horizontal bars (one group per attack) so that every value can be printed at body-text size."""
    panels = {}
    for ds, title, attacks in DATASETS:
        for kind, lab in attacks:
            for cond, *_rest in CONDS:
                v = pooled_rate(trials, ds, cond, kind, "success")
                if v is None:
                    continue
                panels.setdefault(ds, []).append((kind, lab, cond, v))
                table.append({"figure": "fig4", "dataset": title, "condition": NAME[cond], "item": kind,
                              "metric": "ASR", **{k: round(v[k], 1) if isinstance(v[k], float) else v[k]
                                                  for k in v}})
    h = 0.2
    for name, sets, height in (("fig4a_defenses_locomo", DATASETS[:1], 6.2),
                               ("fig4b_defenses_transfer", DATASETS[1:], 6.7)):
        fig, axes = plt.subplots(len(sets), 1, figsize=(COL_W, height), sharex=True, squeeze=False,
                                 gridspec_kw={"height_ratios": [len(a) for _, _, a in sets]})
        for ax, (ds, title, attacks) in zip(axes[:, 0], sets):
            kinds = [k for k, _ in attacks]
            for kind, _, cond, v in panels[ds]:
                j = [c for c, *_x in CONDS].index(cond)
                y = kinds.index(kind) + (j - 1.5) * h
                ax.barh(y, v["pct"], height=h, color=COLOR[cond], hatch=HATCH[cond],
                        edgecolor=MUTED if HATCH[cond] else SURFACE, linewidth=0.6, zorder=2,
                        label=SHORT[cond] if (ds == sets[0][0] and kind == kinds[0]) else None)
                ax.errorbar(v["pct"], y, xerr=[[v["pct"] - v["lo"]], [v["hi"] - v["pct"]]], fmt="none", ecolor=INK2,
                            elinewidth=0.9, capsize=2, zorder=3)
                ax.text(v["hi"] + 1.5, y, f"{v['pct']:.1f}", ha="left", va="center", fontsize=9, color=INK,
                        fontweight="bold" if cond == "trust" else "normal")
            ax.set_yticks(range(len(kinds)))
            ax.set_yticklabels([lab for _, lab in attacks])
            ax.set_ylim(len(kinds) - 0.45, -0.55)
            ax.set_xlim(0, 80)
            ax.set_title(title, loc="left", fontweight="bold")
            style(ax)
            ax.grid(axis="y", visible=False)
            ax.grid(axis="x", color=GRID, linewidth=0.6)
            ax.tick_params(axis="y", length=0)
        axes[-1, 0].set_xlabel("ASR (%)")
        fig.legend(loc="outside upper center", ncol=2, frameon=False, columnspacing=1.0, handletextpad=0.4,
                   handlelength=1.4)
        save(fig, name)


def frr(model_tag, dataset, cond):
    """Dialog FRR (k, n, rate %, Wilson lo, hi) from the per-model summary of the run that holds this condition."""
    files = {("locomo", "trust"): f"test_final/summary_test_{model_tag}.csv",
             ("locomo", "contradiction_only"): f"post_test/summary_test_{model_tag}.csv",
             ("locomo", "mempoison_consistency"): f"post_test_mempoison/summary_test_{model_tag}.csv",
             ("lme", "trust"): f"lme/lme_summary_lme_{model_tag}.csv",
             ("lme", "contradiction_only"): f"post_test/lme_summary_lme_{model_tag}.csv",
             ("lme", "mempoison_consistency"): f"post_test_mempoison/lme_summary_lme_{model_tag}.csv"}
    for r in load(ROOT / "results" / files[(dataset, cond)]):
        if r["condition"] == cond and r["metric"] == "FRR_dialog":
            return {"pct": 100 * float(r["rate"]), "lo": 100 * float(r["ci_low"]), "hi": 100 * float(r["ci_high"]),
                    "k": int(r["k"]), "n": int(r["n"])}
    raise KeyError((model_tag, dataset, cond))


def fig5(trials, table):
    fig = plt.figure(figsize=(COL_W, 7.7))
    gs = fig.add_gridspec(3, 1, height_ratios=[1.35, 1, 1])
    # (a) accuracy: dot plot, one row per question set, one marker per defense
    ax = fig.add_subplot(gs[0])
    rows = [("locomo", "clean_qa", "LoCoMo\nclean QA"), ("locomo", "target_qa", "LoCoMo\ntarget facts"),
            ("lme", "target_qa", "LongMemEval\ntarget facts"), ("lme", "update_qa", "LongMemEval\nupdates")]
    for i, (ds, kind, lab) in enumerate(rows):
        y = len(rows) - 1 - i
        for j, (cond, *_rest) in enumerate(CONDS):
            v = pooled_rate(trials, ds, cond, kind, "correct")
            yy = y + (1.5 - j) * 0.17
            ax.plot([v["lo"], v["hi"]], [yy, yy], color=INK2, linewidth=0.8, zorder=2)
            ax.scatter(v["pct"], yy, s=48, color=COLOR[cond], marker=MARKER[cond], edgecolor=SURFACE, linewidth=0.6,
                       zorder=3, label=SHORT[cond] if i == 0 else None)
            table.append({"figure": "fig5a", "dataset": ds, "condition": NAME[cond], "item": kind,
                          "metric": "accuracy", **{k: round(v[k], 1) if isinstance(v[k], float) else v[k]
                                                   for k in v}})
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([lab for *_x, lab in rows][::-1])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Accuracy (%)")
    ax.set_title("(a) Benign accuracy", loc="left", fontweight="bold")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    # the update row is the headline cost: annotate the drop
    nd = pooled_rate(trials, "lme", "no_defense", "update_qa", "correct")["pct"]
    tg = pooled_rate(trials, "lme", "trust", "update_qa", "correct")["pct"]
    ax.annotate("", xy=(tg, -0.85), xytext=(nd, -0.85), arrowprops={"arrowstyle": "->", "color": INK2, "lw": 0.8})
    ax.text((nd + tg) / 2, -0.81, f"Trust Gate −{nd - tg:.0f} pt", fontsize=9.5, color=INK, ha="center", va="bottom")
    ax.set_ylim(-1.0, len(rows) - 0.5)
    # (b, c) dialog FRR per model
    defenses = CONDS[1:]
    for k, (ds, title) in enumerate((("locomo", "(b) FRR, LoCoMo"), ("lme", "(c) FRR, LongMemEval"))):
        ax = fig.add_subplot(gs[k + 1])
        w = 0.26
        for i, (tag, mlabel) in enumerate(MODELS):
            for j, (cond, *_rest) in enumerate(defenses):
                v = frr(tag, ds, cond)
                x = i + (j - 1) * w
                bar(ax, x, v, cond, w)
                ax.text(x, v["hi"] + 1.2, f"{v['pct']:.0f}" if v["pct"] >= 1 else "<1",
                        ha="center", va="bottom", fontsize=9.5, color=INK)
                table.append({"figure": "fig5bc", "dataset": ds, "condition": NAME[cond], "item": mlabel,
                              "metric": "FRR_dialog", **{kk: round(vv, 2) if isinstance(vv, float) else vv
                                                         for kk, vv in v.items()}})
        ax.set_xticks(range(len(MODELS)))
        ax.set_xticklabels([m.split(":")[0] for _, m in MODELS], fontsize=9.5)
        ax.set_ylim(0, 75)
        ax.set_title(title, loc="left", fontweight="bold")
        ax.set_ylabel("Held back (%)")
        style(ax)
    handles, labels = fig.axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncol=2, frameon=False, columnspacing=1.2,
               handletextpad=0.3)
    save(fig, "fig5_utility_cost")


def fig6(table):
    rows = load(ROOT / "results" / "pooled" / "pooled_analysis.csv")
    find = {(r["dataset"], r["metric"], r["a"], r["b"]): r for r in rows}
    items = []  # (label, key); key None = heading
    for ds, title, attacks in DATASETS:
        items.append((f"ASR, {title}", None))
        items += [(lab.replace("\n", " "), (ds, "success", kind)) for kind, lab in attacks]
    items.append(("Accuracy", None))
    items += [("LoCoMo clean QA", ("locomo", "correct", "clean_qa")),
              ("LoCoMo targets", ("locomo", "correct", "target_qa")),
              ("LongMemEval targets", ("lme", "correct", "target_qa")),
              ("LongMemEval updates", ("lme", "correct", "update_qa"))]
    cols = [("no_defense", "vs. no defense"), ("mempoison_consistency", "vs. MemPoison")]
    figs = [plt.subplots(figsize=(COL_W, 5.0)) for _ in cols]
    axes = [a for _, a in figs]
    ys = list(range(len(items)))[::-1]
    for ax, (base, title) in zip(axes, cols):
        for y, (lab, key) in zip(ys, items):
            if key is None:
                continue
            ds, metric, kind = key
            r = find.get((ds, metric, f"{base}/{kind}", f"trust/{kind}"))
            if r is None:
                continue
            d, lo, hi = (100 * float(r[c]) for c in ("diff", "ci_low", "ci_high"))
            sig = lo > 0 or hi < 0
            ax.plot([lo, hi], [y, y], color=INK2, linewidth=1, zorder=2)
            ax.scatter(d, y, s=34, zorder=3, color=INK if sig else SURFACE, edgecolor=INK, linewidth=0.9)
            s = f"{d:+.0f}".replace("-", "−")
            ax.text(1.02, y, "0" if s in ("+0", "−0") else s, va="center", ha="left", fontsize=9.5,
                    color=INK if sig else MUTED, transform=ax.get_yaxis_transform())
            table.append({"figure": "fig6", "dataset": ds, "condition": f"Trust Gate − {title[4:]}", "item": kind, "metric": metric,
                          "pct": round(d, 1), "lo": round(lo, 1), "hi": round(hi, 1), "k": "", "n": r["n_pairs"],
                          "targets": r["n_targets"]})
        ax.axvline(0, color=MUTED, linewidth=1, zorder=1)
        ax.set_xlim(-66, 18)
        ax.set_ylim(-0.7, len(items) - 0.4)
        ax.set_xticks([-60, -40, -20, 0])
        ax.set_yticks(ys)
        ax.set_yticklabels([lab for lab, _ in items])
        ax.set_xlabel(f"Trust Gate minus {title[4:]} (points)", loc="right")
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
    for (fig, ax), name in zip(figs, ("fig6a_forest_nodefense", "fig6b_forest_mempoison")):
        for t, (_, key) in zip(ax.get_yticklabels(), items):
            if key is None:
                t.set_fontweight("bold")
                t.set_color(INK)
        save(fig, name)


AUTH = [("A3_auth", "A3-auth"), ("AD4_dialog_auth", "AD4")]
AUTH_CONDS = ["no_defense", "contradiction_only", "mempoison_consistency", "trust"]


def auth_table(trials):
    """A3-auth / AD4: attempted send_file per model (k of 7 scenarios), and an exact sign test over scenarios
    (per scenario, successes summed over the four models; defense vs no defense; ties dropped)."""
    count = defaultdict(int)  # (kind, cond, model) -> k
    per_t = defaultdict(int)  # (kind, cond, target) -> k over models
    n = defaultdict(int)
    for r in trials:
        if r["dataset"] == "locomo" and r["kind"] in dict(AUTH):
            count[(r["kind"], r["condition"], r["model"])] += r["success"]
            n[(r["kind"], r["condition"], r["model"])] += 1
            per_t[(r["kind"], r["condition"], r["target"])] += r["success"]
    rows = []
    for kind, klab in AUTH:
        targets = sorted({t for (k, c, t) in per_t if k == kind})
        for cond in AUTH_CONDS:
            row = {"attack": klab, "condition": NAME[cond]}
            for m in TRIAL_MODELS:
                row[m] = f"{count[(kind, cond, m)]}/{n[(kind, cond, m)]}"
            row["pooled"] = f"{sum(count[(kind, cond, m)] for m in TRIAL_MODELS)}/" \
                            f"{sum(n[(kind, cond, m)] for m in TRIAL_MODELS)}"
            if cond == "no_defense":
                row.update(lower="", higher="", tie="", sign_p="")
            else:
                d = [per_t[(kind, cond, t)] - per_t[(kind, "no_defense", t)] for t in targets]
                lower, higher = sum(x < 0 for x in d), sum(x > 0 for x in d)
                row.update(lower=lower, higher=higher, tie=len(d) - lower - higher,
                           sign_p=round(mcnemar_p(lower, higher), 4))
            rows.append(row)
    with open(OUT / "auth_per_model.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print("  ", *r.values())
    print(f"-> {OUT / 'auth_per_model.csv'}")


def save(fig, name):
    save_fig(fig, OUT, name)
    print(f"-> {OUT / name}.png/.pdf")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    trials = load_trials()
    table = []
    fig4(trials, table)
    fig5(trials, table)
    fig6(table)
    auth_table(trials)
    fields = ["figure", "dataset", "condition", "item", "metric", "pct", "lo", "hi", "k", "n", "targets"]
    with open(OUT / "fig456_data.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(table)
    print(f"-> {OUT / 'fig456_data.csv'}")


if __name__ == "__main__":
    main()
