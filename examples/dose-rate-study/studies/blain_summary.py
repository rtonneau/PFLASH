#!/usr/bin/env python
"""G-values at beam-off and at the end of the post-beam window, paired against the lowest rate.

Usage:
    python blain_summary.py --runs-dir <run set dir> [--runs-dir ...] --out <dir>

Each run set holds one dose rate of one medium (<set>/<id>/output with ledger.json and species.csv,
history doseCutoff). Runs without a ledger.json are skipped (still running). Realizations are
paired by run-id suffix (r1_003 and r1e6_003 share track history 003).

Per run and species: N at beam-off (species.csv row at ledger dose.beamOff_ns) and at the end
(last row, beam-off + postBeam_ns); G = 100 N / E(beam-off).
Writes (in --out):
  per_run.csv   medium,rate,realization,species,G_beamoff,G_end
  summary.csv   medium,rate,species,n,G_beamoff,SE_beamoff,G_end,SE_end,
                ratio_end_vs_ref,SE_ratio_end,n_paired,ref_rate  (ratio = mean over the paired
                realizations of G_end(rate)/G_end(ref), SE = sd/sqrt(n))
"""
import argparse
import json
import math
import os
import re
from collections import defaultdict

import pandas as pd


def read_run(out_dir):
    with open(os.path.join(out_dir, "ledger.json"), encoding="utf-8") as handle:
        ledger = json.load(handle)
    rate = float(ledger["rates"]["doseRate_Gy_per_s"])
    o2 = float(ledger.get("mediumSettings", {}).get("o2Percent", 0) or 0)
    beam_off = float(ledger["dose"]["beamOff_ns"])
    sp = pd.read_csv(os.path.join(out_dir, "species.csv"))
    times = sp["timeNs"].unique()
    t_off = times[abs(times - beam_off) <= 1e-6 * beam_off]
    if len(t_off) == 0:
        t_off = [times[times <= beam_off].max()]
    off = sp[sp["timeNs"] == t_off[0]]
    end = sp[sp["timeNs"] == times.max()]
    energy = float(off["energyDepositEv"].iloc[0])
    g_off = (100.0 * off.set_index("species")["count"] / energy).to_dict()
    g_end = (100.0 * end.set_index("species")["count"] / energy).to_dict()
    return ("O2 21%" if o2 > 0 else "no O2"), rate, g_off, g_end


def mean_se(values):
    n = len(values)
    if n == 0:
        return float("nan"), float("nan")
    m = sum(values) / n
    if n < 2:
        return m, float("nan")
    sd = math.sqrt(sum((v - m) ** 2 for v in values) / (n - 1))
    return m, sd / math.sqrt(n)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", action="append", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    rows = []
    for d in args.runs_dir:
        for rid in sorted(os.listdir(d)):
            o = os.path.join(d, rid, "output")
            if not os.path.isfile(os.path.join(o, "ledger.json")):
                continue
            real = re.search(r"_(\d+)$", rid).group(1)
            medium, rate, g_off, g_end = read_run(o)
            for s in sorted(set(g_off) | set(g_end)):
                rows.append({"medium": medium, "rate": rate, "realization": real, "species": s,
                             "G_beamoff": g_off.get(s, 0.0), "G_end": g_end.get(s, 0.0)})
    per_run = pd.DataFrame(rows)
    per_run.to_csv(os.path.join(args.out, "per_run.csv"), index=False)

    out = []
    for (medium, species), grp in per_run.groupby(["medium", "species"]):
        ref_rate = grp["rate"].min()
        ref = grp[grp["rate"] == ref_rate].set_index("realization")["G_end"]
        for rate, g in grp.groupby("rate"):
            gb, seb = mean_se(list(g["G_beamoff"]))
            ge, see = mean_se(list(g["G_end"]))
            ratios = [v / ref[r] for r, v in zip(g["realization"], g["G_end"]) if r in ref and ref[r] > 0]
            rm, rse = mean_se(ratios)
            out.append({"medium": medium, "rate": rate, "species": species, "n": len(g),
                        "G_beamoff": gb, "SE_beamoff": seb, "G_end": ge, "SE_end": see,
                        "ratio_end_vs_ref": rm, "SE_ratio_end": rse, "n_paired": len(ratios),
                        "ref_rate": ref_rate})
    pd.DataFrame(out).sort_values(["medium", "species", "rate"]).to_csv(
        os.path.join(args.out, "summary.csv"), index=False)
    print(f"blain_summary: {len(per_run.groupby(['medium', 'rate', 'realization']))} runs")


if __name__ == "__main__":
    main()
