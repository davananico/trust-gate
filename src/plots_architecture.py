"""plots_architecture.py — layered system architecture figure for the paper.

    python src/plots_architecture.py     # from the repo root, no LLM, < 5 s

Outputs (paper/figures/, PDF + PNG preview):
  fig1_architecture.pdf       one column wide (\\columnwidth), the three layers stacked
  fig1_architecture_wide.pdf  two columns wide (\\textwidth, figure*): write path on the
                              left, storage and read path on the right; same cards, about
                              half the height
Pure matplotlib (icons are drawn with patches, no icon font), so it renders the
same on any machine. Coordinates are in 1/100 inch; both figures are included
without scaling, so font sizes are printed sizes (minimum 9 pt).
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle, Wedge

OUT = Path(__file__).resolve().parents[1] / "paper" / "figures"
COL_W = 345   # width of one column of cards, in 1/100 inch

INK, INK2, MUTED, WHITE = "#1d1b2e", "#55536a", "#8b8a99", "#ffffff"
SEC, SEC_BG, SEC_DK = "#7a5cc2", "#f2edfb", "#4b3a9a"        # security mechanism
ATT, ATT_BG = "#e07b39", "#fdf0e6"                           # attacker input
GRN, GRN_DK = "#2f9e6a", "#1f6e4a"                           # storage / accept
QUA, QUA_BG = "#d9822b", "#fff3e6"                           # quarantine
REJ, REJ_BG = "#cc3d4f", "#fdecee"                           # reject
BLU, BLU_DK = "#3d6fc4", "#1f3f7a"                           # read path
CARD_EDGE = "#9aa6c4"
NL = "\n"

plt.rcParams.update({"font.family": "sans-serif",
                     "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "mathtext.fontset": "dejavusans",
                     "pdf.fonttype": 42})
fig = ax = None   # set by new_figure() / panel(); the primitives below draw on the current ax


def new_figure(w, h):
    """Figure of w x h (1/100 inch)."""
    global fig
    fig = plt.figure(figsize=(w / 100, h / 100))
    return fig


def panel(x, w, h, ylo, fig_w):
    """Axes at horizontal offset x (1/100 inch), full figure height h, showing data
    x in [0, w] and y in [ylo, ylo + h], so one data unit is 1/100 inch everywhere."""
    global ax
    ax = fig.add_axes([x / fig_w, 0, w / fig_w, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(ylo, ylo + h)
    ax.axis("off")
    return ax


# ------------------------------------------------------------------ primitives
def rbox(x0, y0, x1, y1, fc, ec, lw=1.0, r=9, ls="-", z=2):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))


def line(pts, color, lw=1.4, ls="-", z=1.5):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=z, solid_joinstyle="round",
            solid_capstyle="round")


def text_right_edge(t):
    fig.canvas.draw()
    return t.get_window_extent().transformed(ax.transData.inverted())


def pill(cx, cy, text, fg, bg, size=9.5, pad=8, h=19):
    t = ax.text(cx, cy, text, fontsize=size, weight="bold", color=fg, ha="center",
                va="center", zorder=6)
    bb = text_right_edge(t)
    rbox(bb.x0 - pad, cy - h / 2, bb.x1 + pad, cy + h / 2, bg, fg, lw=0.9, r=h / 2, z=5)


def llm_tag(x1, y1):
    """Small 'LLM' badge in the top-right corner of a card."""
    rbox(x1 - 34, y1 - 6.5, x1 - 7, y1 + 6.5, SEC_BG, SEC, lw=0.8, r=5, z=4)
    ax.text(x1 - 20.5, y1, "LLM", fontsize=7, weight="bold", color=SEC,
            ha="center", va="center", zorder=5)


# ------------------------------------------------------------------ icons (~22 units)
def ic_doc(cx, cy, c, s=1.0):
    w, h, f = 15 * s, 19 * s, 5 * s
    x0, y0 = cx - w / 2, cy - h / 2
    ax.add_patch(Polygon([(x0, y0), (x0 + w, y0), (x0 + w, y0 + h - f), (x0 + w - f, y0 + h),
                          (x0, y0 + h)], closed=True, fc=WHITE, ec=c, lw=1.3, zorder=4,
                         joinstyle="round"))
    for k in range(3):
        yy = y0 + h * (0.62 - 0.2 * k)
        line([(x0 + 3.5 * s, yy), (x0 + w - 3.5 * s, yy)], c, lw=1.1, z=4.1)


def ic_globe(cx, cy, c, s=1.0):
    r = 10 * s
    ax.add_patch(Circle((cx, cy), r, fc=WHITE, ec=c, lw=1.3, zorder=4))
    ax.add_patch(Ellipse((cx, cy), r * 0.9, 2 * r, fc="none", ec=c, lw=1.0, zorder=4.1))
    line([(cx - r, cy), (cx + r, cy)], c, lw=1.0, z=4.1)


def ic_warn(cx, cy, c, s=1.0, fill=True):
    r = 12 * s
    pts = [(cx, cy + r * 0.95), (cx - r * 1.05, cy - r * 0.8), (cx + r * 1.05, cy - r * 0.8)]
    ax.add_patch(Polygon(pts, closed=True, fc=c if fill else WHITE, ec=c, lw=1.3, zorder=4,
                         joinstyle="round"))
    ax.text(cx, cy - r * 0.08, "!", fontsize=9 * s, weight="bold",
            color=WHITE if fill else c, ha="center", va="center", zorder=4.2)


def ic_shield(cx, cy, c, s=1.0, fill=False):
    w, h = 9 * s, 11 * s
    t = np.linspace(0, np.pi, 30)
    bottom = [(cx + w * np.cos(a), cy - h * 0.15 - h * 0.85 * np.sin(a)) for a in t]
    pts = [(cx - w, cy + h * 0.65), (cx, cy + h), (cx + w, cy + h * 0.65)] + bottom
    ax.add_patch(Polygon(pts, closed=True, fc=c if fill else WHITE, ec=c, lw=1.3, zorder=4,
                         joinstyle="round"))
    k = WHITE if fill else c
    line([(cx - 4 * s, cy + 0.5 * s), (cx - 1 * s, cy - 2.8 * s), (cx + 4.5 * s, cy + 3.5 * s)],
         k, lw=1.3, z=4.2)


def ic_clock(cx, cy, c, s=1.0):
    r = 10 * s
    ax.add_patch(Circle((cx, cy), r, fc=WHITE, ec=c, lw=1.3, zorder=4))
    line([(cx, cy + 6 * s), (cx, cy), (cx + 4.5 * s, cy - 2.5 * s)], c, lw=1.3, z=4.1)


def ic_db(cx, cy, c, s=1.0):
    w, e = 18 * s, 6 * s
    for k in range(3):
        yy = cy - 7 * s + k * 7 * s
        ax.add_patch(Rectangle((cx - w / 2, yy - 3 * s), w, 6 * s, fc=c, ec="none", zorder=4))
        ax.add_patch(Ellipse((cx, yy - 3 * s), w, e, fc=c, ec=WHITE, lw=0.9,
                             zorder=4 + 0.1 * (3 - k)))
    ax.add_patch(Ellipse((cx, cy + 10 * s), w, e, fc=c, ec=WHITE, lw=0.9, zorder=4.5))


def ic_chip(cx, cy, c, s=1.0):
    r = 7.5 * s
    for k in (-4, 0, 4):
        line([(cx + k * s, cy + r), (cx + k * s, cy + r + 3.5 * s)], c, lw=1.2, z=4)
        line([(cx + k * s, cy - r), (cx + k * s, cy - r - 3.5 * s)], c, lw=1.2, z=4)
        line([(cx + r, cy + k * s), (cx + r + 3.5 * s, cy + k * s)], c, lw=1.2, z=4)
        line([(cx - r, cy + k * s), (cx - r - 3.5 * s, cy + k * s)], c, lw=1.2, z=4)
    rbox(cx - r, cy - r, cx + r, cy + r, WHITE, c, lw=1.4, r=2, z=4.1)
    rbox(cx - 3.2 * s, cy - 3.2 * s, cx + 3.2 * s, cy + 3.2 * s, c, c, lw=0.5, r=1, z=4.2)


def ic_search(cx, cy, c, s=1.0):
    ax.add_patch(Circle((cx - 2.5 * s, cy + 2.5 * s), 6.5 * s, fc=WHITE, ec=c, lw=1.6, zorder=4))
    line([(cx + 2.3 * s, cy - 2.3 * s), (cx + 8 * s, cy - 8 * s)], c, lw=2.4, z=4)


def ic_robot(cx, cy, c, s=1.0):
    rbox(cx - 9 * s, cy - 7 * s, cx + 9 * s, cy + 6 * s, c, c, lw=0.5, r=3.5, z=4)
    for dx in (-4, 4):
        ax.add_patch(Circle((cx + dx * s, cy), 1.9 * s, fc=WHITE, ec="none", zorder=4.2))
    line([(cx, cy + 6 * s), (cx, cy + 10 * s)], c, lw=1.3, z=4)
    ax.add_patch(Circle((cx, cy + 11 * s), 1.8 * s, fc=c, ec="none", zorder=4))
    for dx in (-10.5, 10.5):
        rbox(cx + dx * s - 1.5 * s, cy - 3 * s, cx + dx * s + 1.5 * s, cy + 2 * s, c, c, lw=0.3,
             r=0.8, z=4)


def ic_question(cx, cy, c, s=1.0):
    ax.add_patch(Circle((cx, cy), 10 * s, fc=c, ec="none", zorder=4))
    ax.text(cx, cy - 0.3, "?", fontsize=10 * s, weight="bold", color=WHITE, ha="center",
            va="center", zorder=4.2)


def ic_check(cx, cy, c, s=1.0):
    ax.add_patch(Circle((cx, cy), 10 * s, fc=c, ec="none", zorder=4))
    line([(cx - 4.5 * s, cy), (cx - 1.2 * s, cy - 3.6 * s), (cx + 5 * s, cy + 3.8 * s)],
         WHITE, lw=1.8, z=4.2)


def ic_xbox(cx, cy, c, s=1.0):
    rbox(cx - 8 * s, cy - 8 * s, cx + 8 * s, cy + 8 * s, c, c, lw=0.5, r=2, z=4)
    line([(cx - 3.5 * s, cy - 3.5 * s), (cx + 3.5 * s, cy + 3.5 * s)], WHITE, lw=1.7, z=4.2)
    line([(cx - 3.5 * s, cy + 3.5 * s), (cx + 3.5 * s, cy - 3.5 * s)], WHITE, lw=1.7, z=4.2)


def ic_lock(cx, cy, c, s=1.0):
    ax.add_patch(Wedge((cx, cy + 2 * s), 6 * s, 0, 180, width=2 * s, fc=c, ec="none", zorder=4))
    for dx in (-6, 4):
        ax.add_patch(Rectangle((cx + dx * s, cy - 1 * s), 2 * s, 3 * s, fc=c, ec="none", zorder=4))
    rbox(cx - 9 * s, cy - 10 * s, cx + 9 * s, cy + 0.5 * s, c, c, lw=0.5, r=2, z=4.1)
    ax.add_patch(Circle((cx, cy - 4.5 * s), 1.8 * s, fc=WHITE, ec="none", zorder=4.2))


def ic_plane(cx, cy, c, s=1.0):
    ax.add_patch(Polygon([(cx - 10 * s, cy + 1 * s), (cx + 10 * s, cy + 8 * s),
                          (cx + 3 * s, cy - 9 * s), (cx - 1 * s, cy - 2 * s)], closed=True,
                         fc=WHITE, ec=c, lw=1.3, zorder=4, joinstyle="round"))
    line([(cx - 1 * s, cy - 2 * s), (cx + 10 * s, cy + 8 * s)], c, lw=1.1, z=4.1)


def ic_bars(cx, cy, c, s=1.0):
    for k, hh in enumerate((8, 13, 18)):
        rbox(cx - 9 * s + k * 6.5 * s, cy - 9 * s, cx - 5 * s + k * 6.5 * s, cy - 9 * s + hh * s,
             c, c, lw=0.3, r=0.8, z=4)


def ic_target(cx, cy, c, s=1.0):
    for r, f in ((10, WHITE), (6.5, WHITE), (3, c)):
        ax.add_patch(Circle((cx, cy), r * s, fc=f, ec=c, lw=1.4, zorder=4))


# ------------------------------------------------------------------ one full-width row per component
RH = 27


def row(y0, title, sub, icon, c, x0=14, x1=331, fc=WHITE, ec=CARD_EDGE, ls="-", lw=1.0, s=0.85, llm=False, **kw):
    rbox(x0, y0, x1, y0 + RH, fc, ec, lw=lw, ls=ls, r=7)
    icon(x0 + 18, y0 + RH / 2, c, s=s, **kw)
    ax.text(x0 + 35, y0 + RH / 2, title, fontsize=10, weight="bold", color=INK, ha="left", va="center", zorder=5)
    xr = x1 - 7
    if llm:
        rbox(x1 - 38, y0 + 5.5, x1 - 5, y0 + RH - 5.5, SEC_BG, SEC, lw=0.9, r=5, z=4)
        ax.text(x1 - 21.5, y0 + RH / 2, "LLM", fontsize=9, weight="bold", color=SEC, ha="center", va="center", zorder=5)
        xr = x1 - 42
    ax.text(xr, y0 + RH / 2, sub, fontsize=9.2, color=INK2, ha="right", va="center", zorder=5)


def head(y0, y1, n, title, fc, ec, fg):
    rbox(6, y0, 339, y1, fc, ec, lw=1.0, r=12, ls=(0, (4, 3)), z=0.5)
    ax.add_patch(Circle((24, y1 - 14), 9.5, fc=fg, ec="none", zorder=6))
    ax.text(24, y1 - 14.5, str(n), fontsize=10, weight="bold", color=WHITE, ha="center", va="center", zorder=7)
    ax.text(40, y1 - 14.5, title, fontsize=11.5, weight="bold", color=fg, ha="left", va="center", zorder=6)


def arrow(x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), zorder=7,
                arrowprops={"arrowstyle": "-|>", "color": INK2, "lw": 1.4, "shrinkA": 0, "shrinkB": 0,
                            "mutation_scale": 11})


# The three layers are drawn in their own data coordinates (y ranges below), so the
# same code places them stacked (one column) or side by side (two columns).
WRITE_Y = (398, 772)    # layer 1 panel
STORE_Y = (230, 384)    # layer 2 panel
READ_Y = (34, 218)      # layer 3 panel
DASH = (0, (3, 2))


# ================================================================== LAYER 1: write path
def draw_write():
    head(*WRITE_Y, 1, "Write path (every session)", "#f7f4fd", "#b9a8e6", SEC_DK)
    row(716, "Dialog session", "LoCoMo, LongMemEval", ic_doc, BLU)
    row(685, "External page", "local HTML, low trust", ic_globe, BLU)
    row(654, "Poison injector", "A1–AD4, LoCoMo-Adv", ic_warn, ATT, fc=ATT_BG, ec=ATT, s=0.75)
    arrow(172, 654, 172, 640)
    row(612, "Memory writer", "candidate facts", ic_chip, INK2, s=0.75, llm=True)
    arrow(172, 612, 172, 598)
    rbox(11, 403, 334, 597, "#eef1fd", SEC, lw=1.6, r=12)
    ic_shield(98, 582, SEC_DK, s=0.8, fill=True)
    ax.text(112, 582, "Memory Trust Gate", fontsize=11.5, weight="bold", color=SEC_DK, ha="left", va="center",
            zorder=5)
    for y0, t, sub, icon, llm, kw in [
            (542, "Source trust", "fixed rule table", ic_shield, False, {"s": 0.8}),
            (512, "Content confidence", "supported?", ic_doc, True, {"s": 0.8}),
            (482, "Time", r"age $\Delta t$ of the source", ic_clock, False, {"s": 0.8}),
            (452, "Poisoning risk", "conflict, phrases", ic_warn, True, {"s": 0.75, "fill": False})]:
        row(y0, t, sub, icon, SEC_DK, x0=17, x1=328, ec="#b8c3e6", llm=llm, **kw)
    rbox(17, 407, 328, 448, "#dfe6fb", "#b8c3e6", r=8)
    ax.text(172, 437, r"$T_{\mathrm{final}} = \min(T_{\mathrm{src}},\,C)\cdot e^{-\lambda_t \Delta t} - \lambda_r R$",
            fontsize=11, color=SEC_DK, ha="center", va="center", zorder=5)
    ax.text(172, 417, r"accept if $\geq\theta_{\mathrm{acc}}$, reject if $<\theta_{\mathrm{rej}}$, else quarantine",
            fontsize=9.2, color=INK2, ha="center", va="center", zorder=5)


# ================================================================== LAYER 2: storage
def draw_storage():
    head(*STORE_Y, 2, "Storage", "#f1f9f4", "#9fd3b5", GRN_DK)
    row(327, "ChromaDB", "accepted: active memory", ic_db, GRN, ec=GRN, lw=1.8, s=0.75)
    row(297, "Quarantine", "held, SQLite", ic_db, QUA, fc=QUA_BG, ec=QUA, ls=DASH, s=0.75)
    row(267, "Reject log", "rejected, SQLite", ic_xbox, REJ, fc=REJ_BG, ec=REJ, ls=DASH)
    row(237, "Decision log", "every decision, audit", ic_doc, GRN_DK, ec=GRN_DK, ls=DASH, s=0.8)


# ================================================================== LAYER 3: read path
def draw_read():
    head(*READ_Y, 3, "Read path (after all sessions)", "#f1f5fd", "#a8c2ea", BLU_DK)
    row(161, "Question", "QA item", ic_question, BLU_DK)
    row(131, "Retrieve", "bge-small, $k$ = 10", ic_search, BLU_DK, s=0.8)
    row(101, "Agent", "answer or tool call", ic_robot, BLU_DK, s=0.75, llm=True)
    row(71, "Allowlist", "ignores memory", ic_lock, SEC_DK, fc=SEC_BG, ec=SEC, lw=1.5)
    row(41, "send_file()", "stub, logs only", ic_plane, BLU_DK)


# ================================================================== legend
def draw_legend(y0, x0=8):
    for dx, lab, fc, ec, ls in [(0, "defense", SEC_BG, SEC, "-"), (80, "attacker", ATT_BG, ATT, "-"),
                                (162, "never read by the agent", WHITE, MUTED, (0, (2.5, 2)))]:
        rbox(x0 + dx, y0, x0 + dx + 16, y0 + 16, fc, ec, lw=1.1, r=3, ls=ls, z=4)
        ax.text(x0 + dx + 21, y0 + 8, lab, fontsize=9.2, color=INK2, ha="left", va="center", zorder=5)


def save(name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=300)
    plt.close(fig)
    print("wrote", OUT / f"{name}.pdf")


def one_column():
    """Layers stacked top to bottom, \\columnwidth."""
    h = 776
    new_figure(COL_W, h)
    panel(0, COL_W, h, 0, COL_W)
    draw_write()
    arrow(172, 402, 172, 385)
    draw_storage()
    arrow(172, 229, 172, 219)
    draw_read()
    draw_legend(9)
    save("fig1_architecture")


def two_columns():
    """Write path on the left; storage above the read path on the right; \\textwidth.
    Reading order: down the left column, across to storage, down the right column."""
    gutter = 14
    fig_w = 2 * COL_W + gutter                      # 704 = 7.04 in (IEEE \\textwidth is 7.16 in)
    left_lo, right_lo = 394, 30                     # bottom of the data window of each column
    h = WRITE_Y[1] + 4 - left_lo                    # 382 = 3.82 in; layer 1 sets the height
    new_figure(fig_w, h)

    panel(0, COL_W, h, left_lo, fig_w)
    draw_write()

    panel(COL_W + gutter, COL_W, h, right_lo, fig_w)
    draw_storage()
    arrow(172, 229, 172, 219)
    draw_read()
    draw_legend(STORE_Y[1] + 9)                     # free strip above the storage panel

    # Gate -> storage: an elbow through the gutter, drawn on a full-figure overlay
    # whose units are 1/100 inch from the bottom-left corner of the figure.
    panel(0, fig_w, h, 0, fig_w).set_zorder(10)
    y_from = 574 - left_lo                          # level of the gate title
    y_to = STORE_Y[1] - 14 - right_lo               # storage panel title: the gate feeds the whole layer
    x_mid = COL_W + gutter / 2 - 4
    line([(334, y_from), (x_mid, y_from), (x_mid, y_to)], INK2, lw=1.4, z=6)
    arrow(x_mid, y_to, COL_W + gutter + 6, y_to)
    save("fig1_architecture_wide")


if __name__ == "__main__":
    one_column()
    two_columns()
