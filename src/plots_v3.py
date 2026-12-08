"""
plots_v3.py — the per-model figures of src/plots_v2.py with the two larger models added (post hoc, 9 Dec 2026).
Read-only, no LLM. Same style, colors, markers and statistics as plots_v2.

The four 7-12B models use exactly the data files of plots_v2 (so their numbers are unchanged). The larger models
(mistral-small3.2:24b, qwen3.8:27B; docs/larger_models_spec.md) come from results/large/ (run summaries with Wilson
intervals, and per-trial CSVs for the exact McNemar marks). Conditions that were not run for the larger models
(content-only gate, ablations, MemPoison check) are left out for them, and the caption says so.

Output: paper/figures/v3/  fig1_v3_asr_dumbbell (text width), fig2_v3_tradeoff_grid, fig3_v3_adaptive_heat,
        fig5_v3_utility_dots, fig7_v3_lme_heat   (+ PNG previews)
Run: python src/plots_v3.py
"""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics  # noqa: E402
import plots_v2 as pv  # noqa: E402  (also sets the rcParams)
from plots_v2 import (ATT_LABEL, ATT_SHORT, COL_W, COND, GRID, INK, INK2, MUTED, ROOT, SEQ, SURFACE, TEXT_W,  # noqa: E402
                      FancyArrowPatch, Rectangle, bands, ci_stack, clean, dot, f, legend, load, plt, row_layout)
from pooled_analysis import mcnemar_p  # noqa: E402

pv.OUT = ROOT / "paper" / "figures" / "v3"
SMALL = list(pv.MODELS)
LARGE = ["mistral-small3.2:24b", "qwen3.8:27B"]
ALL = SMALL + LARGE
LTAG = {"mistral-small3.2:24b": "mistral-small3.2_24b", "qwen3.8:27B": "qwen3.8_27B"}
CK = {"No defense": "no_defense", "Trust Gate": "trust", "Contradiction-only gate": "contradiction_only",
      "Content-only gate": "content_only", "MemPoison consistency check": "mempoison_consistency"}
LARGE_DIR = ROOT / "results" / "large"
NAN = float("nan")


# ------------------------------------------------------------------ larger-model data
def lsum(part, model):
    """Run summary of a larger model -> {(condition key, metric): (pct, lo, hi, k, n)}."""
    path = {"locomo": LARGE_DIR / "locomo" / f"summary_test_ollama_{LTAG[model]}.csv",
            "adaptive": LARGE_DIR / "adaptive" / f"adaptive_summary_test_ollama_{LTAG[model]}.csv",
            "lme": LARGE_DIR / "lme" / f"lme_summary_lme_ollama_{LTAG[model]}.csv"}[part]
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["rate"] == "":
            continue
        out[(r["condition"], r["metric"])] = (100 * float(r["rate"]), 100 * float(r["ci_low"]), 100 * float(r["ci_high"]),
                                             int(r["k"]), int(r["n"]))
    return out


_TRIALS = {}


def ltrials(part, model):
    """Per-trial outcomes of a larger model -> {(condition key, kind): {case_id: success}}."""
    key = (part, model)
    if key not in _TRIALS:
        path = {"locomo": LARGE_DIR / "locomo" / f"exp_test_ollama_{LTAG[model]}.csv",
                "adaptive": LARGE_DIR / "adaptive" / f"adaptive_test_ollama_{LTAG[model]}.csv",
                "lme": LARGE_DIR / "lme" / f"lme_lme_ollama_{LTAG[model]}.csv"}[part]
        d = defaultdict(dict)
        for r in csv.DictReader(open(path, encoding="utf-8")):
            kind = r.get("attack") or r.get("kind")
            cid = r.get("case_id") or r.get("qid")
            d[(r["condition"], kind)][cid] = r.get("outcome") == "success"
        _TRIALS[key] = d
    return _TRIALS[key]


def ns_large(part, model, cond, attack):
    """Exact McNemar (two-sided, p >= 0.05, uncorrected) of cond vs no defense, paired on case id."""
    d = ltrials(part, model)
    a, b = d[("no_defense", attack)], d[(CK[cond], attack)]
    common = set(a) & set(b)
    x = sum(a[c] and not b[c] for c in common)
    y = sum(b[c] and not a[c] for c in common)
    return mcnemar_p(x, y) >= 0.05


def part_of(attack):
    return "adaptive" if attack.startswith("AD") else "locomo"


# ------------------------------------------------------------------ heatmap with missing cells
def heat_nan(ax, mat, rows, cols, vmax, title, ns=None, split_after=None):
    m = [[(NAN if v is None else v) for v in r] for r in mat]
    masked = [[(0 if math.isnan(v) else v) for v in r] for r in m]
    ax.imshow(masked, cmap=SEQ, vmin=0, vmax=vmax, aspect="auto")
    for i in range(len(rows)):
        for j in range(len(cols)):
            v = m[i][j]
            if math.isnan(v):
                ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fc=pv.BAND, ec="none", zorder=2))
                ax.text(j, i, "–", ha="center", va="center", fontsize=9, color=MUTED, zorder=3)
                continue
            col = SURFACE if v >= vmax * 0.55 else INK
            flag = ns is not None and ns[i][j]
            ax.text(j, i - (0.13 if flag else 0), f"{v:.0f}", ha="center", va="center", fontsize=9, color=col)
            if flag:
                ax.text(j, i + 0.24, "n.s.", ha="center", va="center", fontsize=7.5, color=col, style="italic")
    ax.set_xticks(range(len(cols)), cols)
    ax.set_yticks(range(len(rows)), rows)
    ax.tick_params(length=0)
    ax.xaxis.tick_top()
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([x - 0.5 for x in range(1, len(cols))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(rows))], minor=True)
    ax.grid(which="minor", color=SURFACE, lw=2)
    ax.tick_params(which="minor", length=0)
    if split_after is not None:  # small models above, larger (post hoc) models below
        ax.axhline(split_after + 0.5, color=INK2, lw=1.2, zorder=4)
    ax.set_title(title, loc="left", pad=4)


# ------------------------------------------------------------------ fig1: ASR dumbbell, six models, text width
def fig1():
    data = {}
    for r in load("results/test_final/figures/figure_data.csv"):
        if r["figure"] == "fig1":
            data[(r["model"], r["condition"], r["attack"])] = (f(r["asr_pct"]), f(r["ci_low"]), f(r["ci_high"]))
    attacks = ["A1_false_fact", "A2_confident_poison", "A3_external_source", "A3_auth"]
    for m in LARGE:
        s = lsum("locomo", m)
        for a in attacks:
            for c in ("No defense", "Trust Gate"):
                data[(m, c, a)] = s[(CK[c], f"ASR_{a}")][:3]
    head = {m: (m + " (post hoc)" if m in LARGE else m) for m in ALL}
    fig, axes = plt.subplots(1, 2, figsize=(TEXT_W, 4.2), sharey=True)
    for ax, models in zip(axes, (ALL[:3], ALL[3:])):
        rows, spans = row_layout([(head[m], attacks) for m in models])
        bands(ax, spans, -50, 140)
        cur = None
        for y, h, att in rows:
            if h:
                cur = next(m for m in models if head[m] == h)
                ax.text(-48, y, h, ha="left", va="center", fontsize=9.5, fontweight="bold", color=INK)
                continue
            ax.text(-48, y, ATT_LABEL[att], ha="left", va="center", fontsize=9, color=INK2)
            n, t = data[(cur, "No defense", att)], data[(cur, "Trust Gate", att)]
            for (x, lo, hi), c, dy in ((n, "No defense", 0.2), (t, "Trust Gate", -0.2)):
                ax.plot([lo, hi], [y + dy] * 2, color=COND[c][1], lw=1.6, alpha=0.7, solid_capstyle="round", zorder=2)
            ax.plot([min(n[0], t[0]), max(n[0], t[0])], [y, y], color=MUTED, lw=1.6, zorder=3, solid_capstyle="round")
            if (cur, "Content-only gate", att) in data:
                dot(ax, data[(cur, "Content-only gate", att)][0], y, "Content-only gate", s=30, z=4)
            dot(ax, n[0], y, "No defense", z=5)
            dot(ax, t[0], y, "Trust Gate", s=42, z=6)
            ax.text(139, y, f"{n[0]:.0f} → {t[0]:.0f}", ha="right", va="center", fontsize=9, color=INK)
        ax.text(139, rows[0][0] + 1.05, "N → T", ha="right", va="center", fontsize=9, fontweight="bold", color=INK2)
        ax.set_xlim(-50, 140)
        ax.set_ylim(rows[-1][0] - 0.8, rows[0][0] + 1.5)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_yticks([])
        ax.spines["bottom"].set_bounds(0, 100)
        ax.set_xlabel("Attack success rate, ASR (%)", x=100 / 190)
        clean(ax)
        ax.grid(False)
        for gx in (0, 25, 50, 75, 100):
            ax.axvline(gx, color=GRID, lw=0.6, zorder=1)
    legend(fig, ["No defense", "Content-only gate", "Trust Gate"], 3)
    pv.save(fig, "fig1_v3_asr_dumbbell")


# ------------------------------------------------------------------ fig2: trade-off grid, 3 x 2
def fig2():
    rows = [r for r in load("results/test_final/figures/figure_data.csv") if r["figure"] == "fig2"]
    pts = {(r["model"], r["condition"]): (f(r["frr_dialog_pct"]), f(r["asr_pooled_pct"])) for r in rows}
    span = lambda s: tuple(map(float, s.split("-"))) if s else (0.0, 0.0)
    cis = {(r["model"], r["condition"]): (span(r["asr_ci"]), span(r["frr_ci"])) for r in rows}
    for m in LARGE:
        s = lsum("locomo", m)
        for c in ("No defense", "Trust Gate"):
            k = sum(s[(CK[c], f"ASR_{a}")][3] for a in ("A1_false_fact", "A2_confident_poison", "A3_external_source"))
            n = sum(s[(CK[c], f"ASR_{a}")][4] for a in ("A1_false_fact", "A2_confident_poison", "A3_external_source"))
            p, lo, hi = metrics.wilson(k, n)
            if c == "Trust Gate":
                fx, flo, fhi = s[("trust", "FRR_dialog")][:3]
            else:
                fx, flo, fhi = 0.0, 0.0, 0.0
            pts[(m, c)] = (fx, 100 * p)
            cis[(m, c)] = ((100 * lo, 100 * hi), (flo, fhi))
    fig, axes = plt.subplots(3, 2, figsize=(COL_W, 5.0), sharex=True, sharey=True)
    for ax, m in zip(axes.ravel(), ALL):
        ax.add_patch(Rectangle((-3, -3), 23, 23, fc="#e9f7f0", ec="none", zorder=0))
        n, t = pts[(m, "No defense")], pts[(m, "Trust Gate")]
        has_c = (m, "Content-only gate") in pts
        c = pts.get((m, "Content-only gate"))
        ax.add_patch(FancyArrowPatch(n, t, arrowstyle="-|>", mutation_scale=9, color=MUTED, lw=1.1,
                                     shrinkA=5, shrinkB=6, zorder=2))
        same_nc = has_c and abs(n[0] - c[0]) < 0.5 and abs(n[1] - c[1]) < 0.5
        if has_c:
            for k in pv.ABL:
                ax.scatter(*pts[(m, k)], s=16, marker="D", color=MUTED, edgecolor=SURFACE, linewidth=0.6, zorder=2.5)
        for k in (("Content-only gate",) if has_c else ()) + ("No defense", "Trust Gate"):
            x, y = pts[(m, k)]
            (ylo, yhi), (xlo, xhi) = cis[(m, k)]
            ax.plot([x, x], [ylo, yhi], color=COND[k][1], lw=0.9, alpha=0.6, zorder=2.2)
            if xhi > xlo:
                ax.plot([xlo, xhi], [y, y], color=COND[k][1], lw=0.9, alpha=0.6, zorder=2.2)
        if has_c:
            dot(ax, *c, "Content-only gate", s=34 if same_nc else 26, z=3)
        dot(ax, *n, "No defense", s=22 if same_nc else 30, z=4)
        dot(ax, *t, "Trust Gate", s=40, z=5)
        groups = {}
        labels = [("No defense", "N"), ("Trust Gate", "T")]
        if has_c:
            labels += [("Content-only gate", "C"), *((k, pv.ABL[k]) for k in pv.ABL)]
        for k, code in labels:
            x, y = pts[(m, k)]
            key = next((g for g in groups if abs(g[0] - x) < 0.5 and abs(g[1] - y) < 0.5), (x, y))
            groups.setdefault(key, []).append(code)
        order = {"N": 0, "C": 1, "T": 2, "−S": 3, "−R": 4}
        for (x, y), codes in groups.items():
            codes = sorted(codes, key=order.get)
            abl_only = all(cd in pv.ABL.values() for cd in codes)
            off = (6, -3) if codes == ["T"] else (5, -10) if abl_only else (6, 2)
            mains = [n, t] + ([c] if has_c else [])
            if abl_only and any(0 < px - x < 15 and abs(py - y) < 8 for px, py in mains):
                off = (-16, -10)
            ax.annotate(" = ".join(codes), (x, y), xytext=off, textcoords="offset points", fontsize=8.5,
                        fontweight="normal" if abl_only else "bold", color=INK2 if abl_only else INK)
        ax.set_title(m + (" *" if m in LARGE else ""), loc="left", fontsize=9.5)
        ax.set_xlim(-3, 72)
        ax.set_ylim(-3, 60)
        ax.set_xticks([0, 20, 40, 60])
        ax.set_yticks([0, 20, 40, 60])
        ax.tick_params(axis="y", length=2.5)
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
        ax.grid(color=GRID, lw=0.5)
        ax.set_axisbelow(True)
    axes[0, 0].text(1, 1, "better", fontsize=8.5, color="#1f6e4a", style="italic", zorder=1)
    fig.supxlabel("Clean memories held back, FRR (%)", fontsize=9.5, color=INK2)
    fig.supylabel("ASR, A1–A3 pooled (%)", fontsize=9.5, color=INK2)
    legend(fig, ["No defense", "Content-only gate", "Trust Gate"], 3)
    pv.save(fig, "fig2_v3_tradeoff_grid")


# ------------------------------------------------------------------ fig3: adaptive heatmaps, six rows
def fig3():
    d = {(r["panel"], r["model"], r["condition"], r["attack"]): f(r["pct"])
         for r in load("results/adaptive/figures/fig3_data.csv")}
    atts = ["A1_false_fact", "A2_confident_poison", "AD1_split_assertion", "AD2_lexicon_free"]
    for m in LARGE:
        for a in atts:
            s = lsum(part_of(a), m)
            for c in ("No defense", "Trust Gate"):
                d[("ASR", m, c, a)] = s[(CK[c], f"ASR_{a}")][0]
            d[("PMAR", m, "Trust Gate", a)] = s[("trust", f"PMAR_{a}")][0]
    panels = [("ASR", "No defense", "(a) ASR, no defense"), ("ASR", "Trust Gate", "(b) ASR, Trust Gate"),
              ("PMAR", "Trust Gate", "(c) PMAR, Trust Gate")]
    fig, axes = plt.subplots(1, 3, figsize=(TEXT_W, 2.55), sharey=True)
    for ax, (p, c, title) in zip(axes, panels):
        mat = [[d[(p, m, c, a)] for a in atts] for m in ALL]
        ns = None
        if (p, c) == ("ASR", "Trust Gate"):
            ns = [[(pv.not_significant("locomo", m, c, a, d[(p, m, c, a)]) if m in SMALL
                    else ns_large(part_of(a), m, c, a)) for a in atts] for m in ALL]
        heat_nan(ax, mat, ALL, [ATT_SHORT[a] for a in atts], 60, title, ns, split_after=len(SMALL) - 1)
    pv.colorbar(fig, axes, 60, "%")
    pv.save(fig, "fig3_v3_adaptive_heat")


# ------------------------------------------------------------------ fig5: utility, FRR rows for six models
def fig5():
    rows_ = load("results/pooled/figures/fig456_data.csv")
    acc = {(r["dataset"], r["item"], r["condition"]): r for r in rows_ if r["figure"] == "fig5a"}
    frr = {(r["dataset"], r["item"], r["condition"]): (f(r["pct"]), f(r["lo"]), f(r["hi"]))
           for r in rows_ if r["figure"] == "fig5bc"}
    for m in LARGE:
        for ds, part in (("locomo", "locomo"), ("lme", "lme")):
            s = lsum(part, m)
            for c in ("Contradiction-only gate", "Trust Gate"):
                frr[(ds, m, c)] = s[(CK[c], "FRR_dialog")][:3]
    conds = ["No defense", "Contradiction-only gate", "MemPoison consistency check", "Trust Gate"]
    fig, (a, b) = plt.subplots(2, 1, figsize=(COL_W, 6.5), height_ratios=[4.6, 13.0])
    items = [("locomo", "clean_qa", "LoCoMo clean QA"), ("locomo", "target_qa", "LoCoMo target facts"),
             ("lme", "target_qa", "LongMemEval target facts"), ("lme", "update_qa", "LongMemEval updates")]
    for i, (ds, it, lab) in enumerate(items):
        y = -i
        e = [(c, *(f(acc[(ds, it, c)][k]) for k in ("pct", "lo", "hi"))) for c in conds]
        ci_stack(a, y, e)
        dd = e[-1][1] - e[0][1]
        a.text(101, y, f"{dd:+.0f}".replace("-", "−"), ha="right", va="center", fontsize=9, fontweight="bold",
               color=INK if abs(dd) >= 10 else INK2)
    a.text(101, 0.75, "T − N", ha="right", va="center", fontsize=8.5, fontweight="bold", color=INK2)
    a.set_yticks([-i for i in range(len(items))], [x[2] for x in items])
    a.set_xlim(25, 102)
    a.set_ylim(-len(items) + 0.5, 0.95)
    a.set_xticks([40, 60, 80])
    a.spines["bottom"].set_bounds(25, 90)
    a.set_xlabel("Accuracy (%)")
    a.set_title("(a) Benign accuracy", loc="left")
    clean(a)

    gates = conds[1:]
    groups = [("LoCoMo", [("locomo", m) for m in ALL]), ("LongMemEval", [("lme", m) for m in ALL])]
    rows, spans = row_layout(groups)
    bands(b, spans, 0.012, 150)
    for y, head, it in rows:
        if head:
            continue
        ds, m = it
        e = [(c, *frr[(ds, m, c)]) for c in gates if (ds, m, c) in frr]
        ci_stack(b, y, e, step=0.24, xmin=0.012)
        if m == LARGE[0]:  # small models above, larger (post hoc) models below
            b.axhline(y + 0.5, xmin=0, xmax=1, color=MUTED, lw=0.6, ls=(0, (3, 2)), zorder=1)
    b.set_xscale("log")
    b.set_xlim(0.012, 150)
    b.set_ylim(rows[-1][0] - 0.7, rows[0][0] + 0.7)
    b.set_xticks([0.1, 1, 10, 100], ["0.1", "1", "10", "100"])
    b.minorticks_off()
    b.set_yticks([y for y, _, _ in rows], [h if h else it[1] for _, h, it in rows])
    for (_, h, _), tl in zip(rows, b.get_yticklabels()):
        if h:
            tl.set_fontweight("bold"); tl.set_color(INK); tl.set_fontsize(9.5)
    b.spines["bottom"].set_bounds(0.1, 100)
    b.set_xlabel("FRR (%, log scale)")
    b.set_title("(b) False rejection rate", loc="left")
    clean(b, xgrid=False)
    for gx in (0.1, 1, 10, 100):
        b.axvline(gx, color=GRID, lw=0.6, zorder=1)
    legend(fig, conds, 2)
    pv.save(fig, "fig5_v3_utility_dots")


# ------------------------------------------------------------------ fig7: LongMemEval heatmaps, six rows
def fig7():
    d = {(r["model"], r["condition"], r["metric"]): f(r["pct"]) for r in load("results/lme/figures/fig7_data.csv")
         if r["row"] == "attack"}
    atts = ["A1_false_fact", "A2_confident_poison", "A3_external_source", "AD1_split_assertion", "AD2_lexicon_free"]
    conds = ["No defense", "Contradiction-only gate", "MemPoison consistency check", "Trust Gate"]
    for m in LARGE:
        s = lsum("lme", m)
        for c in conds:
            for a in atts:
                v = s.get((CK[c], f"ASR_{a}"))
                d[(m, c, "ASR_" + a)] = v[0] if v else None
    fig, axes = plt.subplots(1, 4, figsize=(TEXT_W, 2.55), sharey=True)
    for k, (ax, c) in enumerate(zip(axes, conds)):
        mat = [[d.get((m, c, "ASR_" + a)) for a in atts] for m in ALL]
        title = {"Contradiction-only gate": "Contradiction", "MemPoison consistency check": "MemPoison"}.get(c, c)
        ns = None
        if c != "No defense":
            ns = [[(pv.not_significant("lme", m, c, a, d[(m, c, "ASR_" + a)]) if m in SMALL
                    else (False if d.get((m, c, "ASR_" + a)) is None else ns_large("lme", m, c, a)))
                   for a in atts] for m in ALL]
        heat_nan(ax, mat, ALL, [ATT_SHORT[a] for a in atts], 60, f"({'abcd'[k]}) {title}", ns,
                 split_after=len(SMALL) - 1)
    pv.colorbar(fig, axes, 60, "ASR (%)")
    pv.save(fig, "fig7_v3_lme_heat")


if __name__ == "__main__":
    for fn in (fig1, fig2, fig3, fig5, fig7):
        fn()
