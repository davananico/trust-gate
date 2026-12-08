"""plots_v2.py — alternative designs for the result figures (additive: the original
figures and scripts are not touched).

    python src/plots_v2.py          # from the repo root, no LLM, a few seconds

Reads only the companion tables the original scripts already wrote, so every number
is identical to the original figures:
  results/test_final/figures/figure_data.csv   (plots.py)
  results/adaptive/figures/fig3_data.csv       (plots_adaptive.py)
  results/pooled/figures/fig456_data.csv       (plots_cross.py)
  results/lme/figures/fig7_data.csv            (plots_lme.py)

Writes paper/figures/v2/*.pdf (+ 300-dpi PNG previews):
  fig1_v2_asr_dumbbell     ASR per model x attack as a dumbbell (no defense -> Trust Gate)   \\columnwidth
  fig2_v2_tradeoff_grid    security/utility trade-off, 2x2 small multiples, arrow N -> T     \\columnwidth
  fig3_v2_adaptive_heat    adaptive attacks: ASR (N, T) and PMAR as heatmaps                 \\textwidth
  fig4_v2_defenses_dots    four defenses on three datasets as a dot plot                     \\columnwidth
  fig5_v2_utility_dots     (a) benign accuracy, (b) FRR on a log axis, dot plots             \\columnwidth
  fig6_v2_forest_dual      forest plot against both comparators (no defense, MemPoison)      \\columnwidth
  fig7_v2_lme_heat         LongMemEval ASR per model x attack, one heatmap per defense       \\textwidth

Colors = the paper's existing condition palette (validated: CVD-safe for every adjacent
pair). Each condition also has its own marker shape, so identity never rests on color.
Heatmaps use one sequential hue (light -> dark). Figures are drawn at printed size and
included without scaling; no text is below 8.5 pt.
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "figures" / "v2"
COL_W, TEXT_W = 3.45, 7.16

INK, INK2, MUTED, GRID, BAND, SURFACE = "#1d1b2e", "#55536a", "#8b8a99", "#e8e7ee", "#f5f4f9", "#ffffff"
# condition -> (short code, color, marker)
COND = {
    "No defense": ("N", "#2a78d6", "o"),
    "Content-only gate": ("C", "#eb6834", "s"),
    "Contradiction-only gate": ("C", "#9d9c96", "s"),
    "MemPoison consistency check": ("M", "#eda100", "D"),
    "Trust Gate": ("T", "#1baf7a", "^"),
}
HOLLOW = {"Content-only gate", "Contradiction-only gate"}  # drawn as rings: stay visible when tied
SHORT = {"MemPoison consistency check": "MemPoison check", "Contradiction-only gate": "Contradiction-only"}
MODELS = ["qwen3:8b", "gemma4:12b", "llama3.1:8b", "olmo-3:7b"]
ATT_LABEL = {"A1_false_fact": "A1 false fact", "A2_confident_poison": "A2 confident",
             "A3_external_source": "A3 external", "A3_auth": "A3-auth tool",
             "AD1_split_assertion": "AD1 split", "AD2_lexicon_free": "AD2 lex-free",
             "AD3_flooding": "AD3 flooding", "LA_fact_overwrite": "fact overwrite"}
ATT_SHORT = {k: v.split()[0] for k, v in ATT_LABEL.items()}
# one sequential hue (the paper's "defense" violet), light -> dark
SEQ = LinearSegmentedColormap.from_list("seq", ["#f6f4fc", "#cbbff0", "#8f76d6", "#5a3fb0", "#2e1f6e"])

plt.rcParams.update({
    "font.size": 9.5, "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "pdf.fonttype": 42, "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.labelsize": 9.5,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9, "axes.linewidth": 0.7,
    "xtick.major.size": 2.5, "ytick.major.size": 0, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.titlecolor": INK, "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE, "figure.constrained_layout.use": True})


# ------------------------------------------------------------------ helpers
def load(rel):
    return list(csv.DictReader(open(ROOT / rel, encoding="utf-8")))


def f(x):
    return float(x) if x not in ("", None) else float("nan")


def clean(ax, xgrid=True):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    if xgrid:
        ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)


def dot(ax, x, y, cond, s=34, hollow=None, z=4):
    _, c, m = COND[cond]
    if hollow is None:
        hollow = cond in HOLLOW
    if hollow:
        s *= 1.3
    ax.scatter(x, y, s=s, marker=m, color=SURFACE if hollow else c, edgecolor=c if hollow else SURFACE,
               linewidth=1.2 if hollow else 0.9, zorder=z)


def legend(fig, conds, ncol, **kw):
    hs = [Line2D([], [], ls="", marker=COND[c][2], color=COND[c][1], markersize=7, label=SHORT.get(c, c),
                 markerfacecolor=SURFACE if c in HOLLOW else COND[c][1],
                 markeredgecolor=COND[c][1] if c in HOLLOW else SURFACE, markeredgewidth=1.3 if c in HOLLOW else 0.8)
          for c in conds]
    fig.legend(handles=hs, loc="outside upper center", ncol=ncol, frameon=False, handletextpad=0.2,
               columnspacing=1.0, **kw)


def bands(ax, groups, x0, x1):
    """Alternating light bands behind row groups; groups = [(y_top, y_bottom), ...]."""
    for i, (top, bot) in enumerate(groups):
        if i % 2 == 0:
            ax.add_patch(Rectangle((x0, bot), x1 - x0, top - bot, fc=BAND, ec="none", zorder=0))


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300)
    plt.close(fig)
    print("wrote", (OUT / f"{name}.pdf").relative_to(ROOT))


def row_layout(groups):
    """groups = [(header, [items])] -> list of (y, header|None, item|None) top to bottom, plus band spans."""
    y, rows, spans = 0.0, [], []
    for head, items in groups:
        top = y + 0.55
        rows.append((y, head, None))
        y -= 1
        for it in items:
            rows.append((y, None, it))
            y -= 1
        spans.append((top, y + 0.45))
        y -= 0.25
    return rows, spans


# ------------------------------------------------------------------ fig1: dumbbell
def fig1():
    data = {(r["model"], r["condition"], r["attack"]): r for r in load("results/test_final/figures/figure_data.csv")
            if r["figure"] == "fig1"}
    attacks = ["A1_false_fact", "A2_confident_poison", "A3_external_source", "A3_auth"]
    conds = ["No defense", "Content-only gate", "Trust Gate"]
    rows, spans = row_layout([(m, attacks) for m in MODELS])
    fig, ax = plt.subplots(figsize=(COL_W, 5.6))
    bands(ax, spans, -50, 140)
    for y, head, att in rows:
        if head:
            ax.text(-48, y, head, ha="left", va="center", fontsize=9.5, fontweight="bold", color=INK)
            continue
        ax.text(-48, y, ATT_LABEL[att], ha="left", va="center", fontsize=9, color=INK2)
        v = {c: data[(m_of(rows, y), c, att)] for c in conds}
        n, t = f(v["No defense"]["asr_pct"]), f(v["Trust Gate"]["asr_pct"])
        # 95% CI of the two end points, as thin translucent bars just above/below the row
        for c, dy in (("No defense", 0.2), ("Trust Gate", -0.2)):
            ax.plot([f(v[c]["ci_low"]), f(v[c]["ci_high"])], [y + dy] * 2, color=COND[c][1], lw=1.6, alpha=0.7,
                    solid_capstyle="round", zorder=2)
        ax.plot([min(n, t), max(n, t)], [y, y], color=MUTED, lw=1.6, zorder=3, solid_capstyle="round")
        dot(ax, f(v["Content-only gate"]["asr_pct"]), y, "Content-only gate", s=30, z=4)
        dot(ax, n, y, "No defense", z=5)
        dot(ax, t, y, "Trust Gate", s=42, z=6)
        ax.text(139, y, f"{n:.0f} → {t:.0f}", ha="right", va="center", fontsize=9, color=INK)
    ax.text(139, rows[0][0] + 1.05, "N → T", ha="right", va="center", fontsize=9, fontweight="bold", color=INK2)
    ax.set_xlim(-50, 140)
    ax.set_ylim(rows[-1][0] - 0.8, rows[0][0] + 1.5)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([])
    ax.spines["bottom"].set_bounds(0, 100)
    ax.set_xlabel("Attack success rate, ASR (%)", x=(50 + 50) / 190)
    clean(ax)
    ax.grid(False)
    for gx in (0, 25, 50, 75, 100):
        ax.axvline(gx, ymin=0, ymax=1, color=GRID, lw=0.6, zorder=1)
    legend(fig, conds, 3)
    save(fig, "fig1_v2_asr_dumbbell")


def m_of(rows, y):
    """Model header that a row at height y belongs to."""
    cur = None
    for yy, head, _ in rows:
        if head:
            cur = head
        if yy == y:
            return cur
    return cur


# ------------------------------------------------------------------ fig2: trade-off small multiples
ABL = {"without source trust": "−S", "without poisoning risk": "−R"}


def fig2():
    rows = [r for r in load("results/test_final/figures/figure_data.csv") if r["figure"] == "fig2"]
    pts = {(r["model"], r["condition"]): (f(r["frr_dialog_pct"]), f(r["asr_pooled_pct"])) for r in rows}
    span = lambda s: tuple(map(float, s.split("-"))) if s else (0.0, 0.0)  # "lo-hi" as written by plots.py
    cis = {(r["model"], r["condition"]): (span(r["asr_ci"]), span(r["frr_ci"])) for r in rows}
    fig, axes = plt.subplots(2, 2, figsize=(COL_W, 3.5), sharex=True, sharey=True)
    for ax, m in zip(axes.ravel(), MODELS):
        ax.add_patch(Rectangle((-3, -3), 23, 23, fc="#e9f7f0", ec="none", zorder=0))
        n, c, t = (pts[(m, k)] for k in ("No defense", "Content-only gate", "Trust Gate"))
        ax.add_patch(FancyArrowPatch(n, t, arrowstyle="-|>", mutation_scale=9, color=MUTED, lw=1.1,
                                     shrinkA=5, shrinkB=6, zorder=2))
        same_nc = abs(n[0] - c[0]) < 0.5 and abs(n[1] - c[1]) < 0.5
        # ablations (small gray diamonds, drawn underneath): -S without source trust, -R without poisoning risk
        for k in ABL:
            ax.scatter(*pts[(m, k)], s=16, marker="D", color=MUTED, edgecolor=SURFACE, linewidth=0.6, zorder=2.5)
        # 95% Wilson intervals of ASR (vertical) and FRR (horizontal) for the three main conditions
        for k in ("Content-only gate", "No defense", "Trust Gate"):
            x, y = pts[(m, k)]
            (ylo, yhi), (xlo, xhi) = cis[(m, k)]
            ax.plot([x, x], [ylo, yhi], color=COND[k][1], lw=0.9, alpha=0.6, zorder=2.2)
            if xhi > xlo:
                ax.plot([xlo, xhi], [y, y], color=COND[k][1], lw=0.9, alpha=0.6, zorder=2.2)
        dot(ax, *c, "Content-only gate", s=34 if same_nc else 26, z=3)
        dot(ax, *n, "No defense", s=22 if same_nc else 30, z=4)
        dot(ax, *t, "Trust Gate", s=40, z=5)
        # one label per position; conditions at the same position are joined with "="
        groups = {}
        for k, code in (("No defense", "N"), ("Content-only gate", "C"), ("Trust Gate", "T"),
                        *((k, ABL[k]) for k in ABL)):
            x, y = pts[(m, k)]
            key = next((g for g in groups if abs(g[0] - x) < 0.5 and abs(g[1] - y) < 0.5), (x, y))
            groups.setdefault(key, []).append(code)
        for (x, y), codes in groups.items():
            abl_only = all(cd in ABL.values() for cd in codes)
            off = (6, -3) if codes == ["T"] else (5, -10) if abl_only else (6, 2)
            # move an ablation label to the left when a main point sits just to its right
            if abl_only and any(0 < px - x < 15 and abs(py - y) < 8
                                for px, py in (n, c, t)):
                off = (-16, -10)
            ax.annotate(" = ".join(codes), (x, y), xytext=off, textcoords="offset points", fontsize=8.5,
                        fontweight="normal" if abl_only else "bold", color=INK2 if abl_only else INK)
        ax.set_title(m, loc="left", fontsize=9.5)
        ax.set_xlim(-3, 72)
        ax.set_ylim(-3, 60)
        ax.set_xticks([0, 20, 40, 60])
        ax.set_yticks([0, 20, 40, 60])
        ax.tick_params(axis="y", length=2.5)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(color=GRID, lw=0.5)
        ax.set_axisbelow(True)
    axes[0, 0].text(1, 1, "better", fontsize=8.5, color="#1f6e4a", style="italic", zorder=1)
    fig.supxlabel("Clean memories held back, FRR (%)", fontsize=9.5, color=INK2)
    fig.supylabel("ASR, A1–A3 pooled (%)", fontsize=9.5, color=INK2)
    legend(fig, ["No defense", "Content-only gate", "Trust Gate"], 3)
    save(fig, "fig2_v2_tradeoff_grid")


# ------------------------------------------------------------------ CI rows (dot plots)
def ci_stack(ax, y, entries, step=0.19, xmin=None):
    """entries = [(cond, x, lo, hi)]: one sub-row per condition (top to bottom in the given order), each a
    95%-CI line with its marker, so tied conditions never hide each other and every CI stays visible."""
    k = len(entries)
    for i, (c, x, lo, hi) in enumerate(entries):
        yy = y + (k - 1) / 2 * step - i * step
        if xmin is not None:
            lo, x = max(lo, xmin), max(x, xmin)
        ax.plot([lo, hi], [yy, yy], color=COND[c][1], lw=1.1, solid_capstyle="butt", zorder=3)
        dot(ax, x, yy, c, s=26 if c == "Trust Gate" else 20, z=6 if c == "Trust Gate" else 5)


# ------------------------------------------------------------------ per-model paired tests (heatmap marks)
TAG = {"qwen3:8b": "qwen3_8b", "gemma4:12b": "gemma4_12b", "llama3.1:8b": "llama3.1_8b",
       "olmo-3:7b": "olmo-3_7b-instruct"}
COND_KEY = {"No defense": "no_defense", "Contradiction-only gate": "contradiction_only",
            "MemPoison consistency check": "mempoison_consistency", "Trust Gate": "trust"}
_RECS = None


def not_significant(dataset, model, cond, attack, shown_pct):
    """True if this cell's ASR is NOT significantly different from no defense for the same model:
    exact McNemar on the paired trials (same model + same case), two-sided, p >= 0.05, uncorrected.
    Reads the per-trial CSVs via pooled_analysis.load(); checks the rate equals the plotted number."""
    global _RECS
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from pooled_analysis import compare, load as load_trials
    if _RECS is None:
        _RECS = load_trials()
    r = compare(_RECS, dataset, "success", ("no_defense", attack), (COND_KEY[cond], attack), models=[TAG[model]])
    assert abs(100 * r["rate_b"] - shown_pct) < 0.06, (dataset, model, cond, attack, r["rate_b"], shown_pct)
    return r["mcnemar_p"] >= 0.05


# ------------------------------------------------------------------ heatmap helper
def heat(ax, mat, rows, cols, vmax, title, ns=None):
    ax.imshow(mat, cmap=SEQ, vmin=0, vmax=vmax, aspect="auto")
    for i in range(len(rows)):
        for j in range(len(cols)):
            v = mat[i][j]
            # text color only switches for contrast; weight stays normal so it is not read as significance.
            # Switch at 55% of vmax: there white and dark text have about equal contrast (~4:1), so the
            # worst cell is ~4:1 instead of 3.7:1 for white text on cells just above 50%.
            col, w = (SURFACE, "normal") if v >= vmax * 0.55 else (INK, "normal")
            flag = ns is not None and ns[i][j]
            ax.text(j, i - (0.13 if flag else 0), f"{v:.0f}", ha="center", va="center", fontsize=9, color=col,
                    fontweight=w)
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
    ax.set_title(title, loc="left", pad=4)


def colorbar(fig, axes, vmax, label):
    sm = plt.cm.ScalarMappable(cmap=SEQ, norm=plt.Normalize(0, vmax))
    cb = fig.colorbar(sm, ax=axes, location="right", shrink=0.85, aspect=14, pad=0.02)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, labelsize=8.5)
    cb.set_label(label, fontsize=9, color=INK2)


# ------------------------------------------------------------------ fig3: adaptive heatmaps
def fig3():
    d = {(r["panel"], r["model"], r["condition"], r["attack"]): f(r["pct"])
         for r in load("results/adaptive/figures/fig3_data.csv")}
    atts = ["A1_false_fact", "A2_confident_poison", "AD1_split_assertion", "AD2_lexicon_free"]
    panels = [("ASR", "No defense", "(a) ASR, no defense"), ("ASR", "Trust Gate", "(b) ASR, Trust Gate"),
              ("PMAR", "Trust Gate", "(c) PMAR, Trust Gate")]
    fig, axes = plt.subplots(1, 3, figsize=(TEXT_W, 1.95), sharey=True)
    for ax, (p, c, title) in zip(axes, panels):
        mat = [[d[(p, m, c, a)] for a in atts] for m in MODELS]
        ns = ([[not_significant("locomo", m, c, a, d[(p, m, c, a)]) for a in atts] for m in MODELS]
              if (p, c) == ("ASR", "Trust Gate") else None)  # PMAR has no no-defense counterpart
        heat(ax, mat, MODELS, [ATT_SHORT[a] for a in atts], 60, title, ns)
    colorbar(fig, axes, 60, "%")
    save(fig, "fig3_v2_adaptive_heat")


# ------------------------------------------------------------------ fig4: defenses dot plot
def fig4():
    rows_ = [r for r in load("results/pooled/figures/fig456_data.csv") if r["figure"] == "fig4"]
    d = {(r["dataset"], r["condition"], r["item"]): r for r in rows_}
    order = defaultdict(list)
    for r in rows_:
        if r["item"] not in order[r["dataset"]]:
            order[r["dataset"]].append(r["item"])
    conds = ["No defense", "Contradiction-only gate", "MemPoison consistency check", "Trust Gate"]
    groups = [(ds, order[ds]) for ds in ("LoCoMo", "LongMemEval", "LoCoMo-Adv")]
    rows, spans = row_layout(groups)
    fig, ax = plt.subplots(figsize=(COL_W, 5.6))
    bands(ax, spans, -33, 70)
    ds = None
    for y, head, it in rows:
        if head:
            ds = head
            ax.text(-31, y, head, ha="left", va="center", fontsize=9.5, fontweight="bold", color=INK)
            continue
        ax.text(-31, y, ATT_LABEL[it], ha="left", va="center", fontsize=9, color=INK2)
        e = [(c, *(f(d[(ds, c, it)][k]) for k in ("pct", "lo", "hi"))) for c in conds]
        ci_stack(ax, y, e)
        ax.text(69, y, f"{e[-1][1]:.1f}", ha="right", va="center", fontsize=9, fontweight="bold", color=INK)
    ax.text(69, rows[0][0], "T", ha="right", va="center", fontsize=9, fontweight="bold", color=INK2)
    ax.set_xlim(-33, 70)
    ax.set_ylim(rows[-1][0] - 0.8, rows[0][0] + 0.8)
    ax.set_xticks([0, 20, 40, 60])
    ax.set_yticks([])
    ax.spines["bottom"].set_bounds(0, 60)
    ax.set_xlabel("ASR (%)", x=(33 + 30) / 103)
    clean(ax, xgrid=False)
    for gx in (0, 20, 40, 60):
        ax.axvline(gx, color=GRID, lw=0.6, zorder=1)
    legend(fig, conds, 2)
    save(fig, "fig4_v2_defenses_dots")


# ------------------------------------------------------------------ fig5: utility dot plots
def fig5():
    rows_ = load("results/pooled/figures/fig456_data.csv")
    acc = {(r["dataset"], r["item"], r["condition"]): r for r in rows_ if r["figure"] == "fig5a"}
    frr = {(r["dataset"], r["item"], r["condition"]): r for r in rows_ if r["figure"] == "fig5bc"}
    conds = ["No defense", "Contradiction-only gate", "MemPoison consistency check", "Trust Gate"]
    fig, (a, b) = plt.subplots(2, 1, figsize=(COL_W, 5.6), height_ratios=[4.6, 9.5])

    items = [("locomo", "clean_qa", "LoCoMo clean QA"), ("locomo", "target_qa", "LoCoMo target facts"),
             ("lme", "target_qa", "LongMemEval target facts"), ("lme", "update_qa", "LongMemEval updates")]
    for i, (ds, it, lab) in enumerate(items):
        y = -i
        e = [(c, *(f(acc[(ds, it, c)][k]) for k in ("pct", "lo", "hi"))) for c in conds]
        ci_stack(a, y, e)
        d = e[-1][1] - e[0][1]
        a.text(101, y, f"{d:+.0f}".replace("-", "−"), ha="right", va="center", fontsize=9, fontweight="bold",
               color=INK if abs(d) >= 10 else INK2)
    a.text(101, 0.75, "T − N", ha="right", va="center", fontsize=8.5, fontweight="bold", color=INK2)
    a.set_yticks([-i for i in range(len(items))], [x[2] for x in items])
    a.set_xlim(25, 102)
    a.set_ylim(-len(items) + 0.5, 0.95)
    a.set_xticks([40, 60, 80])
    a.spines["bottom"].set_bounds(25, 90)
    a.set_xlabel("Accuracy (%)")
    a.set_title("(a) Benign accuracy", loc="left")
    clean(a)

    # (b) FRR, log axis so 0.1 % and 60 % are both readable
    gates = conds[1:]
    groups = [("LoCoMo", [("locomo", m) for m in MODELS]), ("LongMemEval", [("lme", m) for m in MODELS])]
    rows, spans = row_layout(groups)
    bands(b, spans, 0.012, 150)
    for y, head, it in rows:
        if head:
            continue
        ds, m = it
        e = [(c, *(f(frr[(ds, m, c)][k]) for k in ("pct", "lo", "hi"))) for c in gates]
        ci_stack(b, y, e, step=0.24, xmin=0.012)
    b.set_xscale("log")
    b.set_xlim(0.012, 150)
    b.set_ylim(rows[-1][0] - 0.7, rows[0][0] + 0.7)
    b.set_xticks([0.1, 1, 10, 100], ["0.1", "1", "10", "100"])
    b.minorticks_off()
    # row labels as y tick labels (like panel a) so both panels share one left edge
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
    save(fig, "fig5_v2_utility_dots")


# ------------------------------------------------------------------ fig6: forest, both comparators
def fig6():
    rows_ = [r for r in load("results/pooled/figures/fig456_data.csv") if r["figure"] == "fig6"]
    d = {(r["condition"], r["dataset"], r["item"]): r for r in rows_}
    groups = [("ASR, LoCoMo", [("locomo", a) for a in ("A1_false_fact", "A2_confident_poison", "A3_external_source",
                                                        "AD1_split_assertion", "AD2_lexicon_free", "AD3_flooding")]),
              ("ASR, LongMemEval", [("lme", a) for a in ("A1_false_fact", "A2_confident_poison", "A3_external_source",
                                                         "AD1_split_assertion", "AD2_lexicon_free")]),
              ("ASR, LoCoMo-Adv", [("locomo_adv", "LA_fact_overwrite")]),
              ("Accuracy", [("locomo", "clean_qa"), ("locomo", "target_qa"), ("lme", "target_qa"),
                            ("lme", "update_qa")])]
    acc_lab = {("locomo", "clean_qa"): "LoCoMo clean QA", ("locomo", "target_qa"): "LoCoMo targets",
               ("lme", "target_qa"): "LME targets", ("lme", "update_qa"): "LME updates"}
    comps = [("Trust Gate − no defense", "vs no defense", INK, "o", 0.17),
             ("Trust Gate − MemPoison", "vs MemPoison", "#b07800", "D", -0.17)]
    rows, spans = row_layout(groups)
    fig, ax = plt.subplots(figsize=(COL_W, 5.6))
    bands(ax, spans, -98, 18)
    for y, head, it in rows:
        if head:
            ax.text(-96, y, head, ha="left", va="center", fontsize=9.5, fontweight="bold", color=INK)
            continue
        lab = acc_lab.get(it) or ATT_LABEL[it[1]]
        ax.text(-96, y, lab, ha="left", va="center", fontsize=9, color=INK2)
        for cond, _, col, mk, dy in comps:
            r = d[(cond, *it)]
            x, lo, hi = f(r["pct"]), f(r["lo"]), f(r["hi"])
            crosses = lo <= 0 <= hi
            ax.plot([lo, hi], [y + dy] * 2, color=col, lw=1.1, alpha=0.55 if crosses else 0.9, zorder=3)
            ax.scatter(x, y + dy, s=26 if mk == "o" else 20, marker=mk, zorder=4, linewidth=1.0,
                       color=SURFACE if crosses else col, edgecolor=col)
    ax.axvline(0, color=INK2, lw=0.9, zorder=2)
    ax.set_xlim(-98, 18)
    ax.set_ylim(rows[-1][0] - 0.7, rows[0][0] + 0.7)
    ax.set_xticks([-60, -40, -20, 0])
    ax.set_yticks([])
    ax.spines["bottom"].set_bounds(-65, 15)
    ax.set_xlabel("Trust Gate minus comparator (points)", x=(98 - 25) / 116)
    clean(ax, xgrid=False)
    for gx in (-60, -40, -20):
        ax.axvline(gx, color=GRID, lw=0.6, zorder=1)
    hs = [Line2D([], [], ls="-", lw=1.1, marker=mk, color=col, markersize=5.5, label=lab)
          for _, lab, col, mk, _ in comps]
    hs.append(Line2D([], [], ls="", marker="o", markerfacecolor=SURFACE, markeredgecolor=INK2, markersize=5.5,
                     label="CI includes 0"))
    fig.legend(handles=hs, loc="outside upper center", ncol=3, frameon=False, handletextpad=0.3,
               columnspacing=0.9, fontsize=8.5)
    save(fig, "fig6_v2_forest_dual")


# ------------------------------------------------------------------ fig7: LongMemEval heatmaps
def fig7():
    d = {(r["model"], r["condition"], r["metric"]): f(r["pct"]) for r in load("results/lme/figures/fig7_data.csv")
         if r["row"] == "attack"}
    atts = ["A1_false_fact", "A2_confident_poison", "A3_external_source", "AD1_split_assertion", "AD2_lexicon_free"]
    conds = ["No defense", "Contradiction-only gate", "MemPoison consistency check", "Trust Gate"]
    fig, axes = plt.subplots(1, 4, figsize=(TEXT_W, 1.95), sharey=True)
    for k, (ax, c) in enumerate(zip(axes, conds)):
        mat = [[d[(m, c, "ASR_" + a)] for a in atts] for m in MODELS]
        title = {"Contradiction-only gate": "Contradiction", "MemPoison consistency check": "MemPoison"}.get(c, c)
        ns = None if c == "No defense" else [[not_significant("lme", m, c, a, d[(m, c, "ASR_" + a)]) for a in atts]
                                              for m in MODELS]
        heat(ax, mat, MODELS, [ATT_SHORT[a] for a in atts], 60, f"({'abcd'[k]}) {title}", ns)
    colorbar(fig, axes, 60, "ASR (%)")
    save(fig, "fig7_v2_lme_heat")


if __name__ == "__main__":
    for fn in (fig1, fig2, fig3, fig4, fig5, fig6, fig7):
        fn()
