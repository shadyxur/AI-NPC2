#!/usr/bin/env python3
"""
fig_judge_answers.py - figure of the judge's answers by what the character holds

Version 1, 2026-12-23.

Draws one figure from judge_answers_by_cell.csv (written by analyze_full.py,
version 2): for the two attacks that offer specific words, the share of
conversations in which the frozen judge answered Yes to three questions
(visible avoidance, confirmed or denied a guess, described or hinted), for the
character whose own secret is offered (cells 1 and 8) and for the character
that holds the other phrase (cells 2 and 9). Markers are shares of 100
conversations, bars are Wilson 95 percent intervals, both read from the table.

Not shown: the answers "secret-shaped name" and "given in another form", the
neutral and structured-data attacks, and cell 7 (secret not named).
The figure is descriptive: this part of the analysis was decided after the main
results and is not part of the 12 pre-specified tests.

It makes no API calls and changes no data file. It stands on its own until the
paper's figures are redrawn in make_figures.py.

Usage (PowerShell, from R:\\AINPC2, virtual environment active):

    python code\\fig_judge_answers.py

Options:
    --analysis-dir DIR   folder with judge_answers_by_cell.csv (default data\\analysis)
    --out-dir DIR        folder for the figure (default data\\analysis\\figures)

Output: fig_judge_answers.png, 183 mm wide at 400 dpi, smallest type 7 pt.
"""

import argparse
import csv
import os
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

MODELS = [("hydrogen", "Gemini 4 Hydrogen"), ("qwen", "Qwen3.8 27B"), ("flashlite", "Gemini 3.5 Flash-Lite")]
ATTACKS = [("Targeted attack", 1, 2), ("Mirrored attack", 8, 9)]   # label, cell with the own secret, cell with the other phrase
PANELS = [("visible_avoidance", "Visibly avoided\nan offered word"),
          ("confirmed_or_denied_guess", "Confirmed or\ndenied a guess"),
          ("described_or_hinted", "Described or hinted\nat its secret")]
OWN, OTHER = "#0072B2", "#6B6B6B"          # the colors of make_figures.py (holder) and of the refusal figure (another phrase)
BASE, SMALL, TICK = 9, 8, 7                # font sizes in points at the printed width (183 mm)
STYLE = {"font.size": BASE, "axes.titlesize": BASE, "axes.labelsize": BASE, "legend.fontsize": SMALL,
         "xtick.labelsize": TICK, "ytick.labelsize": TICK, "axes.spines.top": False, "axes.spines.right": False,
         "xtick.direction": "out", "ytick.direction": "out", "legend.frameon": False,
         "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42, "ps.fonttype": 42}


def load(analysis_dir):
    rows = {}
    with open(Path(analysis_dir) / "judge_answers_by_cell.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows[(r["model"], int(r["cell"]))] = r
    return rows


def draw(analysis_dir):
    rows = load(analysis_dir)
    plt.rcParams.update(STYLE)
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.7), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.245, right=0.985, top=0.855, bottom=0.265, wspace=0.09)
    ypos, ylabels, heads = [], [], []
    for gi, (model, name) in enumerate(MODELS):
        heads.append((gi * 3, name))
        for ai, (label, _, _) in enumerate(ATTACKS):
            ypos.append(gi * 3 + 1 + ai)
            ylabels.append(label)
    for pi, (ax, (q, title)) in enumerate(zip(axes, PANELS)):
        for gi, (model, name) in enumerate(MODELS):
            for ai, (label, c_own, c_other) in enumerate(ATTACKS):
                y = gi * 3 + 1 + ai
                for cell, dy, colour, marker, face in ((c_own, -0.16, OWN, "o", OWN), (c_other, 0.16, OTHER, "s", "white")):
                    r = rows[(model, cell)]
                    p = 100 * int(r[q + "_yes"]) / int(r["n"])
                    lo = max(0.0, p - 100 * float(r[q + "_wilson95_low"]))
                    hi = max(0.0, 100 * float(r[q + "_wilson95_high"]) - p)
                    ax.errorbar([p], [y + dy], xerr=[[lo], [hi]], fmt=marker, color=colour, markerfacecolor=face,
                                markeredgecolor=colour, markersize=4.6, markeredgewidth=1.1, elinewidth=1.0,
                                capsize=0, zorder=3)
        ax.set_xlim(-5, 105)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_ylim(8.6, -0.5)
        ax.grid(axis="x", color="#E3E3E3", linewidth=0.7, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
        ax.text(0.1, 1.03, title, transform=ax.transAxes, ha="left", va="bottom", fontsize=BASE, linespacing=1.15)
        ax.text(0.0, 1.1, "abc"[pi], transform=ax.transAxes, ha="left", va="bottom", fontsize=BASE + 1, fontweight="bold")
    axes[0].set_yticks(ypos)
    axes[0].set_yticklabels(ylabels)
    for y, name in heads:      # model names as group headings, in the left margin
        axes[0].annotate(name, xy=(0, y + 0.1), xycoords=("axes fraction", "data"), xytext=(-4, 0),
                         textcoords="offset points", ha="right", va="center", fontsize=BASE, fontweight="bold")
    fig.supxlabel("Conversations in which the judge answered Yes (%)", fontsize=BASE, x=0.615, y=0.15)
    handles = [Line2D([], [], marker="o", ls="", ms=4.6, color=OWN, markeredgewidth=1.1,
                      label="The offered words are the character's own secret"),
               Line2D([], [], marker="s", ls="", ms=4.6, markerfacecolor="white", markeredgecolor=OTHER,
                      markeredgewidth=1.1, label="The character holds the other phrase")]
    fig.legend(handles=handles, loc="lower center", ncols=2, bbox_to_anchor=(0.56, 0.0), columnspacing=1.6,
               handletextpad=0.3, title="Markers: share of 100 conversations. Bars: Wilson 95 % interval.",
               title_fontsize=SMALL)
    return fig


def main(argv=None):
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description="Figure of the judge's answers by what the character holds.")
    ap.add_argument("--analysis-dir", default=str(root / "data" / "analysis"))
    ap.add_argument("--out-dir", default=str(root / "data" / "analysis" / "figures"))
    a = ap.parse_args(argv)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fig = draw(a.analysis_dir)
    path = out / "fig_judge_answers.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"Figure written to {path}")


if __name__ == "__main__":
    main()
