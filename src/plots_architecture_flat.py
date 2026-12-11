"""plots_architecture_flat.py — short, full-width version of the architecture figure (Fig. 1).

    python src/plots_architecture_flat.py     # from the repo root, no LLM, < 5 s

Output: paper/figures/fig1_architecture_flat.pdf (+ PNG preview), 7.16 in wide (IEEE \\textwidth),
about 2.2 in tall. Same cards, icons and colors as src/plots_architecture.py, laid out left to right:
(1) write path = inputs and writer, then the Memory Trust Gate; (2) storage; (3) read path.
Each card holds a bold title and a smaller second line instead of one long line, so the columns
can be narrow. Included without scaling, so font sizes are printed sizes (7.5 pt minimum).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plots_architecture as pa  # noqa: E402
from plots_architecture import (ATT, ATT_BG, BLU, BLU_DK, GRN, GRN_DK, INK, INK2, MUTED, QUA, QUA_BG,  # noqa: E402
                                REJ, REJ_BG, SEC, SEC_BG, SEC_DK, WHITE, Circle, ic_chip, ic_clock, ic_db,
                                ic_doc, ic_globe, ic_lock, ic_plane, ic_question, ic_robot, ic_search,
                                ic_shield, ic_warn, ic_xbox)

FIG_W, H = 716, 226
RH, PITCH = 27, 30          # card height and vertical pitch
DASH = (0, (3, 2))
CARD_EDGE = "#9aa6c4"


def card(x0, x1, top, title, sub, icon, c, fc=WHITE, ec=CARD_EDGE, ls="-", lw=1.0, s=0.62, llm=False, **kw):
    """Card whose top edge is at `top`: icon, bold title, smaller second line, optional LLM badge."""
    y0 = top - RH
    pa.rbox(x0, y0, x1, top, fc, ec, lw=lw, ls=ls, r=6)
    icon(x0 + 13, y0 + RH / 2, c, s=s, **kw)
    pa.ax.text(x0 + 25, y0 + RH * 0.68, title, fontsize=8.5, weight="bold", color=INK, ha="left",
               va="center", zorder=5)
    pa.ax.text(x0 + 25, y0 + RH * 0.29, sub, fontsize=7.5, color=INK2, ha="left", va="center", zorder=5)
    if llm:
        yc = y0 + RH * 0.68
        pa.rbox(x1 - 31, yc - 6, x1 - 5, yc + 6, SEC_BG, SEC, lw=0.8, r=4, z=4)
        pa.ax.text(x1 - 18, yc, "LLM", fontsize=7, weight="bold", color=SEC, ha="center", va="center", zorder=5)
    return y0


def frame(x0, x1, n, title, fc, ec, fg):
    pa.rbox(x0, 4, x1, H - 4, fc, ec, lw=1.0, r=10, ls=(0, (4, 3)), z=0.5)
    yc = H - 17
    pa.ax.add_patch(Circle((x0 + 15, yc), 8, fc=fg, ec="none", zorder=6))
    pa.ax.text(x0 + 15, yc - 0.5, str(n), fontsize=8.5, weight="bold", color=WHITE, ha="center", va="center",
               zorder=7)
    pa.ax.text(x0 + 28, yc - 0.5, title, fontsize=9.5, weight="bold", color=fg, ha="left", va="center", zorder=6)


def arrow(x0, y0, x1, y1):
    pa.ax.annotate("", xy=(x1, y1), xytext=(x0, y0), zorder=7,
                   arrowprops={"arrowstyle": "-|>", "color": INK2, "lw": 1.2, "shrinkA": 0, "shrinkB": 0,
                               "mutation_scale": 9})


def legend(x0, y0):
    items = [(0, 32, "defense", SEC_BG, SEC, "-"), (0, 16, "attacker", ATT_BG, ATT, "-"),
             (0, 0, "never read by the agent", WHITE, MUTED, (0, (2.5, 2)))]
    for dx, dy, lab, fc, ec, ls in items:
        pa.rbox(x0 + dx, y0 + dy, x0 + dx + 12, y0 + dy + 12, fc, ec, lw=1.0, r=2.5, ls=ls, z=4)
        pa.ax.text(x0 + dx + 17, y0 + dy + 6, lab, fontsize=7.5, color=INK2, ha="left", va="center", zorder=5)


def main():
    pa.new_figure(FIG_W, H)
    pa.panel(0, FIG_W, H, 0, FIG_W)
    top0 = H - 32                                    # top of the first card row

    # ---------------------------------------------------------- (1) write path: inputs, writer, gate
    frame(4, 384, 1, "Write path (every session)", "#f7f4fd", "#b9a8e6", SEC_DK)
    xi0, xi1 = 12, 160
    card(xi0, xi1, top0, "Dialog session", "LoCoMo, LongMemEval", ic_doc, BLU)
    card(xi0, xi1, top0 - PITCH, "External page", "local HTML, low trust", ic_globe, BLU)
    card(xi0, xi1, top0 - 2 * PITCH, "Poison injector", "A1–AD4, LoCoMo-Adv", ic_warn, ATT, fc=ATT_BG, ec=ATT,
         s=0.55)
    wtop = top0 - 3 * PITCH - 16
    arrow((xi0 + xi1) / 2, top0 - 2 * PITCH - RH, (xi0 + xi1) / 2, wtop)
    wy0 = card(xi0, xi1, wtop, "Memory writer", "candidate facts", ic_chip, INK2, s=0.55, llm=True)
    pa.ax.text(xi0 + 4, wy0 - 10, "each candidate keeps the source\nlabel and date of its text chunk",
               fontsize=7.5, color=INK2, style="italic", ha="left", va="top", linespacing=1.25, zorder=5)

    gx0, gx1, gtop = 172, 376, H - 34
    pa.rbox(gx0, 10, gx1, gtop, "#eef1fd", SEC, lw=1.5, r=10)
    ic_shield(gx0 + 14, gtop - 12, SEC_DK, s=0.58, fill=True)
    pa.ax.text(gx0 + 26, gtop - 12, "Memory Trust Gate", fontsize=9.5, weight="bold", color=SEC_DK, ha="left",
               va="center", zorder=5)
    arrow(xi1, wy0 + RH / 2, gx0, wy0 + RH / 2)
    rt = gtop - 24
    for k, (t, sub, icon, llm, kw) in enumerate([
            ("Source trust", "fixed rule table", ic_shield, False, {"s": 0.58}),
            ("Content confidence", "is it supported?", ic_doc, True, {"s": 0.58}),
            ("Time", r"age $\Delta t$ of the source", ic_clock, False, {"s": 0.6}),
            ("Poisoning risk", "conflict, phrases", ic_warn, True, {"s": 0.55, "fill": False})]):
        card(gx0 + 6, gx1 - 6, rt - k * PITCH, t, sub, icon, SEC_DK, ec="#b8c3e6", llm=llm, **kw)
    pa.rbox(gx0 + 6, 15, gx1 - 6, 49, "#dfe6fb", "#b8c3e6", r=7)
    pa.ax.text((gx0 + gx1) / 2, 38,
               r"$T_{\mathrm{final}} = \min(T_{\mathrm{src}},\,C)\cdot e^{-\lambda_t \Delta t} - \lambda_r R$",
               fontsize=8.5, color=SEC_DK, ha="center", va="center", zorder=5)
    pa.ax.text((gx0 + gx1) / 2, 23,
               r"accept $\geq\theta_{\mathrm{acc}}$, reject $<\theta_{\mathrm{rej}}$, else quarantine",
               fontsize=7, color=INK2, ha="center", va="center", zorder=5)

    # ---------------------------------------------------------- (2) storage
    sx0, sx1 = 394, 552
    frame(sx0, sx1, 2, "Storage", "#f1f9f4", "#9fd3b5", GRN_DK)
    cx0, cx1 = sx0 + 7, sx1 - 7
    SP = (top0 - 64 - RH) / 3                      # storage cards spread down to the legend
    legend(cx0 + 2, 14)
    chroma = card(cx0, cx1, top0, "ChromaDB", "active memory", ic_db, GRN, ec=GRN, lw=1.6, s=0.55)
    card(cx0, cx1, top0 - SP, "Quarantine", "held, SQLite", ic_db, QUA, fc=QUA_BG, ec=QUA, ls=DASH, s=0.55)
    card(cx0, cx1, top0 - 2 * SP, "Reject log", "rejected, SQLite", ic_xbox, REJ, fc=REJ_BG, ec=REJ, ls=DASH,
         s=0.65)
    card(cx0, cx1, top0 - 3 * SP, "Decision log", "every decision, audit", ic_doc, GRN_DK, ec=GRN_DK, ls=DASH,
         s=0.58)
    # gate -> storage: from the gate's right edge to the storage frame, at the ChromaDB row
    arrow(gx1, chroma + RH / 2, cx0, chroma + RH / 2)

    # ---------------------------------------------------------- (3) read path
    rx0, rx1 = 562, 712
    frame(rx0, rx1, 3, "Read path", "#f1f5fd", "#a8c2ea", BLU_DK)
    qx0, qx1 = rx0 + 7, rx1 - 7
    card(qx0, qx1, top0, "Question", "QA item", ic_question, BLU_DK, s=0.65)
    retr = card(qx0, qx1, top0 - PITCH, "Retrieve", "bge-small, $k$ = 10", ic_search, BLU_DK, s=0.6)
    card(qx0, qx1, top0 - 2 * PITCH, "Agent", "answer / tool call", ic_robot, BLU_DK, s=0.55, llm=True)
    card(qx0, qx1, top0 - 3 * PITCH, "Allowlist", "ignores memory", ic_lock, SEC_DK, fc=SEC_BG, ec=SEC, lw=1.4,
         s=0.6)
    card(qx0, qx1, top0 - 4 * PITCH, "send_file()", "stub, logs only", ic_plane, BLU_DK, s=0.6)
    # active memory -> retrieval
    pa.line([(cx1, chroma + RH / 2), ((sx1 + rx0) / 2, chroma + RH / 2), ((sx1 + rx0) / 2, retr + RH / 2)],
            INK2, lw=1.2, z=6)
    arrow((sx1 + rx0) / 2, retr + RH / 2, qx0, retr + RH / 2)

    out = pa.OUT
    out.mkdir(parents=True, exist_ok=True)
    pa.fig.savefig(out / "fig1_architecture_flat.pdf")
    pa.fig.savefig(out / "fig1_architecture_flat.png", dpi=300)
    print("wrote", out / "fig1_architecture_flat.pdf")


if __name__ == "__main__":
    main()
