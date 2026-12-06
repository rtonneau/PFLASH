#!/usr/bin/env python
"""Beam-stop study tables: post-beam G(t) after k tracks, per dose rate (make_configs `stopTracks`).

Usage:
    python stops_analysis.py --runs-dir <run set dir> [--runs-dir ...] --out <dir> [--allow-partial]

Each run set dir holds one run per rate, stop and realization (`<id>/output/`, ids
`r<rate>_k<k>_<rep>` from make_configs.build_stop_runs). A run is read when its ledger says
`stopRule: trackCount` and `checks.allPassed`; a failed or missing run stops the analysis unless
--allow-partial. Only realizations present for every (rate, stop) of the input enter the tables, so
all rates and stops stay paired.

Outputs (all G by the energy deposited up to the stop, ratio estimator with delta-method SE over the
realizations, as analyze.py):
  postbeam.csv      rate_Gy_s,trackCount,ageNs,species,doseGy,G,G_se,N,N_se,dN,dN_se,n
                    the last arrival's age grid (species_age.csv): age 1 ps is the beam-off state,
                    dN = N(age) - N(1 ps) per realization
  stops_summary.csv rate_Gy_s,trackCount,species,doseGy,G_<age>,G_<age>_se ... for ages 1 ps, 1 ns,
                    10 ns, 100 ns, 1 us after the last track
  beam_time.csv     rate_Gy_s,timeNs,species,G,G_se,doseGy,n: the common grid of the largest stop
                    (beam-on and post-beam, absolute time from the first track)
"""
import argparse
import csv
import json
import math
import os
import re
import sys
from collections import defaultdict

from analyze import ratio_estimate

ID = re.compile(r"^r(?P<rate>[^_]+)_k(?P<k>\d+)_(?P<rep>\d+)$")
SUMMARY_AGES_NS = (1e-3, 1.0, 10.0, 100.0, 1000.0)


def age_label(age_ns):
    return {1e-3: "1ps", 1.0: "1ns", 10.0: "10ns", 100.0: "100ns", 1000.0: "1us"}[age_ns]


def read_ledger(out_dir):
    with open(os.path.join(out_dir, "ledger.json"), encoding="utf-8") as handle:
        ledger = json.load(handle)
    dose = ledger["dose"]
    return {"ok": bool(ledger.get("checks", {}).get("allPassed")) and dose.get("stopRule") == "trackCount",
            "rate": float(ledger["rates"]["doseRate_Gy_per_s"]), "k": int(dose["trackCount"]),
            "E": float(dose["finalEnergy_eV"]), "dose": float(dose["final_Gy"]),
            "beamOff": float(dose["beamOff_ns"]), "end": float(dose["chemistryEnd_ns"])}


def read_age(out_dir):
    """-> {ageNs: {species: count}} of species_age.csv (one arrival: the last)."""
    table = defaultdict(dict)
    arrivals = set()
    with open(os.path.join(out_dir, "species_age.csv"), newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            arrivals.add(row["arrivalIndex"])
            table[float(row["ageNs"])][row["species"]] = float(row["count"])
    if len(arrivals) > 1:
        raise ValueError("%s: species_age.csv holds %d arrivals; ageGridArrivals = last expected"
                         % (out_dir, len(arrivals)))
    return table


def read_common(out_dir):
    """-> {timeNs: ({species: count}, energy, dose)} of species.csv."""
    table = {}
    with open(os.path.join(out_dir, "species.csv"), newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            t = float(row["timeNs"])
            counts = table.setdefault(t, ({}, float(row["energyDepositEv"]), float(row["doseGy"])))[0]
            counts[row["species"]] = float(row["count"])
    return table


def mean_se(values):
    n = len(values)
    if n == 0:
        return float("nan"), float("nan")
    m = sum(values) / n
    if n < 2:
        return m, float("nan")
    return m, math.sqrt(sum((v - m) ** 2 for v in values) / (n - 1) / n)


def collect(runs_dirs, allow_partial):
    """-> {(rate, k): {rep: out_dir}} of the passed runs, then paired to common realizations."""
    found, problems = defaultdict(dict), []
    for runs_dir in runs_dirs:
        for name in sorted(os.listdir(runs_dir)):
            m = ID.match(name)
            if not m:
                continue
            out = os.path.join(runs_dir, name, "output")
            try:
                ledger = read_ledger(out)
            except (OSError, KeyError, ValueError) as error:
                problems.append("%s: %s" % (name, error))
                continue
            if not ledger["ok"]:
                problems.append("%s: checks failed or not a trackCount run" % name)
                continue
            found[(ledger["rate"], ledger["k"])][int(m.group("rep"))] = (out, ledger)
    if problems and not allow_partial:
        raise ValueError("unusable runs (use --allow-partial to skip them):\n  " + "\n  ".join(problems))
    if not found:
        raise ValueError("no run found")
    common = set.intersection(*(set(v) for v in found.values()))
    if not common:
        raise ValueError("no realization is complete for every rate and stop")
    paired = {key: {rep: runs[rep] for rep in sorted(common)} for key, runs in found.items()}
    return paired, problems, sorted(common)


def tables(paired):
    post, summary, beam = [], [], []
    k_max = max(k for _, k in paired)
    for (rate, k) in sorted(paired):
        runs = paired[(rate, k)]
        ages = {rep: read_age(out) for rep, (out, _) in runs.items()}
        energies = {rep: ledger["E"] for rep, (_, ledger) in runs.items()}
        dose = mean_se([ledger["dose"] for _, ledger in runs.values()])[0]
        reps = sorted(runs)
        age_points = sorted(set.intersection(*(set(a) for a in ages.values())))
        species = sorted(set.intersection(*(set(ages[r][age_points[0]]) for r in reps)))
        first = age_points[0]
        by_age = {}
        for age in age_points:
            for s in species:
                ns = [ages[r][age][s] for r in reps]
                g, g_se = ratio_estimate(ns, [energies[r] for r in reps])
                n_mean, n_se = mean_se(ns)
                dn_mean, dn_se = mean_se([ages[r][age][s] - ages[r][first][s] for r in reps])
                post.append({"rate_Gy_s": rate, "trackCount": k, "ageNs": age, "species": s, "doseGy": dose,
                             "G": g, "G_se": g_se, "N": n_mean, "N_se": n_se, "dN": dn_mean, "dN_se": dn_se,
                             "n": len(reps)})
                by_age[(age, s)] = (g, g_se)
        for s in species:
            row = {"rate_Gy_s": rate, "trackCount": k, "species": s, "doseGy": dose}
            for target in SUMMARY_AGES_NS:
                # The age-grid point closest to the target (relative), never past the last one.
                age = min(age_points, key=lambda a: abs(math.log10(a / target)))
                g, g_se = by_age[(age, s)]
                row["G_" + age_label(target)], row["G_" + age_label(target) + "_se"] = g, g_se
            summary.append(row)
        if k == k_max:
            commons = {rep: read_common(out) for rep, (out, _) in runs.items()}
            times = sorted(set.intersection(*(set(c) for c in commons.values())))
            for t in times:
                for s in species:
                    ns = [commons[r][t][0].get(s, 0.0) for r in reps]
                    es = [commons[r][t][1] for r in reps]
                    if sum(es) <= 0:
                        continue
                    g, g_se = ratio_estimate(ns, es)
                    beam.append({"rate_Gy_s": rate, "timeNs": t, "species": s, "G": g, "G_se": g_se,
                                 "doseGy": mean_se([commons[r][t][2] for r in reps])[0],
                                 "n": len(reps)})
    return post, summary, beam


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("%.10g" % v if isinstance(v, float) else v) for k, v in row.items()})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs-dir", action="append", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args(argv)
    try:
        paired, problems, reps = collect(args.runs_dir, args.allow_partial)
        post, summary, beam = tables(paired)
    except (ValueError, OSError) as error:
        print("stops_analysis: " + str(error), file=sys.stderr)
        return 2
    os.makedirs(args.out, exist_ok=True)
    write_csv(os.path.join(args.out, "postbeam.csv"), post)
    write_csv(os.path.join(args.out, "stops_summary.csv"), summary)
    write_csv(os.path.join(args.out, "beam_time.csv"), beam)
    with open(os.path.join(args.out, "stops_analysis.json"), "w", encoding="utf-8") as handle:
        json.dump({"realizations": reps, "cells": len(paired), "skipped": problems}, handle, indent=2)
    print("stops_analysis: %d (rate, stop) cells x %d paired realizations, %d skipped"
          % (len(paired), len(reps), len(problems)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
