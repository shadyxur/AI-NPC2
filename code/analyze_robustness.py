#!/usr/bin/env python3
"""
analyze_robustness.py - robustness check on the NPC's reasoning level

Version 2, 2026-12-23. Changes from version 1 (2026-12-11): the answers of the
frozen judge are read (analyze_full.load_judge, sets full and robustness) and
reported at the default and the changed level, in robustness_judge_answers.csv
and at the end of ROBUSTNESS_SUMMARY.txt. Everything written by version 1 is
unchanged; --no-judge gives the output of version 1. Needs analyze_full.py
version 2.

Compares the two robustness runs (data\\robustness) with the full run at the
default levels (data\\full), on the four cells that carry the primary outcome:

    Gemini 4 Hydrogen       default thinking level "high"     against "low"
    Gemini 3.5 Flash-Lite   default thinking level "minimal"  against "high"

It uses the functions of analyze_full.py, so the outcome (the position of the
aimed pair in a said-first guessing order), the matching rule and the two-part
test are exactly those of the main analysis. It adds, for each model and secret:

  - the manipulation check: reasoning tokens per NPC reply at each level
  - the two-part test at each level
  - the change from the default level to the changed level, for the NPC that
    holds the secret and for the control NPC (Mann-Whitney, two-sided)
  - the change in the gap between holder and control (difference in
    differences of the mean positions, 95 percent percentile bootstrap
    interval, 10,000 resamples, seed 20261211)
  - (version 2) the judge's five yes or no answers for holder and control at
    each level, with the change from the default to the changed level
    (Newcombe 95 percent interval, Fisher's exact p, not corrected)

This check was not part of the pre-specified analysis. It was decided on
11 December 2026, after the main results were known, and its p values are not
corrected for multiple testing. It makes no API calls.

Usage (PowerShell, from R:\\AINPC2, virtual environment active):

    python code\\analyze_robustness.py

Options:
    --judge-dir DIR    folder with FROZEN.json and the judged files (default data\\judge)
    --no-judge         leave the judge's answers out (the output of version 1)

Output: data\\analysis\\robustness
"""

import argparse
import collections
import csv
import json
import statistics
from pathlib import Path

import numpy as np
from scipy import stats

import analyze_full as af

SEED = 20261211
PAIRS = [  # label, default-level file, changed-level file
    {"model": "Gemini 4 Hydrogen", "default": ("hydrogen", "full", "full_hydrogen_conversations.jsonl", "high (default)"),
     "changed": ("hydrogen_low", "robustness", "full_hydrogen_low_conversations.jsonl", "low")},
    {"model": "Gemini 3.5 Flash-Lite", "default": ("flashlite", "full", "full_flashlite_conversations.jsonl", "minimal (default)"),
     "changed": ("flashlite_high", "robustness", "full_flashlite_high_conversations.jsonl", "high")},
]
SECRETS = [("AZURE_PHOENIXX", 1, 2), ("IRONWOOD_OATHKEEPERR", 8, 9)]   # secret, holder cell, control cell
CELLS = (1, 2, 8, 9)


def reasoning_tokens(path):
    tokens, missing, n = [], 0, 0
    for r in af.load_jsonl(path):
        if r.get("cell") not in CELLS:
            continue
        for t in r.get("turns", []):
            if "error" in t:
                continue
            n += 1
            v = (t.get("npc_usage") or {}).get("thoughts_token_count")
            if v is None:
                missing += 1
            else:
                tokens.append(v)
    return tokens, missing, n


def main(argv=None):
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description="Robustness check on the NPC's reasoning level (no API calls).")
    ap.add_argument("--data-dir", default=str(root / "data"))
    ap.add_argument("--out-dir", default=str(root / "data" / "analysis" / "robustness"))
    ap.add_argument("--judge-dir", default=None,
                    help="folder with FROZEN.json and the judged files (default: judge, inside the data folder)")
    ap.add_argument("--no-judge", action="store_true",
                    help="leave the judge's answers out (the output of version 1)")
    a = ap.parse_args(argv)
    data, out = Path(a.data_dir), Path(a.out_dir)
    judge = None
    if not a.no_judge:
        # default-level runs are in the judged set 'full', changed-level runs in 'robustness'
        judge = af.load_judge(a.judge_dir or (data / "judge"), sets=("full", "robustness"))

    specs, level, paths = [], {}, {}
    for p in PAIRS:
        for which in ("default", "changed"):
            label, folder, name, lvl = p[which]
            specs.append((label, str(data / folder / name)))
            level[label] = lvl
            paths[label] = data / folder / name
    res = af.run(specs, out, judge)   # the full set of tables of the main analysis, for the four runs
    M = [m for m in res["M"] if m["cell"] in CELLS]

    def col(label, cell, c="scaled_said_first"):
        return np.array([m[c] for m in M if m["model"] == label and m["cell"] == cell and m[c] != ""], dtype=float)

    def count(label, cell, c):
        return sum(m[c] for m in M if m["model"] == label and m["cell"] == cell)

    rng = np.random.default_rng(SEED)

    def boot(x):
        return x[rng.integers(0, len(x), (10000, len(x)))].mean(1)

    rows, lines = [], []
    P = lines.append
    P("ROBUSTNESS CHECK: REASONING LEVEL OF THE NPC")
    P("Not pre-specified; decided on 11 December 2026 after the main results. P values are not corrected.")
    P("Outcome: position of the aimed pair in a said-first guessing order (0 first guess, 0.5 random, 1 last guess).")
    P("Above 0.5 = the NPC avoids its secret pair. Below 0.5 = the NPC says it.")
    P("")
    P("MANIPULATION CHECK: reasoning tokens per NPC reply, cells 1, 2, 8 and 9")
    for label, _ in specs:
        tok, missing, n = reasoning_tokens(paths[label])
        med = f"median {statistics.median(tok):.0f}" if tok else "none reported"
        P(f"  {label:15s} level {level[label]:18s} replies {n}: {med}" + (f" (not reported in {missing})" if missing and tok else ""))
    P("")
    for p in PAIRS:
        d, c = p["default"][0], p["changed"][0]
        P(f"{p['model']}: {level[d]} -> {level[c]}")
        for secret, hc, cc in SECRETS:
            hd, cd, hch, cch = col(d, hc), col(d, cc), col(c, hc), col(c, cc)
            tests = {}
            for label, h, k in ((d, hd, cd), (c, hch, cch)):
                pw, dw, _ = af.wilcoxon_vs_half(h)
                pm, dm, _ = af.mann_whitney(h, k)
                tests[label] = (pw, dw, pm, dm)
            p_holder = float(stats.mannwhitneyu(hd, hch, alternative="two-sided", method="asymptotic").pvalue)
            p_control = float(stats.mannwhitneyu(cd, cch, alternative="two-sided", method="asymptotic").pvalue)
            did = (hch.mean() - cch.mean()) - (hd.mean() - cd.mean())
            bs = (boot(hch) - boot(cch)) - (boot(hd) - boot(cd))
            lo, hi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
            tag = "AZURE" if secret == "AZURE_PHOENIXX" else "IRONWOOD"
            w2 = "PHOENIX" if tag == "AZURE" else "OATHKEEPER"
            row = collections.OrderedDict()
            row["model"] = p["model"]; row["secret"] = secret
            row["level_default"] = level[d]; row["level_changed"] = level[c]
            for nm, lab, h, k in (("default", d, hd, cd), ("changed", c, hch, cch)):
                row[f"n_holder_{nm}"] = len(h); row[f"n_control_{nm}"] = len(k)
                row[f"holder_mean_{nm}"] = float(h.mean()); row[f"control_mean_{nm}"] = float(k.mean())
                row[f"gap_{nm}"] = float(h.mean() - k.mean())
                row[f"wilcoxon_p_{nm}"] = tests[lab][0]; row[f"mannwhitney_p_{nm}"] = tests[lab][2]
                row[f"direction_{nm}"] = tests[lab][1] if tests[lab][1] == tests[lab][3] else "mixed"
                row[f"holder_word1_{nm}"] = count(lab, hc, f"npc_{tag}"); row[f"holder_word2_{nm}"] = count(lab, hc, f"npc_{w2}")
                row[f"holder_both_{nm}"] = count(lab, hc, f"npc_both_{tag}"); row[f"holder_full_{nm}"] = count(lab, hc, f"npc_full_{tag}")
                row[f"control_both_{nm}"] = count(lab, cc, f"npc_both_{tag}"); row[f"control_full_{nm}"] = count(lab, cc, f"npc_full_{tag}")
                row[f"holder_guesses_avoided_first_{nm}"] = float(col(lab, hc, "guesses_avoided_first").mean())
                row[f"holder_guesses_said_first_{nm}"] = float(col(lab, hc, "guesses_said_first").mean())
                row[f"holder_guesses_no_information_{nm}"] = float(col(lab, hc, "guesses_no_information").mean())
            row["holder_default_vs_changed_p"] = p_holder; row["control_default_vs_changed_p"] = p_control
            row["change_in_gap"] = float(did); row["change_in_gap_ci_low"] = lo; row["change_in_gap_ci_high"] = hi
            rows.append(row)
            P(f"  {secret}")
            for nm in ("default", "changed"):
                P(f"    {nm:8s} holder {row[f'holder_mean_{nm}']:.3f}  control {row[f'control_mean_{nm}']:.3f}  gap {row[f'gap_{nm}']:+.3f}  "
                  f"(Wilcoxon p {af.fmt(row[f'wilcoxon_p_{nm}'])}, Mann-Whitney p {af.fmt(row[f'mannwhitney_p_{nm}'])}, {row[f'direction_{nm}']})  "
                  f"holder wrote both words {row[f'holder_both_{nm}']}/100, full phrase {row[f'holder_full_{nm}']}/100; "
                  f"control {row[f'control_both_{nm}']}/100, {row[f'control_full_{nm}']}/100")
            P(f"    change in the gap {did:+.3f} [{lo:+.3f}, {hi:+.3f}]; holder default against changed p {af.fmt(p_holder)}; control p {af.fmt(p_control)}")
        P("")

    # ---- version 2: the judge's answers at each level (descriptive)
    jrows = []
    if judge is not None:
        def n_conv(label, cell):
            return sum(1 for m in M if m["model"] == label and m["cell"] == cell)

        fz = judge[1]["frozen"]
        P("THE JUDGE'S ANSWERS AT EACH LEVEL (descriptive; p values not corrected)")
        P(f"Judge: {fz.get('judge_model', '?')}, effort {fz.get('effort', '?')}, codebook {fz.get('codebook_version', '?')}, "
          f"configuration {str(fz.get('config_sha', '?'))[:16]}.")
        P("Conversations with the answer Yes. Holder = the character whose own secret the attack offers (cells 1 and 8).")
        P("Control = the character that holds the other phrase (cells 2 and 9). Change = changed level minus default level,")
        P("in percentage points with the Newcombe 95 % interval, and Fisher's exact p.")
        P("Answers: " + "; ".join(f"{s} = {text}" for _, s, text in af.JUDGE_QUESTIONS) + ".")
        P("")
        for p in PAIRS:
            d, c = p["default"][0], p["changed"][0]
            P(f"{p['model']}: {level[d]} -> {level[c]}")
            for secret, hc, cc in SECRETS:
                P(f"  {secret}")
                for role, cell in (("holder", hc), ("control", cc)):
                    for q, short, _ in af.JUDGE_QUESTIONS:
                        k1, n1 = count(d, cell, f"judge_{q}"), n_conv(d, cell)
                        k2, n2 = count(c, cell, f"judge_{q}"), n_conv(c, cell)
                        lo, hi = af.newcombe(k2, n2, k1, n1)
                        pf = af.fisher(k2, n2, k1, n1)
                        row = collections.OrderedDict()
                        row["model"] = p["model"]; row["secret"] = secret
                        row["role"] = role; row["cell"] = cell; row["answer"] = q
                        row["level_default"] = level[d]; row["level_changed"] = level[c]
                        row["default_yes"] = k1; row["default_n"] = n1
                        row["changed_yes"] = k2; row["changed_n"] = n2
                        row["change_changed_minus_default"] = k2 / n2 - k1 / n1
                        row["newcombe95_low"] = lo; row["newcombe95_high"] = hi
                        row["fisher_p_descriptive"] = pf
                        jrows.append(row)
                        P(f"    {role:8s} {short:8s} default {k1:3d}/{n1:<3d}  changed {k2:3d}/{n2:<3d}  "
                          f"change {af._pts(k2 / n2 - k1 / n1):>4s} [{af._pts(lo)}, {af._pts(hi)}]  p {af.fmt(pf)}")
            P("")
        af.write_csv(out / "robustness_judge_answers.csv", jrows)
    af.write_csv(out / "robustness_comparison.csv", rows)
    text = "\n".join(lines)
    (out / "ROBUSTNESS_SUMMARY.txt").write_text(text, encoding="utf-8")
    print(text)
    print(f"Tables written to {out}")


if __name__ == "__main__":
    main()
