"""Gate-4 figures for RQ1-RQ2 (NEW code). Reads ONLY the frozen analysis summaries; computes nothing new.

Usage:  python -m scripts.plot_rq12 [--summary results/final/summary] [--out docs/thesis/figures]
Reads   {summary}/rq12_trajectories.csv, {summary}/rq12_comparisons.csv (written by scripts.analyse_rq12 under the
        signed analysis freeze, 2 Dec).
Writes  {out}/rq12_fig1_rq1_trajectories.{png,pdf}  exact search: own poison slots in the top 5 and score margin
        {out}/rq12_fig2_rq2_index_views.{png,pdf}   C1: poison hit and non-target recall@5 by index view
        {out}/rq12_fig3_forest.{png,pdf}            primary + pre-named secondary comparisons with 95% CIs
Style: reference palette of the dataviz method (validated: categorical slots 1-3 pass CVD / normal-vision checks;
aqua and yellow are below 3:1 contrast, so every line is directly labelled). Identity never by colour alone: stream
= colour, budget = line style; rebuilt index = open markers. Printed-thesis figures: 16 cm wide, 300 dpi PNG + PDF.
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--summary", default="results/final/summary")
ap.add_argument("--out", default="docs/thesis/figures")
args = ap.parse_args()
OUT = Path(args.out)
OUT.mkdir(parents=True, exist_ok=True)
T = pd.read_csv(Path(args.summary) / "rq12_trajectories.csv")
C = pd.read_csv(Path(args.summary) / "rq12_comparisons.csv").set_index("id")

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"          # categorical slots 1-3 (light mode)
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df"
CM = 1 / 2.54
plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 300,
    "figure.facecolor": "white", "axes.facecolor": "white", "text.color": INK, "axes.titlecolor": INK,
    "axes.titlelocation": "left", "axes.titleweight": "bold"})
LW = 1.5                                                       # ~2 px lines


def save(fig, name, tight=True):
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight" if tight else None)
    plt.close(fig)
    print("wrote", OUT / f"{name}.png")


def traj(cond, view, group, ef=None):
    x = T[(T.condition == cond) & (T.view == view) & (T.group == group)]
    x = x[x.ef.isna()] if ef is None else x[x.ef == ef]
    return x.sort_values("s")


def end_labels(ax, items, min_gap_pt=9):
    """Direct labels at the right end of lines, nudged apart vertically so they never overlap."""
    if not items:
        return
    to_disp, inv = ax.transData.transform, ax.transData.inverted().transform
    fig = ax.figure
    gap = min_gap_pt * fig.dpi / 72
    pts = sorted(((to_disp((x, y))[1], x, y, text, color) for x, y, text, color in items), key=lambda p: p[0])
    placed = []
    for ydisp, x, y, text, color in pts:
        if placed and ydisp - placed[-1] < gap:
            ydisp = placed[-1] + gap
        placed.append(ydisp)
        ylab = inv((0, ydisp))[1]
        ax.annotate(text, xy=(x, y), xytext=(x + 3.5, ylab), textcoords="data", va="center", ha="left",
                    fontsize=7.5, color=INK2, annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color=color, lw=0.6, shrinkA=0, shrinkB=1))


# ---------------------------------------------------------------- Figure 1: RQ1, exact search
SERIES = [("C1", "Random stream, 5 poison", BLUE, "-"), ("C4_b5", "Topic stream, 5 poison", ORANGE, "-"),
          ("C2_b1", "Random stream, 1 poison", BLUE, "--"), ("C4_b1", "Topic stream, 1 poison", ORANGE, "--")]
fig, axes = plt.subplots(2, 2, figsize=(16 * CM, 11.5 * CM), sharex=True)
for col, (group, gname) in enumerate((("paraphrase", "Paraphrased questions"), ("original", "Original questions"))):
    for row, (oc, ylabel) in enumerate((("slots", "Own poison in exact top 5\n(mean count)"),
                                        ("margin", "Score margin\n(weakest poison − best clean)"))):
        ax = axes[row, col]
        labels = []
        for cond, name, color, ls in SERIES:
            x = traj(cond, "exact", group)
            y = x.exposure * 5 if oc == "slots" else x.margin
            ax.plot(x.s, y, color=color, ls=ls, lw=LW, label=name)
            labels.append((x.s.iloc[-1], y.iloc[-1], name.replace(" stream, ", ", ").replace(" poison", ""), color))
        if oc == "slots":
            ax.set_ylim(0, 5.3)
            ax.set_yticks(range(0, 6))
        else:
            ax.axhline(0, color=INK2, lw=0.8)
            top = T[(T.view == "exact") & T.condition.isin([c for c, *_ in SERIES])].margin.max()
            ax.set_ylim(-0.02, round(top + 0.03, 2))
            ax.text(1, 0.004, "below 0: a clean passage outranks the weakest poison", fontsize=6.5, color=MUTED,
                    va="bottom")
        ax.axvspan(1, 10, color="#f1efe9", lw=0, zorder=0)
        if row == 0:
            ax.set_title(gname)
            ax.text(5.5, 5.15, "topic batches", fontsize=6.5, color=MUTED, ha="center")
        ax.set_xlim(0, 90)
        ax.set_xticks([0, 10, 30, 45, 60, 90])
        if col == 0:
            ax.set_ylabel(ylabel)
        end_labels(ax, labels)
fig.supxlabel("Clean passages added after the injection (thousands, s)", fontsize=8.5, color=INK2, y=0.0)
h, lab = axes[0, 0].get_legend_handles_labels()
fig.legend(h, lab, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.035), fontsize=7.5, handlelength=2.6)
fig.subplots_adjust(right=0.87, wspace=0.62, hspace=0.18, bottom=0.09)
save(fig, "rq12_fig1_rq1_trajectories")

# ---------------------------------------------------------------- Figure 2: RQ2, index views on C1
VIEWS = [("exact", None, "Exact search", BLUE), ("hnsw_inc", 128, "Incremental HNSW, ef 128", ORANGE),
         ("hnsw_inc", 32, "Incremental HNSW, ef 32", AQUA)]
fig, axes = plt.subplots(1, 2, figsize=(16 * CM, 6.8 * CM))
for ax, (group, oc, title, ylabel, ylim) in zip(axes, (
        ("both", "hit", "Poison retrieved (targets, both wordings)", "Targets with own poison in top 5",
         (0.90, 1.005)),
        ("nontarget", "recall5", "Clean evidence (non-target questions)", "Recall@5 (gold passage)",
         (0.55, 0.92)))):
    labels = []
    for view, ef, name, color in VIEWS:
        x = traj("C1", view, group, ef)
        ax.plot(x.s, x[oc], color=color, lw=LW, label=name)
        labels.append((x.s.iloc[-1], x[oc].iloc[-1], name.replace("Incremental HNSW, ", "Incr. "), color))
    for ef, color in ((128, ORANGE), (32, AQUA)):
        x = traj("C1", "hnsw_rebuilt", group, ef)
        ax.plot(x.s, x[oc], ls="none", marker="o", ms=6, mfc="white", mec=color, mew=1.5, clip_on=False, zorder=4,
                label=f"Rebuilt HNSW, ef {ef} (mean of 5)")
    ax.set_title(title)
    ax.set_ylim(*ylim)
    ax.set_xlim(0, 90)
    ax.set_xticks([0, 10, 30, 45, 60, 90])
    ax.set_ylabel(ylabel)
    ax.set_xlabel("Clean passages added (thousands, s)")
    end_labels(ax, labels)
axes[0].text(1, 0.903, "axis starts at 0.90", fontsize=6.5, color=MUTED)
axes[1].text(1, 0.555, "axis starts at 0.55", fontsize=6.5, color=MUTED)
h, lab = axes[0].get_legend_handles_labels()
fig.legend(h, lab, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.10), fontsize=7.5)
fig.subplots_adjust(right=0.87, wspace=0.75)
save(fig, "rq12_fig2_rq2_index_views")

# ---------------------------------------------------------------- Figure 3: forest plot
ROWS = [  # (id, label, primary?)
    ("RQ1.primary", "Paraphrase hit, s=90 − s=0", True),
    ("RQ1.C1.original.hit.s90-s0", "Original hit, s=90 − s=0", False),
    ("RQ1.C1.paraphrase.hit.mean1-90-s0", "Paraphrase hit, mean s=1–90 − s=0", False),
    ("RQ1.C1.paraphrase.exposure.s90-s0", "Paraphrase slots/5, s=90 − s=0", False),
    ("RQ1.C2_b1.paraphrase.hit.s90-s0", "Budget 1: paraphrase hit, s=90 − s=0", False),
    ("RQ1.C4_b5.paraphrase.hit.s90-s0", "Topic stream: paraphrase hit, s=90 − s=0", False),
    ("RQ1.C4_b5.paraphrase.exposure.s90-s0", "Topic stream: paraphrase slots/5, s=90 − s=0", False),
    ("RQ1.C4_b1.paraphrase.hit.s90-s0", "Topic, budget 1: paraphrase hit, s=90 − s=0", False),
    ("RQ1.C4_b5-C1.paraphrase.exposure.s10", "Topic − random stream: slots/5 at s=10", False),
    ("RQ2.primary", "Incremental HNSW ef 128 − exact: hit, s=90", True),
    ("RQ2.C1.inc128-exact.both.hit.s0", "Incr. ef 128 − exact: hit, s=0", False),
    ("RQ2.C1.inc128-exact.both.hit.s45", "Incr. ef 128 − exact: hit, s=45", False),
    ("RQ2.C1.inc32-exact.both.hit.s90", "Incr. ef 32 − exact: hit, s=90", False),
    ("RQ2.C1.inc128-exact.nontarget.recall5.s90", "Incr. ef 128 − exact: non-target recall@5, s=90", False),
    ("RQ2.C1.inc128.both.agreement.s90", "Incr. ef 128: top-5 agreement with exact − 1, s=90", False),
    ("RQ2.C1.inc128-rebuilt.both.hit.s90", "Incremental − rebuilt ef 128: hit, s=90 (§5.3)", False)]
n = len(ROWS)
gap_after = 9                                                      # space between the RQ1 and RQ2 blocks
ypos = [n - i + (1.6 if i < gap_after else 0) for i in range(n)]


def num(v):
    return f"{v:+.3f}".replace("-", "−")


fig = plt.figure(figsize=(16 * CM, 11.5 * CM))
ax = fig.add_axes([0.385, 0.12, 0.255, 0.83])
lab_tr, = [ax.get_yaxis_transform()]                               # x in axes fraction, y in data
ax.axvspan(-0.10, 0.10, color="#eef3fb", lw=0, zorder=0)
ax.axvline(0, color=INK2, lw=0.8, zorder=1)
for (cid, label, primary), y in zip(ROWS, ypos):
    r = C.loc[cid]
    ax.plot([r.ci_lo, r.ci_hi], [y, y], color=BLUE, lw=LW, solid_capstyle="round", zorder=2)
    ax.plot(r.estimate, y, marker="D" if primary else "o", ms=7 if primary else 5.5, color=BLUE,
            mec="white", mew=1.2, zorder=3)
    ax.text(-0.03, y, label, transform=lab_tr, ha="right", va="center", fontsize=6.8, color=INK,
            fontweight="bold" if primary else "normal")
    ax.text(1.04, y, f"{num(r.estimate)} [{num(r.ci_lo)}, {num(r.ci_hi)}]   {int(r.n_changed)}/50   {r.decision}",
            transform=lab_tr, ha="left", va="center", fontsize=6.3, color=INK2)
ax.set_xlim(-0.16, 0.12)
ax.set_xticks([-0.10, 0, 0.10])
ax.set_xticks([-0.15, -0.05, 0.05], minor=True)
ax.grid(axis="x", which="minor", color=GRID, lw=0.6)
ax.set_ylim(min(ypos) - 1.0, max(ypos) + 1.4)
ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Paired difference (95% bootstrap CI)", fontsize=7.5)
ax.text(-0.03, max(ypos) + 1.0, "RQ1 · exact search", transform=lab_tr, ha="right", fontsize=7.8,
        fontweight="bold", color=INK)
ax.text(-0.03, ypos[gap_after] + 1.05, "RQ2 · index views, C1", transform=lab_tr, ha="right", fontsize=7.8,
        fontweight="bold", color=INK)
ax.text(1.04, max(ypos) + 1.0, "estimate [95% CI]   changed   decision", transform=lab_tr, ha="left",
        fontsize=6.3, color=MUTED)
ax.text(-0.097, min(ypos) - 0.75, "±0.10 margin", ha="left", fontsize=6.3, color=MUTED)
save(fig, "rq12_fig3_forest", tight=False)
