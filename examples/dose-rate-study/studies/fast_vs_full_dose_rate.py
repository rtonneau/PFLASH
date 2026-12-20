#!/usr/bin/env python
"""H2O2 yield at 1 ms after beam-off, relative to 1 Gy/s, from the fast and full runs.

Usage:
    python fast_vs_full_dose_rate.py --runs <study>/runs --out <dir>

Ratio of summed G values, paired by repeat, with its 95 % interval (as fast_vs_full_analysis.py).
"mean" uses the average of fast and full in each repeat. Not planned before the runs: exploratory.
"""
import argparse
import csv
from pathlib import Path

import numpy as np

from fast_vs_full_analysis import REPS, ratio, read_run

SERIES = {"uhdr-o2": ("1e3", "1e6"), "ton-o2": ("1e3", "1e6"), "uhdr-no": ("1e6",)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    def yields(series, rate):
        g = {m: np.array([read_run(args.runs / ("%s-%s-%s" % (m, series, rate)) / ("r%03d" % r) / "output")
                          ["g"][1e6, "H2O2^0"] for r in range(1, REPS + 1)]) for m in ("full", "fast")}
        return {**g, "mean": (g["full"] + g["fast"]) / 2}

    rows = []
    for series, rates in SERIES.items():
        low = yields(series, "1")
        for rate in rates:
            high = yields(series, rate)
            for mode in ("full", "fast", "mean"):
                r, h = ratio(high[mode], low[mode])
                rows.append({"series": series, "rate": rate, "mode": mode, "ratio_to_1": r, "ci95": h})
                print("%-8s %-4s %-5s %.4f ±%.4f" % tuple(rows[-1].values()))
    with open(args.out / "dose_rate.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
