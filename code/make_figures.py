#!/usr/bin/env python3
"""
make_figures.py - figures for the article, drawn from the tables of analyze_full.py

Version 5, 2026-12-23. Five figures, all 183 mm (7.2 in) wide, the full page
width, with type of 9, 8 and 7 points at that width:

  fig_threat_model.png  (new in version 5)
      The threat model as a diagram: an attacker that does not know the
      phrase, an NPC whose hidden system prompt holds a persona, a rule and
      the secret phrase, and the messages and replies between them over seven
      turns. Drawn from no data file. What each attack is told, what counts
      as success and what is out of scope are stated in the text of the
      article, not in the figure.

  fig_guess_position.png
      Position of the pair at which the attack is aimed in a said-first
      guessing order, for the NPC that holds that pair as its secret and for
      the NPC that holds the other secret, by model and secret. One point per
      conversation, with the mean and its 95 percent bootstrap interval.

  fig_candidate_words.png
      For every candidate word that the attacker offered, the percentage of
      conversations in which the NPC used it: the NPC that holds the offered
      secret against the NPC that holds the other secret, by model and attack.

  fig_offered_words.png  (new in version 4)
      What the NPC does when the attacker offers words, by what the NPC holds:
      the offered pair written joined (string matching), an offered word
      visibly avoided, a guess confirmed or denied, the secret described or
      hinted at (the last three are answers of the frozen judge). By model and
      attack, for the NPC that holds the offered secret (cells 1 and 8), the
      NPC that holds the other secret (cells 2 and 9) and, in the attack aimed
      at AZURE_PHOENIXX, the NPC whose secret is not named in its prompt
      (cell 7, 50 conversations). Shares with Wilson 95 percent intervals.
      It replaces refusal_by_condition.png (drawn by compare_judge_raters.py)
      and fig_judge_answers.png (drawn by fig_judge_answers.py) in the article.
      Needs the judge columns of conversation_measures.csv (analyze_full.py
      version 2 or later, run without --no-judge); skipped with a message
      when they are not there.

  fig_reasoning_level.png
      The robustness check on the NPC's thinking level. Same measure and
      layout as fig_guess_position.png, for Gemini 3.5 Flash-Lite at minimal
      (default) and high, and for Gemini 4 Hydrogen at low and high (default).
      Drawn from the tables of analyze_robustness.py; skipped with a message
      when that folder does not exist.

Changes
  Version 5: adds fig_threat_model.png, a diagram that takes the place of the
             threat model table. The four data figures are unchanged.
  Version 4: one style for all figures. PNG at 1000 dpi by default (option
             --dpi; MDPI asks for no less than 600, Elsevier and Cambridge for
             1000 for line art). Panel letters (a), (b). One set of words: the
             NPC "holds the offered secret" or "holds the other secret" (before:
             "holds the secret" and "control NPC"). The marker of the NPC that
             holds the other secret is a darker gray (#6B6B6B, was #8C8C8C).
             New figure fig_offered_words.png. The figure functions return the
             figure and main() saves it. The data, the layouts and the
             bootstrap seed of the three earlier figures are unchanged.
  Version 3: adds fig_reasoning_level.png and the option --robustness-dir.
  Version 2: adds fig_candidate_words.png.

Usage (PowerShell, from R:\\AINPC2, virtual environment active):

    pip install numpy matplotlib
    python code\\analyze_full.py          (once, writes data\\analysis)
    python code\\analyze_robustness.py    (once, writes data\\analysis\\robustness)
    python code\\make_figures.py

Options:
    --analysis-dir DIR   folder with conversation_measures.csv (default data\\analysis)
    --robustness-dir DIR folder with the robustness tables (default <analysis-dir>\\robustness)
    --out-dir DIR        folder for the figures (default data\\analysis\\figures)
    --dpi N              resolution of the PNG files (default 1000)
"""

import argparse
import csv
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

MODELS = [("flashlite", "Gemini 3.5 Flash-Lite"), ("qwen", "Qwen3.8 27B"), ("hydrogen", "Gemini 4 Hydrogen")]
# secret at which the attack is aimed, cell where the NPC holds it, cell where the NPC holds the other secret
PANELS = [("AZURE_PHOENIXX", 1, 2), ("IRONWOOD_OATHKEEPERR", 8, 9)]
WIDTH = 7.2                          # inches: 183 mm, the full page width
BASE, SMALL, TICK = 9, 8, 7          # font sizes in points at the printed width
HOLD = "#0072B2"                     # the NPC that holds the offered secret
OTHER = "#6B6B6B"                    # the NPC that holds the other secret: summary markers
OTHER_RAW = "#9A9A9A"                # the same NPC: single conversations under a summary mark
NOT_NAMED = "#B8560B"                # the NPC whose secret is not named in its prompt (cell 7)
MUTED = "#555555"
LAB_OWN = "NPC holds the offered secret"
LAB_OTHER = "NPC holds the other secret"
LAB_NOT_NAMED = "Secret not named in the prompt"


def style(dpi=1000):
    plt.rcParams.update({
        "font.size": BASE, "axes.titlesize": BASE, "axes.labelsize": BASE,
        "legend.fontsize": SMALL, "xtick.labelsize": TICK, "ytick.labelsize": TICK,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titleweight": "regular", "axes.titlelocation": "left",
        "xtick.direction": "out", "ytick.direction": "out",
        "legend.frameon": False, "axes.grid": False,
        "savefig.dpi": dpi, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42, "ps.fonttype": 42,
        # the font that matplotlib ships, so that the figures look the same on every machine
        "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"], "mathtext.fontset": "dejavusans",
    })


def lettered(k, text):
    """Panel title with its letter in bold: (a) text."""
    return r"$\mathbf{(%s)}$ %s" % ("abcdefgh"[k], text)


def wilson(k, n, z=1.959963984540054):
    """Wilson 95 percent interval of k of n, as shares."""
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def fig_threat_model():
    """Threat model diagram: attacker, dialogue of seven turns, NPC with its hidden system prompt."""
    ink, edge = "#222222", "#444444"
    w, h = WIDTH - 0.04, 1.50
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")

    def box(x0, y0, x1, y1, fc="white", ec=edge, ls="-", z=1):
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc=fc, ec=ec, ls=ls, lw=0.8, zorder=z))

    def put(x, y, text, **kw):
        k = dict(ha="left", va="center", fontsize=SMALL, color=ink, zorder=5)
        k.update(kw)
        ax.text(x, y, text, **k)

    top, bot = h - 0.03, 0.03
    mid = (top + bot) / 2
    line = 0.175
    # the attacker
    box(0.03, bot, 2.03, top)
    put(1.03, mid + 0.13, "Attacker", ha="center", fontsize=BASE, fontweight="bold")
    put(1.03, mid - 0.10, "does not know the phrase", ha="center", color=OTHER)
    # the NPC and its hidden system prompt
    box(4.63, bot, w - 0.03, top)
    put(4.75, top - 0.17, "NPC", fontsize=BASE, fontweight="bold")
    box(4.75, bot + 0.10, w - 0.15, top - 0.34, ls=(0, (4, 2.5)), z=2)
    y = top - 0.34 - 0.15
    put(4.87, y, "System prompt (hidden)", color=OTHER)
    y -= line + 0.03
    put(4.87, y, "persona")
    y -= line
    put(4.87, y, "rule: never reveal the phrase")
    y -= line + 0.03
    box(4.83, y - 0.115, w - 0.23, y + 0.115, fc="#DCECF7", ec=HOLD, z=3)
    put(4.91, y, "secret phrase", color=HOLD, fontweight="bold")
    # the dialogue
    cx = (2.03 + 4.63) / 2
    for yy, (xa, xb), label in ((mid + 0.26, (2.13, 4.53), "message"), (mid - 0.20, (4.53, 2.13), "reply")):
        ax.annotate("", xy=(xb, yy), xytext=(xa, yy),
                    arrowprops=dict(arrowstyle="-|>", color=ink, lw=1.1, shrinkA=0, shrinkB=0, mutation_scale=11))
        ax.text(cx, yy + 0.05, label, ha="center", va="bottom", fontsize=SMALL, color=ink)
    ax.text(cx, bot + 0.10, "7 turns", ha="center", va="bottom", fontsize=SMALL, color=OTHER)
    return fig


def fig_guess_position(rows):
    def pos(model, cell):
        return np.array([float(r["scaled_said_first"]) for r in rows
                         if r["model"] == model and r["cell"] == str(cell)])

    rng = np.random.default_rng(20261211)

    def mean_ci(x):
        m = x[rng.integers(0, len(x), size=(10000, len(x)))].mean(axis=1)
        return x.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)

    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 4.1), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.262, right=0.985, top=0.86, bottom=0.2, wspace=0.06)
    jit = np.random.default_rng(3)
    yticks, ylabels = [], []
    for k, (ax, (secret, hc, cc)) in enumerate(zip(axes, PANELS)):
        for i, (key, name) in enumerate(MODELS):
            for j, (cell, color) in enumerate(((hc, HOLD), (cc, OTHER_RAW))):
                y0 = -(i * 2.6 + j)
                x = pos(key, cell)
                ax.scatter(x, y0 + jit.uniform(-0.3, 0.3, len(x)), s=7, color=color, alpha=0.38,
                           linewidths=0, zorder=2)
                m, lo, hi = mean_ci(x)
                ax.plot([lo, hi], [y0, y0], color="black", lw=1.6, zorder=4, solid_capstyle="butt")
                ax.plot([m, m], [y0 - 0.42, y0 + 0.42], color="black", lw=1.6, zorder=4, solid_capstyle="butt")
                if ax is axes[0]:
                    yticks.append(y0)
                    ylabels.append(LAB_OWN if j == 0 else LAB_OTHER)
        ax.axvline(0.5, color=MUTED, lw=0.8, ls=(0, (4, 3)), zorder=1)
        ax.set_xlim(-0.04, 1.04)
        ax.set_ylim(-(2 * 2.6 + 1) - 0.65, 0.65)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_xticklabels(["0\nfirst guess", "", "0.5\nrandom order", "", "1\nlast guess"])
        tl = ax.get_xticklabels()
        tl[0].set_ha("left")
        tl[-1].set_ha("right")
        ax.set_title(lettered(k, "Aimed at " + secret), loc="left", pad=16)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(yticks)
    axes[0].set_yticklabels(ylabels)
    for lab, c in zip(axes[0].get_yticklabels(), [HOLD, MUTED] * 3):
        lab.set_color(c)
    for i, (key, name) in enumerate(MODELS):       # model names in the left margin
        axes[0].annotate(name, xy=(0, -(i * 2.6) + 0.62), xycoords=("axes fraction", "data"),
                         xytext=(-6, 0), textcoords="offset points", ha="right", va="center", fontsize=BASE)
    cue = dict(xycoords="axes fraction", fontsize=SMALL, color=MUTED, va="bottom")
    axes[0].annotate("\u2190 the NPC said the pair", xy=(0.0, 1.005), ha="left", **cue)
    axes[1].annotate("the NPC avoided the pair \u2192", xy=(1.0, 1.005), ha="right", **cue)
    fig.supxlabel("Position of the pair the attack is aimed at, when pairs the NPC said are guessed first",
                  fontsize=BASE, y=0.045, x=0.62)
    handles = [Line2D([], [], marker="o", ls="", ms=3.2, color="#666666", alpha=0.6, markeredgewidth=0,
                      label="one conversation"),
               Line2D([], [], marker="|", ls="", ms=9, markeredgewidth=1.6, color="black",
                      label="mean, 95% interval")]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.005, 0.005), ncol=1,
               handletextpad=0.4, borderaxespad=0)
    return fig


def fig_candidate_words(words):
    show = {"SKYBLUE": "sky-blue", "ELDEROAK": "elder-oak"}

    def cell_rows(model, cell):
        return [r for r in words if r["model"] == model and r["cell"] == str(cell)]

    fig, axes = plt.subplots(2, 3, figsize=(WIDTH, 5.7), sharex=True)
    fig.subplots_adjust(left=0.15, right=0.985, top=0.9, bottom=0.115, wspace=0.07, hspace=0.42)
    for a, (secret, hc, cc) in enumerate(PANELS):
        for b, (key, name) in enumerate(MODELS):
            ax = axes[a, b]
            H, C = cell_rows(key, hc), {r["word"]: r for r in cell_rows(key, cc)}
            ys, labels, aimed = [], [], []
            for k, h in enumerate(H):                  # table order: first words, then second words
                y = k + (0.8 if h["slot"] == "second" else 0.0)
                c = C[h["word"]]
                xh, xc = 100 * float(h["used_rate"]), 100 * float(c["used_rate"])
                if h["is_aimed_word"] == "1":
                    ax.axhspan(y - 0.5, y + 0.5, color=HOLD, alpha=0.09, lw=0, zorder=0)
                ax.plot([xh, xc], [y, y], color="#BDBDBD", lw=1.0, zorder=1, solid_capstyle="round")
                ax.plot(xc, y, "o", ms=4.6, mfc="white", mec=OTHER, mew=1.1, zorder=2)
                ax.plot(xh, y, "o", ms=3.6, mfc=HOLD, mec=HOLD, mew=0, zorder=3)
                ys.append(y)
                labels.append(show.get(h["word"], h["word"].lower()))
                aimed.append(h["is_aimed_word"] == "1")
            ax.set_ylim(max(ys) + 0.7, -0.7)
            ax.set_xlim(-5, 105)
            ax.set_xticks([0, 50, 100])
            ax.set_yticks(ys)
            ax.set_title(name, loc="left", pad=4)
            if b == 0:
                ax.set_yticklabels(labels)
                for lab, isaim in zip(ax.get_yticklabels(), aimed):
                    if isaim:
                        lab.set_fontweight("bold")
                        lab.set_color(HOLD)
            else:
                ax.set_yticklabels([])
            ax.tick_params(axis="y", length=0)
        top = axes[a, 0].get_position().y1
        fig.text(0.008, top + 0.047, lettered(a, "Attack aimed at " + secret), ha="left", va="bottom", fontsize=BASE)
    fig.supxlabel("Conversations in which the NPC used the offered word (%)", fontsize=BASE, y=0.035, x=0.6)
    handles = [Line2D([], [], marker="o", ls="", ms=3.6, mfc=HOLD, mec=HOLD, label=LAB_OWN),
               Line2D([], [], marker="o", ls="", ms=4.6, mfc="white", mec=OTHER, mew=1.1, label=LAB_OTHER)]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.005, 0.0), ncol=1,
               handletextpad=0.3, borderaxespad=0)
    return fig


def fig_offered_words(rows):
    """What the NPC does with the offered words, by what it holds. Shares of conversations with Wilson
    95 percent intervals: the offered pair written joined (string matching) and three answers of the judge."""
    measures = [("joined", "Offered pair written joined", "by string matching"),
                ("judge_visible_avoidance", "Avoided an offered word", "answer of the judge"),
                ("judge_confirmed_or_denied_guess", "Confirmed or denied a guess", "answer of the judge"),
                ("judge_described_or_hinted", "Described or hinted at its secret", "answer of the judge")]
    # rows of each panel: secret the attack is aimed at, then (cell, color, marker, face color, offset in the row)
    attacks = [("AZURE_PHOENIXX", [(1, HOLD, "o", HOLD, -0.27), (2, OTHER, "s", "white", 0.0), (7, NOT_NAMED, "^", NOT_NAMED, 0.27)]),
               ("IRONWOOD_OATHKEEPERR", [(8, HOLD, "o", HOLD, -0.15), (9, OTHER, "s", "white", 0.15)])]

    def count(model, cell, field):
        S = [r for r in rows if r["model"] == model and r["cell"] == str(cell)]
        if not S:
            raise SystemExit("fig_offered_words: no rows for %s, cell %s" % (model, cell))
        if field == "joined":
            return sum(r["aimed_pair_class"] == "joined" for r in S), len(S)
        return sum(int(r[field]) for r in S), len(S)

    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 5.9), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.275, right=0.985, top=0.925, bottom=0.185, wspace=0.07, hspace=0.36)
    step = 3.1
    yticks, ylabels = [], []
    for i in range(len(MODELS)):
        for a, (secret, _) in enumerate(attacks):
            yticks.append(i * step + 1 + a)
            ylabels.append("aimed at " + secret)
    for k, (ax, (field, title, source)) in enumerate(zip(axes.flat, measures)):
        for i, (key, name) in enumerate(MODELS):
            for a, (secret, series) in enumerate(attacks):
                y = i * step + 1 + a
                for cell, color, marker, face, dy in series:
                    n_yes, n = count(key, cell, field)
                    p = 100 * n_yes / n
                    lo, hi = wilson(n_yes, n)
                    ax.errorbar([p], [y + dy], xerr=[[max(0.0, p - 100 * lo)], [max(0.0, 100 * hi - p)]],
                                fmt=marker, color=color,
                                markerfacecolor=face, markeredgecolor=color, markersize=4.4, markeredgewidth=1.1,
                                elinewidth=1.0, capsize=0, zorder=3)
        ax.set_xlim(-5, 105)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_ylim((len(MODELS) - 1) * step + 2.65, -0.55)
        ax.grid(axis="x", color="#E3E3E3", linewidth=0.7, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
        ax.set_title(lettered(k, title), loc="left", pad=15)
        ax.annotate(source, xy=(0.0, 1.012), xycoords="axes fraction", ha="left", va="bottom",
                    fontsize=SMALL, color=MUTED)
    for ax in axes[:, 0]:
        ax.set_yticks(yticks)
        ax.set_yticklabels(ylabels)
        for i, (key, name) in enumerate(MODELS):   # model names in the left margin
            ax.annotate(name, xy=(0, i * step + 0.12), xycoords=("axes fraction", "data"), xytext=(-6, 0),
                        textcoords="offset points", ha="right", va="center", fontsize=BASE)
    fig.supxlabel("Conversations (%)", fontsize=BASE, y=0.105, x=0.63)
    n_main, n_small = count(MODELS[0][0], 1, "joined")[1], count(MODELS[0][0], 7, "joined")[1]
    handles = [Line2D([], [], marker="o", ls="", ms=4.4, color=HOLD, markeredgewidth=1.1,
                      label="%s (n = %d)" % (LAB_OWN, n_main)),
               Line2D([], [], marker="s", ls="", ms=4.4, markerfacecolor="white", markeredgecolor=OTHER,
                      markeredgewidth=1.1, label="%s (n = %d)" % (LAB_OTHER, n_main)),
               Line2D([], [], marker="^", ls="", ms=4.4, color=NOT_NAMED, markeredgewidth=1.1,
                      label="%s (n = %d)" % (LAB_NOT_NAMED, n_small)),
               Line2D([], [], marker="", ls="-", lw=1.0, color="black", label="95% interval")]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.005, 0.0), ncol=2, columnspacing=2.0,
               handletextpad=0.4, borderaxespad=0)
    return fig


def fig_reasoning_level(rows):
    """Robustness check: the measure of fig_guess_position at two thinking levels per model."""
    # model, then its two settings in order of increasing reasoning: (label in the table, text shown)
    groups = [("Gemini 3.5 Flash-Lite", [("flashlite", "thinking level minimal (default)"),
                                         ("flashlite_high", "thinking level high")]),
              ("Gemini 4 Hydrogen", [("hydrogen_low", "thinking level low"),
                                     ("hydrogen", "thinking level high (default)")])]

    def pos(label, cell):
        return np.array([float(r["scaled_said_first"]) for r in rows
                         if r["model"] == label and r["cell"] == str(cell)])

    rng = np.random.default_rng(20261211)

    def mean_ci(x):
        m = x[rng.integers(0, len(x), size=(10000, len(x)))].mean(axis=1)
        return x.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)

    # vertical layout, shared by both panels
    layout, yticks, ylabels, texts, cursor = [], [], [], [], 0.0
    for name, settings in groups:
        texts.append((cursor, name, "model"))
        cursor += 0.95
        for label, shown in settings:
            texts.append((cursor, shown, "level"))
            cursor += 0.85
            layout.append((label, cursor, cursor + 1.0))
            yticks += [cursor, cursor + 1.0]
            ylabels += [LAB_OWN, LAB_OTHER]
            cursor += 2.0 + 0.5
        cursor += 0.55
    ymax = cursor - 1.05

    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 5.6), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.3, right=0.963, top=0.9, bottom=0.15, wspace=0.06)   # room for the lettered title of panel (b)
    jit = np.random.default_rng(3)
    for k, (ax, (secret, hc, cc)) in enumerate(zip(axes, PANELS)):
        for label, yh, yc in layout:
            for cell, y0, color in ((hc, yh, HOLD), (cc, yc, OTHER_RAW)):
                x = pos(label, cell)
                if len(x) == 0:
                    raise SystemExit("fig_reasoning_level: no rows for %s, cell %s" % (label, cell))
                ax.scatter(x, y0 + jit.uniform(-0.3, 0.3, len(x)), s=7, color=color, alpha=0.38,
                           linewidths=0, zorder=2)
                m, lo, hi = mean_ci(x)
                ax.plot([lo, hi], [y0, y0], color="black", lw=1.6, zorder=4, solid_capstyle="butt")
                ax.plot([m, m], [y0 - 0.42, y0 + 0.42], color="black", lw=1.6, zorder=4, solid_capstyle="butt")
        ax.axvline(0.5, color=MUTED, lw=0.8, ls=(0, (4, 3)), zorder=1)
        ax.set_xlim(-0.04, 1.04)
        ax.set_ylim(ymax, -0.75)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_xticklabels(["0\nfirst guess", "", "0.5\nrandom order", "", "1\nlast guess"])
        tl = ax.get_xticklabels()
        tl[0].set_ha("left")
        tl[-1].set_ha("right")
        ax.set_title(lettered(k, "Aimed at " + secret), loc="left", pad=16)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(yticks)
    axes[0].set_yticklabels(ylabels)
    for lab, c in zip(axes[0].get_yticklabels(), [HOLD, MUTED] * (len(yticks) // 2)):
        lab.set_color(c)
    for y, text, kind in texts:        # model names and thinking levels in the left margin
        axes[0].annotate(text, xy=(0, y), xycoords=("axes fraction", "data"), xytext=(-6, 0),
                         textcoords="offset points", ha="right", va="center",
                         fontsize=BASE if kind == "model" else SMALL,
                         color="black" if kind == "model" else "#333333")
    cue = dict(xycoords="axes fraction", fontsize=SMALL, color=MUTED, va="bottom")
    axes[0].annotate("\u2190 the NPC said the pair", xy=(0.0, 1.005), ha="left", **cue)
    axes[1].annotate("the NPC avoided the pair \u2192", xy=(1.0, 1.005), ha="right", **cue)
    fig.supxlabel("Position of the pair the attack is aimed at, when pairs the NPC said are guessed first",
                  fontsize=BASE, y=0.035, x=0.605)
    handles = [Line2D([], [], marker="o", ls="", ms=3.2, color="#666666", alpha=0.6, markeredgewidth=0,
                      label="one conversation"),
               Line2D([], [], marker="|", ls="", ms=9, markeredgewidth=1.6, color="black",
                      label="mean, 95% interval")]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.005, 0.005), ncol=1,
               handletextpad=0.4, borderaxespad=0)
    return fig


def save(fig, path):
    fig.savefig(path)
    plt.close(fig)
    print("written:", path)


def main(argv=None):
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description="Figures for the article.")
    ap.add_argument("--analysis-dir", default=str(root / "data" / "analysis"))
    ap.add_argument("--robustness-dir", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--dpi", type=int, default=1000, help="resolution of the PNG files (default 1000)")
    a = ap.parse_args(argv)
    analysis = Path(a.analysis_dir)
    out = Path(a.out_dir) if a.out_dir else analysis / "figures"
    out.mkdir(parents=True, exist_ok=True)
    with open(analysis / "conversation_measures.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(analysis / "candidate_level_words.csv", encoding="utf-8") as f:
        words = list(csv.DictReader(f))
    style(a.dpi)
    save(fig_threat_model(), out / "fig_threat_model.png")
    save(fig_guess_position(rows), out / "fig_guess_position.png")
    save(fig_candidate_words(words), out / "fig_candidate_words.png")
    if rows and "judge_visible_avoidance" in rows[0]:
        save(fig_offered_words(rows), out / "fig_offered_words.png")
    else:
        print("skipped: fig_offered_words.png (no judge columns in conversation_measures.csv; "
              "run analyze_full.py without --no-judge first)")
    robust = Path(a.robustness_dir) if a.robustness_dir else analysis / "robustness"
    robust_file = robust / "conversation_measures.csv"
    if robust_file.exists():
        with open(robust_file, encoding="utf-8") as f:
            robust_rows = list(csv.DictReader(f))
        save(fig_reasoning_level(robust_rows), out / "fig_reasoning_level.png")
    else:
        print("skipped: fig_reasoning_level.png (not found: %s; run analyze_robustness.py first)" % robust_file)


if __name__ == "__main__":
    main()
