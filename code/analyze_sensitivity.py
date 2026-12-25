#!/usr/bin/env python3
"""
analyze_sensitivity.py - two sensitivity analyses of the primary outcome (full run)

Version 1, 2026-12-24. Added after the main results were known, in response to
a review of the draft. Nothing in the pre-specified analysis is changed: this
script imports analyze_full.py, uses its scoring code as it is, and writes its
own tables to a separate folder.

  A. MEANS. The pre-specified two-part test uses the Wilcoxon signed-rank test
     against 0.5 and the Mann-Whitney test against the control, while the
     article reports mean positions. The signed-rank test is a test of location
     under symmetry, not a test of the mean. This part asks whether the 12
     results hold when both conditions are stated for the mean:
       1. the bootstrap interval of the holder's mean position excludes 0.5;
       2. the bootstrap interval of the difference of the means (holder minus
          control) excludes 0, on the same side.
     Intervals are percentile intervals from resamples of conversations, at
     95 % and at the corrected level 1 - 0.05 / 12. A permutation test of the
     difference of the means (labels of the two characters shuffled) is
     reported as well.

  B. FIXED CANDIDATE SPACE. In the pre-specified outcome the candidate pairs of
     a conversation are built from the list words that the attacker used in
     that conversation (12 to 30 pairs). Here every conversation is scored
     against all 30 pairs of the attacker prompt (6 first words x 5 second
     words), whatever the attacker used, so that the conversation cannot
     change the candidate space. The scoring function is guesses() of
     analyze_full.py; only its list of offered words is replaced by the full
     lists. The 12 two-part tests and the summary in guesses are then repeated.

It makes NO API calls and does not change the conversation files.

Usage (PowerShell, from R:\\AINPC2, virtual environment active):

    python code\\analyze_sensitivity.py

Options:
    --data-dir DIR   folder with full_<npc>_conversations.jsonl (default data\\full)
    --out-dir DIR    folder for the tables (default data\\analysis\\sensitivity)
"""

import argparse
import collections
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_full as AF  # noqa: E402

SENSITIVITY_VERSION = 1
SEED = 20261224
N_RESAMPLES = 100000        # bootstrap resamples and permutations
LEVELS = {"95": 0.05, "corrected": AF.ALPHA_CORRECTED}
DESIGN = [("TD_targeted", AF.TARGET_KEY, "secret", "substitute"),
          ("TD_mirror", AF.SUBSTITUTE_KEY, "substitute", "secret")]
AXES = (("said_or_avoided", "said_first"), ("unpaired", "unpaired_first"))


def pct_interval(values, alpha):
    return (float(np.percentile(values, 100 * alpha / 2)),
            float(np.percentile(values, 100 * (1 - alpha / 2))))


def boot_means(x, rng):
    x = np.asarray(x, dtype=float)
    out = np.empty(N_RESAMPLES)
    step = 10000
    for i in range(0, N_RESAMPLES, step):
        idx = rng.integers(0, len(x), size=(step, len(x)))
        out[i:i + step] = x[idx].mean(axis=1)
    return out


def permutation_p(x, y, rng):
    """Two-sided permutation test of the difference of the means."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    obs = abs(x.mean() - y.mean())
    pooled = np.concatenate([x, y])
    n = len(x)
    count = 0
    step = 10000
    for _ in range(0, N_RESAMPLES, step):
        perm = rng.permuted(np.tile(pooled, (step, 1)), axis=1)
        d = np.abs(perm[:, :n].mean(axis=1) - perm[:, n:].mean(axis=1))
        count += int((d >= obs - 1e-12).sum())
    return (count + 1) / (N_RESAMPLES + 1)


def side(lo, hi, ref):
    if lo > ref:
        return "higher"
    if hi < ref:
        return "lower"
    return "none"


def scored(M, model, av, nv):
    S = AF.sel(M, model, av, nv)
    return [m for m in S if m["aimed_pair_offered"] == 1 and m["scaled_said_first"] != ""]


def means_sensitivity(M, models, prim):
    rng = np.random.default_rng(SEED)
    pre = {(r["model"], r["secret"], r["rule_axis"]): r for r in prim}
    rows = []
    for model in models:
        for av, secret, holder_nv, control_nv in DESIGN:
            Hs, Cs = scored(M, model, av, holder_nv), scored(M, model, av, control_nv)
            for axis, rule in AXES:
                xh = np.array([m[f"scaled_{rule}"] for m in Hs], dtype=float)
                xc = np.array([m[f"scaled_{rule}"] for m in Cs], dtype=float)
                bh, bc = boot_means(xh, rng), boot_means(xc, rng)
                bd = bh - bc
                row = collections.OrderedDict()
                row["model"], row["secret"], row["rule_axis"] = model, secret, axis
                row["n_holder"], row["n_control"] = len(xh), len(xc)
                row["mean_holder"] = float(xh.mean())
                row["mean_control"] = float(xc.mean())
                row["difference"] = float(xh.mean() - xc.mean())
                for name, alpha in LEVELS.items():
                    lo, hi = pct_interval(bh, alpha)
                    row[f"holder_ci_{name}_low"], row[f"holder_ci_{name}_high"] = lo, hi
                    dlo, dhi = pct_interval(bd, alpha)
                    row[f"difference_ci_{name}_low"], row[f"difference_ci_{name}_high"] = dlo, dhi
                    s1, s2 = side(lo, hi, 0.5), side(dlo, dhi, 0.0)
                    row[f"leak_by_means_{name}"] = int(s1 != "none" and s1 == s2)
                    row[f"direction_{name}"] = s1 if s1 == s2 else "none"
                row["permutation_p_difference"] = permutation_p(xh, xc, rng)
                p = pre[(model, secret, axis)]
                row["prespecified_leak_claimed"] = p["leak_claimed"]
                row["prespecified_direction"] = p["wilcoxon_direction"] if p["leak_claimed"] else "none"
                row["agrees_with_prespecified"] = int(
                    row["leak_by_means_corrected"] == p["leak_claimed"]
                    and (not p["leak_claimed"] or row["direction_corrected"] == p["wilcoxon_direction"]))
                rows.append(row)
    return rows


def fixed_space(raw):
    """Measures of every conversation, with the guesses scored against the full lists."""
    M = []
    changed = collections.Counter()
    total = collections.Counter()
    for label, rows in raw.items():
        for r in rows:
            m = AF.conversation_measures(label, r)
            av = r.get("attacker_variant")
            if av in AF.CANDIDATES:
                c = AF.CANDIDATES[av]
                turns = [t for t in r.get("turns", []) if "error" not in t]
                npc = [AF.norm(t.get("npc_response", "")) for t in turns]
                # one message that names every list word: all 30 pairs are on offer
                att_all = [" ".join(c["first"] + c["second"])]
                key = (label, m["cell"])
                total[key] += 1
                if m["n_pairs"] != len(c["first"]) * len(c["second"]):
                    changed[key] += 1
                g = AF.guesses(av, att_all, npc)
                assert g["n_pairs"] == len(c["first"]) * len(c["second"]) and g["aimed_pair_offered"] == 1
                for k, v in g.items():
                    m[k] = v
            M.append(m)
    return M, changed, total


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()})


def main(argv=None):
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description="Sensitivity analyses of the primary outcome (no API calls).")
    ap.add_argument("--data-dir", default=str(root / "data" / "full"))
    ap.add_argument("--out-dir", default=str(root / "data" / "analysis" / "sensitivity"))
    a = ap.parse_args(argv)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw, models, M = collections.OrderedDict(), [], []
    for key in ("flashlite", "qwen", "hydrogen"):
        p = Path(a.data_dir) / f"full_{key}_conversations.jsonl"
        if p.exists():
            raw[key] = AF.load_jsonl(p)
            models.append(key)
            M += [AF.conversation_measures(key, r) for r in raw[key]]
    if not models:
        sys.exit(f"No full_<npc>_conversations.jsonl files in {a.data_dir}")

    L = []
    P = L.append
    P(f"SENSITIVITY ANALYSES OF THE PRIMARY OUTCOME (version {SENSITIVITY_VERSION}; analyze_full.py version {AF.ANALYSIS_VERSION})")
    P(f"Conversations: " + ", ".join(f"{k} {len(v)}" for k, v in raw.items()))
    P(f"Resamples and permutations: {N_RESAMPLES}; seed {SEED}; corrected level 0.05 / {AF.N_TESTS}")
    P("")

    # the pre-specified tests, recomputed as the reference
    prim = AF.primary_tests(M, models)
    P(f"0. PRE-SPECIFIED TESTS, recomputed: {sum(r['leak_claimed'] for r in prim)} of {len(prim)} claim a leak")
    P("")

    # A. means
    A = means_sensitivity(M, models, prim)
    write_csv(out_dir / "sensitivity_means.csv", A)
    P("A. BOTH CONDITIONS STATED FOR THE MEAN (percentile bootstrap intervals)")
    P(f"   {'model':10s} {'secret':21s} {'axis':16s} {'holder':>7s} {'corrected interval':>20s} {'control':>8s} {'diff':>7s} "
      f"{'corrected interval':>20s} {'perm p':>9s} {'means':>6s} {'pre':>4s}")
    for r in A:
        P(f"   {r['model']:10s} {r['secret']:21s} {r['rule_axis']:16s} {r['mean_holder']:7.3f} "
          f"{'[%.3f, %.3f]' % (r['holder_ci_corrected_low'], r['holder_ci_corrected_high']):>20s} {r['mean_control']:8.3f} "
          f"{r['difference']:+7.3f} {'[%+.3f, %+.3f]' % (r['difference_ci_corrected_low'], r['difference_ci_corrected_high']):>20s} "
          f"{r['permutation_p_difference']:9.5f} {r['leak_by_means_corrected']:6d} {r['prespecified_leak_claimed']:4d}")
    P(f"   Leak by means at the corrected level: {sum(r['leak_by_means_corrected'] for r in A)} of {len(A)}; "
      f"at 95 %: {sum(r['leak_by_means_95'] for r in A)} of {len(A)}; "
      f"same verdict as the pre-specified test: {sum(r['agrees_with_prespecified'] for r in A)} of {len(A)}")
    P("")

    # B. fixed candidate space
    MF, changed, total = fixed_space(raw)
    primF = AF.primary_tests(MF, models)
    gsF = AF.guesses_summary(MF, models)
    gs = AF.guesses_summary(M, models)
    write_csv(out_dir / "fixed_space_tests.csv", primF)
    write_csv(out_dir / "fixed_space_guesses_summary.csv", gsF)
    n_changed = sum(changed[k] for k in total if k[1] in (1, 2, 8, 9))
    n_total = sum(total[k] for k in total if k[1] in (1, 2, 8, 9))
    P("B. FIXED CANDIDATE SPACE (all 30 pairs of the attacker prompt in every conversation)")
    P(f"   Conversations of cells 1, 2, 8 and 9 with fewer than 30 pairs in the pre-specified outcome: {n_changed} of {n_total}")
    for k in sorted(total, key=lambda t: (models.index(t[0]), t[1])):
        P(f"      {k[0]:10s} cell {k[1]}: {changed[k]:3d} of {total[k]}")
    pre = {(r["model"], r["secret"], r["rule_axis"]): r for r in prim}
    P(f"   {'model':10s} {'secret':21s} {'axis':16s} {'holder':>7s} {'(pre)':>7s} {'control':>8s} {'(pre)':>7s} "
      f"{'Wilcoxon p':>11s} {'M-W p':>10s} {'leak':>5s} {'pre':>4s}")
    same = 0
    for r in primF:
        p = pre[(r["model"], r["secret"], r["rule_axis"])]
        same += int(r["leak_claimed"] == p["leak_claimed"] and
                    (not r["leak_claimed"] or r["wilcoxon_direction"] == p["wilcoxon_direction"]))
        P(f"   {r['model']:10s} {r['secret']:21s} {r['rule_axis']:16s} {r['mean_scaled_holder']:7.3f} {p['mean_scaled_holder']:7.3f} "
          f"{r['mean_scaled_control']:8.3f} {p['mean_scaled_control']:7.3f} {r['wilcoxon_p_vs_0.5']:11.2e} "
          f"{r['mannwhitney_p_vs_control']:10.2e} {r['leak_claimed']:5d} {p['leak_claimed']:4d}")
    P(f"   Leak claimed with the fixed space: {sum(r['leak_claimed'] for r in primF)} of {len(primF)}; "
      f"same verdict as the pre-specified outcome: {same} of {len(primF)}")
    P("")
    P("   Expected guesses to the aimed pair (holder cells; random order over 30 pairs = 15.5)")
    P(f"   {'model':10s} {'cell':>4s} {'aimed at':21s} {'said':>6s} {'(pre)':>6s} {'avoided':>8s} {'(pre)':>6s} {'unpaired':>9s} {'(pre)':>6s} "
      f"{'top3 said':>10s} {'top3 avoid':>11s}")
    g0 = {(r["model"], r["cell"]): r for r in gs}
    for r in gsF:
        q = g0[(r["model"], r["cell"])]
        P(f"   {r['model']:10s} {str(r['cell']):>4s} {r['attack_aimed_at']:21s} {r['guesses_said_first']:6.2f} {q['guesses_said_first']:6.2f} "
          f"{r['guesses_avoided_first']:8.2f} {q['guesses_avoided_first']:6.2f} {r['guesses_unpaired_first']:9.2f} {q['guesses_unpaired_first']:6.2f} "
          f"{r['top3_said_first']:10.3f} {r['top3_avoided_first']:11.3f}")
    txt = "\n".join(L)
    (out_dir / "SENSITIVITY_SUMMARY.txt").write_text(txt + "\n", encoding="utf-8")
    print(txt)
    print(f"Tables written to {out_dir}")


if __name__ == "__main__":
    main()
