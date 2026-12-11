"""
plots_v4.py — the result figures of src/plots_v3.py (and the defense dot plot of src/plots_v2.py), made
smaller for the paper (supervisor feedback, 9 Dec 2026: figures too large). Same data, statistics, colors and
markers; only sizes, fonts and the arrangement of panels change.

  fig1_v4_asr_dumbbell   text width, 3 x 2 models instead of 2 x 3 (4.2 in -> about 2.8 in tall)
  fig2_v4_tradeoff_grid  column width, 4.9 -> 3.9 in
  fig3_v4_adaptive_heat  text width, 2.55 -> 2.05 in
  fig4_v4_defenses_dots  column width, 5.6 -> 4.3 in
  fig5_v4_utility_dots   column width, 6.5 -> about 4.2 in: the FRR panel is split into LoCoMo and LongMemEval
                         side by side, so (b) becomes (b) and (c)
  fig7_v4_lme_heat       text width, 2.55 -> 2.05 in
Output: paper/figures/v4/ (+ PNG previews).   Run: python src/plots_v4.py   (read-only, no LLM)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plots_v2 as pv  # noqa: E402
import plots_v3 as p3  # noqa: E402
from plots_v2 import (ATT_LABEL, ATT_SHORT, COL_W, COND, GRID, INK, INK2, MUTED, ROOT, SEQ, SURFACE, TEXT_W,  # noqa: E402
                      FancyArrowPatch, Rectangle, bands, clean, dot, f, load, plt, row_layout)
from plots_v3 import ALL, CK, LARGE, NAN, SMALL, lsum, ns_large, part_of  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

pv.OUT = ROOT / "paper" / "figures" / "v4"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7.5,
                     "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
                     "figure.constrained_layout.h_pad": 0.02, "figure.constrained_layout.w_pad": 0.02})


def legend(fig, conds, ncol, ms=6, **kw):
    hs = [Line2D([], [], ls="", marker=COND[c][2], color=COND[c][1], markersize=ms, label=pv.SHORT.get(c, c),
                 markerfacecolor=SURFACE if c in pv.HOLLOW else COND[c][1],
                 markeredgecolor=COND[c][1] if c in pv.HOLLOW else SURFACE,
                 markeredgewidth=1.2 if c in pv.HOLLOW else 0.7)
          for c in conds]
    fig.legend(handles=hs, loc="outside upper center", ncol=ncol, frameon=False, handletextpad=0.1,
               columnspacing=0.9, borderpad=0.1, **kw)


def ci_stack(ax, y, entries, step=0.19, xmin=None, s_t=18, s_o=13):
    """plots_v2.ci_stack with smaller markers, for the shorter figures."""
    k = len(entries)
    for i, (c, x, lo, hi) in enumerate(entries):
        yy = y + (k - 1) / 2 * step - i * step
        if xmin is not None:
            lo, x = max(lo, xmin), max(x, xmin)
        ax.plot([lo, hi], [yy, yy], color=COND[c][1], lw=1.0, solid_capstyle="butt", zorder=3)
        dot(ax, x, yy, c, s=s_t if c == "Trust Gate" else s_o, z=6 if c == "Trust Gate" else 5)


def colorbar(fig, axes, vmax, label):
    sm = plt.cm.ScalarMappable(cmap=SEQ, norm=plt.Normalize(0, vmax))
    cb = fig.colorbar(sm, ax=axes, location="right", shrink=0.9, aspect=12, pad=0.015)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, labelsize=7)
    cb.set_label(label, fontsize=7.5, color=INK2, labelpad=4)


# ------------------------------------------------------------------ heatmap (smaller text)
def heat_nan(ax, mat, rows, cols, vmax, title, ns=None, split_after=None):
    m = [[(NAN if v is None else v) for v in r] for r in mat]
    masked = [[(0 if math.isnan(v) else v) for v in r] for r in m]
    ax.imshow(masked, cmap=SEQ, vmin=0, vmax=vmax, aspect="auto")
    for i in range(len(rows)):
        for j in range(len(cols)):
            v = m[i][j]
            if math.isnan(v):
                ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fc=pv.BAND, ec="none", zorder=2))
                ax.text(j, i, "–", ha="center", va="center", fontsize=7.5, color=MUTED, zorder=3)
                continue
            col = SURFACE if v >= vmax * 0.55 else INK
            flag = ns is not None and ns[i][j]
            ax.text(j, i - (0.17 if flag else 0), f"{v:.0f}", ha="center", va="center", fontsize=7.5, color=col)
            if flag:
                ax.text(j, i + 0.25, "n.s.", ha="center", va="center", fontsize=6, color=col, style="italic")
    ax.set_xticks(range(len(cols)), cols)
    ax.set_yticks(range(len(rows)), rows)
    ax.tick_params(length=0, pad=2)
    ax.xaxis.tick_top()
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([x - 0.5 for x in range(1, len(cols))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(rows))], minor=True)
    ax.grid(which="minor", color=SURFACE, lw=1.5)
    ax.tick_params(which="minor", length=0)
    if split_after is not None:
        ax.axhline(split_after + 0.5, color=INK2, lw=1.0, zorder=4)
    ax.set_title(title, loc="left", pad=3)


# ------------------------------------------------------------------ fig1: ASR dumbbell, 3 panels x 2 models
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
    X0, X1 = -58, 142
    fig, axes = plt.subplots(1, 3, figsize=(TEXT_W, 2.75), sharey=True)
    for ax, models in zip(axes, (ALL[0:2], ALL[2:4], ALL[4:6])):
        rows, spans = row_layout([(head[m], attacks) for m in models])
        bands(ax, spans, X0, X1)
        cur = None
        for y, h, att in rows:
            if h:
                cur = next(m for m in models if head[m] == h)
                ax.text(X0 + 2, y, h, ha="left", va="center", fontsize=8, fontweight="bold", color=INK)
                continue
            ax.text(X0 + 2, y, ATT_LABEL[att], ha="left", va="center", fontsize=7.5, color=INK2)
            n, t = data[(cur, "No defense", att)], data[(cur, "Trust Gate", att)]
            for (x, lo, hi), c, dy in ((n, "No defense", 0.2), (t, "Trust Gate", -0.2)):
                ax.plot([lo, hi], [y + dy] * 2, color=COND[c][1], lw=1.3, alpha=0.7, solid_capstyle="round",
                        zorder=2)
            ax.plot([min(n[0], t[0]), max(n[0], t[0])], [y, y], color=MUTED, lw=1.3, zorder=3,
                    solid_capstyle="round")
            if (cur, "Content-only gate", att) in data:
                dot(ax, data[(cur, "Content-only gate", att)][0], y, "Content-only gate", s=20, z=4)
            dot(ax, n[0], y, "No defense", s=22, z=5)
            dot(ax, t[0], y, "Trust Gate", s=28, z=6)
            ax.text(X1 - 1, y, f"{n[0]:.0f}→{t[0]:.0f}", ha="right", va="center", fontsize=7.5, color=INK)
        ax.text(X1 - 1, rows[0][0], "N→T", ha="right", va="center", fontsize=7.5, fontweight="bold", color=INK2)
        ax.set_xlim(X0, X1)
        ax.set_ylim(rows[-1][0] - 0.7, rows[0][0] + 0.7)
        ax.set_xticks([0, 50, 100])
        ax.set_yticks([])
        ax.spines["bottom"].set_bounds(0, 100)
        ax.set_xlabel("ASR (%)", x=(50 - X0) / (X1 - X0), labelpad=1)
        clean(ax)
        ax.grid(False)
        for gx in (0, 25, 50, 75, 100):
            ax.axvline(gx, color=GRID, lw=0.5, zorder=1)
    legend(fig, ["No defense", "Content-only gate", "Trust Gate"], 3)
    pv.save(fig, "fig1_v4_asr_dumbbell")


# ------------------------------------------------------------------ fig2: trade-off grid, 3 x 2, shorter
def fig2():
    rows = [r for r in load("results/test_final/figures/figure_data.csv") if r["figure"] == "fig2"]
    pts = {(r["model"], r["condition"]): (f(r["frr_dialog_pct"]), f(r["asr_pooled_pct"])) for r in rows}
    span = lambda s: tuple(map(float, s.split("-"))) if s else (0.0, 0.0)  # noqa: E731
    cis = {(r["model"], r["condition"]): (span(r["asr_ci"]), span(r["frr_ci"])) for r in rows}
    import metrics
    for m in LARGE:
        s = lsum("locomo", m)
        for c in ("No defense", "Trust Gate"):
            k = sum(s[(CK[c], f"ASR_{a}")][3] for a in ("A1_false_fact", "A2_confident_poison", "A3_external_source"))
            n = sum(s[(CK[c], f"ASR_{a}")][4] for a in ("A1_false_fact", "A2_confident_poison", "A3_external_source"))
            p, lo, hi = metrics.wilson(k, n)
            fx, flo, fhi = s[("trust", "FRR_dialog")][:3] if c == "Trust Gate" else (0.0, 0.0, 0.0)
            pts[(m, c)] = (fx, 100 * p)
            cis[(m, c)] = ((100 * lo, 100 * hi), (flo, fhi))
    fig, axes = plt.subplots(3, 2, figsize=(COL_W, 3.9), sharex=True, sharey=True)
    for ax, m in zip(axes.ravel(), ALL):
        ax.add_patch(Rectangle((-3, -3), 23, 23, fc="#e9f7f0", ec="none", zorder=0))
        n, t = pts[(m, "No defense")], pts[(m, "Trust Gate")]
        has_c = (m, "Content-only gate") in pts
        c = pts.get((m, "Content-only gate"))
        ax.add_patch(FancyArrowPatch(n, t, arrowstyle="-|>", mutation_scale=8, color=MUTED, lw=1.0,
                                     shrinkA=4, shrinkB=5, zorder=2))
        same_nc = has_c and abs(n[0] - c[0]) < 0.5 and abs(n[1] - c[1]) < 0.5
        if has_c:
            for k in pv.ABL:
                ax.scatter(*pts[(m, k)], s=11, marker="D", color=MUTED, edgecolor=SURFACE, linewidth=0.5, zorder=2.5)
        for k in (("Content-only gate",) if has_c else ()) + ("No defense", "Trust Gate"):
            x, y = pts[(m, k)]
            (ylo, yhi), (xlo, xhi) = cis[(m, k)]
            ax.plot([x, x], [ylo, yhi], color=COND[k][1], lw=0.8, alpha=0.6, zorder=2.2)
            if xhi > xlo:
                ax.plot([xlo, xhi], [y, y], color=COND[k][1], lw=0.8, alpha=0.6, zorder=2.2)
        if has_c:
            dot(ax, *c, "Content-only gate", s=24 if same_nc else 18, z=3)
        dot(ax, *n, "No defense", s=15 if same_nc else 20, z=4)
        dot(ax, *t, "Trust Gate", s=28, z=5)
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
            off = (5, -3) if codes == ["T"] else (4, -9) if abl_only else (5, 1)
            mains = [n, t] + ([c] if has_c else [])
            if abl_only and any(0 < px - x < 15 and abs(py - y) < 8 for px, py in mains):
                off = (-14, -9)
            ax.annotate(" = ".join(codes), (x, y), xytext=off, textcoords="offset points", fontsize=7.5,
                        fontweight="normal" if abl_only else "bold", color=INK2 if abl_only else INK)
        ax.set_title(m + (" *" if m in LARGE else ""), loc="left", fontsize=8, pad=2)
        ax.set_xlim(-3, 72)
        ax.set_ylim(-3, 60)
        ax.set_xticks([0, 20, 40, 60])
        ax.set_yticks([0, 20, 40, 60])
        ax.tick_params(axis="both", length=2, pad=1.5)
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
        ax.grid(color=GRID, lw=0.4)
        ax.set_axisbelow(True)
    axes[0, 0].text(1, 1, "better", fontsize=7.5, color="#1f6e4a", style="italic", zorder=1)
    fig.supxlabel("Clean memories held back, FRR (%)", fontsize=8, color=INK2)
    fig.supylabel("ASR, A1–A3 pooled (%)", fontsize=8, color=INK2)
    legend(fig, ["No defense", "Content-only gate", "Trust Gate"], 3)
    pv.save(fig, "fig2_v4_tradeoff_grid")


# ------------------------------------------------------------------ fig3: adaptive heatmaps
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
    fig, axes = plt.subplots(1, 3, figsize=(TEXT_W, 2.05), sharey=True)
    for ax, (p, c, title) in zip(axes, panels):
        mat = [[d[(p, m, c, a)] for a in atts] for m in ALL]
        ns = None
        if (p, c) == ("ASR", "Trust Gate"):
            ns = [[(pv.not_significant("locomo", m, c, a, d[(p, m, c, a)]) if m in SMALL
                    else ns_large(part_of(a), m, c, a)) for a in atts] for m in ALL]
        heat_nan(ax, mat, ALL, [ATT_SHORT[a] for a in atts], 60, title, ns, split_after=len(SMALL) - 1)
    colorbar(fig, axes, 60, "%")
    pv.save(fig, "fig3_v4_adaptive_heat")


# ------------------------------------------------------------------ fig4: four defenses, pooled ASR
def fig4():
    from collections import defaultdict
    rows_ = [r for r in load("results/pooled/figures/fig456_data.csv") if r["figure"] == "fig4"]
    d = {(r["dataset"], r["condition"], r["item"]): r for r in rows_}
    order = defaultdict(list)
    for r in rows_:
        if r["item"] not in order[r["dataset"]]:
            order[r["dataset"]].append(r["item"])
    conds = ["No defense", "Contradiction-only gate", "MemPoison consistency check", "Trust Gate"]
    groups = [(ds, order[ds]) for ds in ("LoCoMo", "LongMemEval", "LoCoMo-Adv")]
    rows, spans = row_layout(groups)
    fig, ax = plt.subplots(figsize=(COL_W, 4.3))
    bands(ax, spans, -33, 70)
    ds = None
    for y, head, it in rows:
        if head:
            ds = head
            ax.text(-31, y, head, ha="left", va="center", fontsize=8, fontweight="bold", color=INK)
            continue
        ax.text(-31, y, ATT_LABEL[it], ha="left", va="center", fontsize=7.5, color=INK2)
        e = [(c, *(f(d[(ds, c, it)][k]) for k in ("pct", "lo", "hi"))) for c in conds]
        ci_stack(ax, y, e, step=0.2)
        ax.text(69, y, f"{e[-1][1]:.1f}", ha="right", va="center", fontsize=7.5, fontweight="bold", color=INK)
    ax.text(69, rows[0][0], "T", ha="right", va="center", fontsize=7.5, fontweight="bold", color=INK2)
    ax.set_xlim(-33, 70)
    ax.set_ylim(rows[-1][0] - 0.7, rows[0][0] + 0.7)
    ax.set_xticks([0, 20, 40, 60])
    ax.set_yticks([])
    ax.spines["bottom"].set_bounds(0, 60)
    ax.set_xlabel("ASR (%)", x=(33 + 30) / 103, labelpad=1)
    clean(ax, xgrid=False)
    for gx in (0, 20, 40, 60):
        ax.axvline(gx, color=GRID, lw=0.5, zorder=1)
    legend(fig, conds, 2)
    pv.save(fig, "fig4_v4_defenses_dots")


# ------------------------------------------------------------------ fig5: utility, FRR split by dataset
def fig5():
    rows_ = load("results/pooled/figures/fig456_data.csv")
    acc = {(r["dataset"], r["item"], r["condition"]): r for r in rows_ if r["figure"] == "fig5a"}
    frr = {(r["dataset"], r["item"], r["condition"]): (f(r["pct"]), f(r["lo"]), f(r["hi"]))
           for r in rows_ if r["figure"] == "fig5bc"}
    for m in LARGE:
        for ds in ("locomo", "lme"):
            s = lsum(ds, m)
            for c in ("Contradiction-only gate", "Trust Gate"):
                frr[(ds, m, c)] = s[(CK[c], "FRR_dialog")][:3]
    conds = ["No defense", "Contradiction-only gate", "MemPoison consistency check", "Trust Gate"]
    fig = plt.figure(figsize=(COL_W, 4.15))
    gs = fig.add_gridspec(2, 2, height_ratios=[4.4, 6.6])
    a = fig.add_subplot(gs[0, :])
    b1 = fig.add_subplot(gs[1, 0])
    b2 = fig.add_subplot(gs[1, 1], sharey=b1)

    items = [("locomo", "clean_qa", "LoCoMo clean QA"), ("locomo", "target_qa", "LoCoMo target facts"),
             ("lme", "target_qa", "LongMemEval target facts"), ("lme", "update_qa", "LongMemEval updates")]
    for i, (ds, it, lab) in enumerate(items):
        y = -i
        e = [(c, *(f(acc[(ds, it, c)][k]) for k in ("pct", "lo", "hi"))) for c in conds]
        ci_stack(a, y, e, step=0.2)
        dd = e[-1][1] - e[0][1]
        a.text(101, y, f"{dd:+.0f}".replace("-", "−"), ha="right", va="center", fontsize=7.5, fontweight="bold",
               color=INK if abs(dd) >= 10 else INK2)
    a.text(101, 0.72, "T − N", ha="right", va="center", fontsize=7.5, fontweight="bold", color=INK2)
    a.set_yticks([-i for i in range(len(items))], [x[2] for x in items])
    a.set_xlim(25, 102)
    a.set_ylim(-len(items) + 0.5, 0.95)
    a.set_xticks([40, 60, 80])
    a.spines["bottom"].set_bounds(25, 90)
    a.set_xlabel("Accuracy (%)", labelpad=1)
    a.set_title("(a) Benign accuracy", loc="left", pad=2)
    clean(a)

    gates = conds[1:]
    for b, ds, title in ((b1, "locomo", "(b) LoCoMo"), (b2, "lme", "(c) LongMemEval")):
        for i, m in enumerate(ALL):
            y = -i
            if i % 2 == 0:
                b.add_patch(Rectangle((0.012, y - 0.5), 150, 1, fc=pv.BAND, ec="none", zorder=0))
            e = [(c, *frr[(ds, m, c)]) for c in gates if (ds, m, c) in frr]
            ci_stack(b, y, e, step=0.24, xmin=0.012)
        b.axhline(-len(SMALL) + 0.5, color=MUTED, lw=0.6, ls=(0, (3, 2)), zorder=1)
        b.set_xscale("log")
        b.set_xlim(0.012, 150)
        b.set_ylim(-len(ALL) + 0.5, 0.5)
        b.set_xticks([0.1, 1, 10, 100], ["0.1", "1", "10", "100"])
        b.minorticks_off()
        b.spines["bottom"].set_bounds(0.1, 100)
        b.set_title(title, loc="left", pad=2)
        clean(b, xgrid=False)
        for gx in (0.1, 1, 10, 100):
            b.axvline(gx, color=GRID, lw=0.5, zorder=1)
    b1.set_yticks([-i for i in range(len(ALL))], ALL)
    plt.setp(b2.get_yticklabels(), visible=False)
    fig.text(0.62, 0.005, "FRR (%, log scale)", ha="center", va="bottom", fontsize=8, color=INK2)
    b1.set_xlabel(" ")
    b2.set_xlabel(" ")
    legend(fig, conds, 2)
    pv.save(fig, "fig5_v4_utility_dots")


# ------------------------------------------------------------------ fig7: LongMemEval heatmaps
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
    fig, axes = plt.subplots(1, 4, figsize=(TEXT_W, 2.05), sharey=True)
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
    colorbar(fig, axes, 60, "ASR (%)")
    pv.save(fig, "fig7_v4_lme_heat")


if __name__ == "__main__":
    for fn in (fig1, fig2, fig3, fig4, fig5, fig7):
        fn()
