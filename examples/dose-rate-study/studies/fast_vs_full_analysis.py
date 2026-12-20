#!/usr/bin/env python
"""Fast against full acid-base treatment: H2O2 yield at 1 ms after beam-off.

Usage:
    python fast_vs_full_analysis.py --runs <study>/runs --out <dir>

Fast and full are paired by repeat (same tracks, same seeds). Ratio = sum of fast counts / sum of
full counts; its 95 % interval uses the spread of the paired residuals over repeats (Student t).
Pass criteria (fixed before the runs): interval within 5 % of 1 per case and within 2 % pooled
per reaction set.
"""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import t as student

CASES = ["uhdr-o2-1", "uhdr-o2-1e3", "uhdr-o2-1e6", "uhdr-no-1", "uhdr-no-1e6", "ton-o2-1", "ton-o2-1e3", "ton-o2-1e6"]
SETS = {"UhdrExample": [c for c in CASES if c.startswith("uhdr")], "Tonneau2025": [c for c in CASES if c.startswith("ton")]}
SPECIES = {"H2O2": "H2O2^0", "O2-": "O_2^-1", "OH": "°OH^0", "H2": "H_2^0"}
SUPEROXIDE = {"O_2^-1", "HO_2°^0"}
REPS = 20


def label(case):
    network, o2, rate = case.split("-")
    return "%s, %s O2, %s Gy/s" % ({"uhdr": "UhdrExample", "ton": "Tonneau2025"}[network],
                                   {"o2": "21 %", "no": "0 %"}[o2], rate)


def read_run(folder):
    """Counts by age after beam-off, G(H2O2), dose, superoxide self-reactions, wall time."""
    counts, g, dose = {}, {}, None
    with open(folder / "species_age.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            age = float(row["ageNs"])
            counts[age, row["species"]] = int(row["count"])
            g[age, row["species"]] = float(row["gFinalPer100eV"])
            dose = float(row["doseGy"])
    pairs = Counter()
    with open(folder / "reactions.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["reactantA"] in SUPEROXIDE and row["reactantB"] in SUPEROXIDE:
                pairs["superoxide"] += 1
    wall = json.loads((folder.parent / "stamp.json").read_text(encoding="utf-8"))["wallTime_s"]
    return {"counts": counts, "g": g, "dose": dose, "superoxide": pairs["superoxide"], "wall": wall}


def ratio(fast, full):
    """Ratio of sums and half-width of its paired 95 % interval."""
    fast, full = np.asarray(fast, float), np.asarray(full, float)
    n, r = len(fast), fast.sum() / full.sum()
    se = np.std(fast - r * full, ddof=1) / math.sqrt(n) / full.mean()
    return r, student.ppf(0.975, n - 1) * se


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    data = {(m, c): [read_run(args.runs / ("%s-%s" % (m, c)) / ("r%03d" % r) / "output") for r in range(1, REPS + 1)]
            for m in ("fast", "full") for c in CASES}
    for c in CASES:
        for a, b in zip(data["fast", c], data["full", c]):
            assert abs(a["dose"] - b["dose"]) < 1e-12, "pair with unequal doses in " + c
    end = max(age for age, _ in data["fast", CASES[0]][0]["counts"])
    assert end == 1e6, end

    def series(mode, case, species, age=end):
        return [run["counts"][age, SPECIES[species]] for run in data[mode, case]]

    rows = []
    for c in CASES:
        r, h = ratio(series("fast", c, "H2O2"), series("full", c, "H2O2"))
        row = {"case": c, "label": label(c), "ratio": r, "ci95": h, "limit": 0.05, "pass": abs(r - 1) + h <= 0.05}
        for m in ("fast", "full"):
            g = [run["g"][end, SPECIES["H2O2"]] for run in data[m, c]]
            row["G_" + m], row["se_" + m] = np.mean(g), np.std(g, ddof=1) / math.sqrt(REPS)
            row["wall_s_" + m] = np.mean([run["wall"] for run in data[m, c]])
            row["superoxide_" + m] = sum(run["superoxide"] for run in data[m, c])
        for s in ("O2-", "OH", "H2"):
            a, b = series("fast", c, s), series("full", c, s)
            row["n_full_" + s] = sum(b)
            row["ratio_" + s], row["ci95_" + s] = ratio(a, b) if sum(b) else (float("nan"), float("nan"))
        rows.append(row)
    pooled = []
    for name, cases in SETS.items():
        a, b = (np.sum([series(m, c, "H2O2") for c in cases], axis=0) for m in ("fast", "full"))
        r, h = ratio(a, b)
        # Check with equal weight per case: mean log-ratio of the repeat.
        logs = np.mean([np.log(series("fast", c, "H2O2")) - np.log(series("full", c, "H2O2")) for c in cases], axis=0)
        pooled.append({"set": name, "ratio": r, "ci95": h, "limit": 0.02, "pass": abs(r - 1) + h <= 0.02,
                       "ratio_equal_weight": math.exp(logs.mean()),
                       "ci95_equal_weight": student.ppf(0.975, REPS - 1) * logs.std(ddof=1) / math.sqrt(REPS)})
    ages = sorted({age for age, _ in data["fast", CASES[0]][0]["counts"]})
    by_age = [{"case": c, "ageNs": age, **dict(zip(("ratio", "ci95"), ratio(series("fast", c, "H2O2", age),
                                                                             series("full", c, "H2O2", age))))}
              for c in CASES for age in ages]
    for name, table in (("cases", rows), ("pooled", pooled), ("h2o2_by_age", by_age)):
        with open(args.out / (name + ".csv"), "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, table[0].keys())
            writer.writeheader()
            writer.writerows(table)

    fig, ax = plt.subplots(figsize=(7, 4.2), layout="constrained")
    names = [r["label"] for r in rows] + ["%s, pooled" % p["set"] for p in pooled]
    for i, r in enumerate(rows + pooled):
        y, lim = len(names) - 1 - i, 100 * r["limit"]
        ax.fill_betweenx([y - .38, y + .38], -lim, lim, color="#e3e6ea", lw=0)
        ax.errorbar(100 * (r["ratio"] - 1), y, xerr=100 * r["ci95"], fmt="s" if i >= len(rows) else "o",
                    color="#1f5a99", capsize=3, ms=5)
    ax.axvline(0, color="#555", lw=.8)
    ax.set_yticks(range(len(names)), names[::-1])
    ax.set_xlabel("H2O2 at 1 ms, fast relative to full (%), 95 % interval; grey: limit")
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(args.out / "fast_vs_full_h2o2.png", dpi=180)

    for r in rows:
        print("%-32s full %.4f±%.4f fast %.4f±%.4f ratio %.4f ±%.4f %s | O2- %.3f±%.3f OH %.3f±%.3f (n %d) H2 %.3f±%.3f | superoxide %d/%d | wall %.0f/%.0f s" % (
            r["label"], r["G_full"], r["se_full"], r["G_fast"], r["se_fast"], r["ratio"], r["ci95"],
            "PASS" if r["pass"] else "FAIL", r["ratio_O2-"], r["ci95_O2-"], r["ratio_OH"], r["ci95_OH"], r["n_full_OH"],
            r["ratio_H2"], r["ci95_H2"], r["superoxide_fast"], r["superoxide_full"], r["wall_s_fast"], r["wall_s_full"]))
    for p in pooled:
        print("%-12s pooled %.4f ±%.4f %s (equal weight %.4f ±%.4f)" % (
            p["set"], p["ratio"], p["ci95"], "PASS" if p["pass"] else "FAIL", p["ratio_equal_weight"], p["ci95_equal_weight"]))
    out = [b for b in by_age if abs(b["ratio"] - 1) > b["ci95"]]
    print("H2O2 by age: %d of %d intervals exclude 1" % (len(out), len(by_age)))
    for c in CASES:
        print(" ", c, " ".join("%g:%.3f±%.3f" % (b["ageNs"], b["ratio"], b["ci95"]) for b in by_age
                               if b["case"] == c and b["ageNs"] in (0.001, 1, 10, 100, 1000, 1e4, 1e5, 1e6)))


if __name__ == "__main__":
    main()
