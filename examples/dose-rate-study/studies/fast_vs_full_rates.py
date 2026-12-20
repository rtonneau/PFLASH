#!/usr/bin/env python
"""Rate constants that the fast and full runs really show, 0.1 to 1 ms after beam-off.

Usage:
    python fast_vs_full_rates.py --runs <study>/runs --out <dir>

k = reactions counted / integral of N_A N_B dt / (N_A V), for molecules well mixed in the 4 um box;
for A = B the pair number is N (N - 1) / 2, so k is twice the tabulated value (rate = k [A][A]).
Bulk conversions: reactions counted / integral of N dt (1/s). Errors: 1 / sqrt(count).
"""
import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

CASES = ["uhdr-o2-1", "uhdr-o2-1e3", "uhdr-o2-1e6", "uhdr-no-1", "uhdr-no-1e6", "ton-o2-1", "ton-o2-1e3", "ton-o2-1e6"]
OH, O2M, EAQ, H2O2 = "°OH^0", "O_2^-1", "e_aq^-1", "H2O2^0"
PAIRS = {"OH + O2-": (OH, O2M), "OH + OH": (OH, OH), "e_aq + OH": (EAQ, OH)}
BULK = {"OH conversion": OH, "O2- conversion": O2M, "H2O2 conversion": H2O2}
LITRES, AVOGADRO, START, END = 64e-15, 6.02214076e23, 1e5, 1e6


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in CASES:
        for mode in ("full", "fast"):
            seen, exposure = Counter(), Counter()
            for repeat in range(1, 21):
                folder = args.runs / ("%s-%s" % (mode, case)) / ("r%03d" % repeat) / "output"
                counts = defaultdict(dict)
                with open(folder / "species_age.csv", encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        counts[row["species"]][float(row["ageNs"])] = int(row["count"])
                        beam_off = float(row["timeNs"]) - float(row["ageNs"])
                ages = np.array(sorted(a for a in counts[OH] if START * .999 <= a <= END * 1.001))
                number = {s: np.array([counts[s][a] for a in ages], float) for s in (OH, O2M, EAQ, H2O2)}

                def integral(y):
                    return float(np.sum((y[1:] + y[:-1]) / 2 * np.diff(ages))) * 1e-9
                for name, (a, b) in PAIRS.items():
                    n = number[a] * (number[a] - 1) / 2 if a == b else number[a] * number[b]
                    exposure[name] += integral(n) / (AVOGADRO * LITRES)
                for name, s in BULK.items():
                    exposure[name] += integral(number[s])
                with open(folder / "reactions.csv", encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        if ages[0] < float(row["timeNs"]) - beam_off <= ages[-1]:
                            pair = sorted((row["reactantA"], row["reactantB"]))
                            for name, p in PAIRS.items():
                                seen[name] += pair == sorted(p)
                            for name, s in BULK.items():
                                seen[name] += pair == sorted((s, "bulk"))
            for name in (*PAIRS, *BULK):
                if exposure[name] > 0:
                    rows.append({"case": case, "mode": mode, "reaction": name, "count": seen[name],
                                 "rate": seen[name] / exposure[name],
                                 "se": math.sqrt(seen[name]) / exposure[name]})
                    print("%-12s %-4s %-16s n %6d  %.3g ± %.2g" % tuple(rows[-1].values()))
    with open(args.out / "effective_rates.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
