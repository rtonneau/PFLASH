#!/usr/bin/env python
"""Per-track (pulse) and production analysis of paired doseCutoff histories.

Usage:
    python phsp_study_analysis.py --runs-dir <run set dir> [--runs-dir ...] --out <dir> [--jobs N]

Each run is <run set dir>/<id>/output with ledger.json, species.csv, species_age.csv,
activations.csv and reactions.csv (history doseCutoff, ageGridPointsPerDecade > 0).

Definitions (N_k(a): molecules of a species in the box at age a after arrival k, from
species_age.csv; E_k: deposit of track k; base_k: N at the last age point of arrival k-1, i.e.
just before track k joins, 0 for k = 0):
  pulse increment     dN_k(a) = N_k(a) - base_k
  per-track G         G_k(a)  = 100 dN_k(a) / E_k
  per-rate pulse G    G(a)    = 100 sum_k dN_k(a) / sum_k E_k over all tracks of all realizations
                                that reach age a before the next arrival (n_tracks column).
  production          from reactions.csv: produced = products of logged reactions, consumed =
                      tracked reactants (bulk partners excluded); yield1ps = sum_k dN_k(1 ps);
                      balance residual = yield1ps + produced - consumed - N(beam-off).
Writes (all in --out):
  runs.csv            per run: rate, realization, tracks, dose, beam-off time, firstPacket..lastPacket
  beamoff_counts.csv  per run and species: N(beam-off), G(beam-off)
  paired_beamoff.csv  per rate and species: mean G, and the paired difference to rate 1 (mean, SE)
  production.csv      per rate and species: yield1ps, produced, consumed, N(beam-off) (G units,
                      ratio over realizations), residual
  pulse_g.csv         per rate, age and species: pulse G(a), n_tracks
  pulse_by_pulse.csv  per run, track and species: E_k, arrival time, base_k, G_k at 1 ps, 1, 10,
                      100 ns, 1 us (empty when the next track arrived first)
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

PULSE_AGES_NS = [0.001, 1.0, 10.0, 100.0, 1000.0]
PER_DECADE = 50


def age_bin(age_ns):
    return np.rint(np.log10(age_ns / 1e-3) * PER_DECADE).astype(int)


def analyze_run(out_dir):
    with open(os.path.join(out_dir, "ledger.json"), encoding="utf-8") as handle:
        ledger = json.load(handle)
    rate = float(ledger["rates"]["doseRate_Gy_per_s"])
    dose = ledger["dose"]
    act = pd.read_csv(os.path.join(out_dir, "activations.csv"))
    energy = act.set_index("sourceIndex")["energyDepositEv"]
    arrival = act.set_index("sourceIndex")["observedActivationTimeNs"]
    total_e = float(energy.sum())

    species = pd.read_csv(os.path.join(out_dir, "species.csv"), usecols=["timeNs", "species", "count"])
    beamoff = species[species["timeNs"] == species["timeNs"].max()].set_index("species")["count"]

    age = pd.read_csv(os.path.join(out_dir, "species_age.csv"),
                      usecols=["arrivalIndex", "ageNs", "species", "count"],
                      dtype={"arrivalIndex": np.int32, "ageNs": np.float64, "species": "category",
                             "count": np.int64})
    wide = age.pivot_table(index=["arrivalIndex", "ageNs"], columns="species", values="count",
                           fill_value=0, observed=True, aggfunc="sum")
    names = list(wide.columns)
    arr = wide.index.get_level_values(0).to_numpy()
    ages = wide.index.get_level_values(1).to_numpy()
    counts = wide.to_numpy(dtype=np.int64)
    # base_k = last row of the latest earlier arrival that has rows. An arrival followed by the
    # next one within its first sample age (< 1 ps) has no rows; its molecules are counted in the
    # next arrival's rows, so that entry carries the energy of both (merged entry).
    last_rows = np.r_[np.nonzero(np.diff(arr))[0], len(arr) - 1]
    zero = np.zeros(len(names), dtype=np.int64)
    uniq = np.unique(arr)
    base = np.stack([zero] + [counts[i] for i in last_rows[:-1]])
    prev = np.r_[-1, uniq[:-1]]
    e_track = pd.Series([float(energy.reindex(range(int(lo) + 1, int(hi) + 1)).fillna(0).sum())
                         for lo, hi in zip(prev, uniq)], index=uniq)
    pos = np.searchsorted(uniq, arr)
    dn = counts - base[pos]
    e_rows = e_track.reindex(arr).to_numpy()

    bins = age_bin(ages)
    frame = pd.DataFrame(dn, columns=names)
    frame["bin"] = bins
    frame["E"] = e_rows
    grouped = frame.groupby("bin")
    sums = grouped[names].sum()
    esum = grouped["E"].sum()
    ntr = grouped["E"].size()

    rows = []
    for a_ns in PULSE_AGES_NS:
        b = int(age_bin(np.array([a_ns]))[0])
        mask = bins == b
        sel = pd.DataFrame(dn[mask], columns=names)
        sel["arrivalIndex"] = arr[mask]
        sel = sel.groupby("arrivalIndex").first()
        for k, row in sel.iterrows():
            for s in names:
                rows.append((k, a_ns, s, row[s]))
    ptab = pd.DataFrame(rows, columns=["track", "age_ns", "species", "dN"])
    ptab = ptab.pivot_table(index=["track", "species"], columns="age_ns", values="dN").reset_index()
    ptab.columns = ["track", "species"] + ["dN_%gns" % c for c in ptab.columns[2:]]
    base_frame = pd.DataFrame(base, columns=names, index=uniq).stack().rename("base").reset_index()
    base_frame.columns = ["track", "species", "base"]
    ptab = ptab.merge(base_frame, on=["track", "species"], how="left")
    ptab["E_eV"] = e_track.reindex(ptab["track"]).to_numpy()
    ptab["arrival_ns"] = arrival.reindex(ptab["track"]).to_numpy()

    rx = pd.read_csv(os.path.join(out_dir, "reactions.csv"), keep_default_na=False,
                     usecols=["reactantA", "sourceA", "reactantB", "sourceB", "products"])
    consumed = pd.concat([rx["reactantA"], rx.loc[rx["reactantB"] != "bulk", "reactantB"]]).value_counts()
    prods = rx["products"][rx["products"] != ""].str.split(r"\s*\+\s*").explode().str.strip()
    produced = prods.value_counts()
    tracked = rx["reactantB"] != "bulk"
    inter = int(((rx["sourceA"] != rx["sourceB"]) & tracked).sum())
    y1 = frame[bins == 0].groupby(arr[bins == 0])[names].first().sum()

    return {
        "out_dir": out_dir, "rate": rate, "names": names,
        "realization_seed": ledger["seeds"]["sourceSeed"],
        "tracks": int(dose["arrivalCount"]), "dose_Gy": float(dose["final_Gy"]), "E_total": total_e,
        "firstPacket": int(dose["firstPacket"]), "lastPacket": int(dose["lastPacket"]),
        "beamoff_ns": float(species["timeNs"].max()), "allPassed": bool(ledger["checks"]["allPassed"]),
        "beamoff": beamoff.to_dict(), "consumed": consumed.to_dict(), "produced": produced.to_dict(),
        "yield1ps": y1.to_dict(), "reactions": int(len(rx)), "trackedReactions": int(tracked.sum()),
        "interTrackReactions": inter,
        "pulse": {"sums": sums, "E": esum, "n": ntr},
        "ptab": ptab,
    }


def ratio_se(y, x):
    y = np.asarray(y, float); x = np.asarray(x, float); n = len(x)
    r = y.sum() / x.sum()
    if n < 2:
        return 100 * r, float("nan")
    return 100 * r, 100 * math.sqrt(((y - r * x) ** 2).sum() / (n * (n - 1))) / x.mean()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs-dir", action="append", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--jobs", type=int, default=8)
    args = p.parse_args(argv)
    outs = []
    for d in args.runs_dir:
        for rid in sorted(os.listdir(d)):
            o = os.path.join(d, rid, "output")
            if os.path.isfile(os.path.join(o, "ledger.json")):
                outs.append(o)
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(analyze_run, outs))
    os.makedirs(args.out, exist_ok=True)
    for r in results:
        r["realization"] = int(r["realization_seed"]) - min(x["realization_seed"] for x in results)

    pd.DataFrame([{k: r[k] for k in ("rate", "realization", "tracks", "dose_Gy", "E_total", "beamoff_ns",
                                     "firstPacket", "lastPacket", "allPassed", "reactions",
                                     "trackedReactions", "interTrackReactions")} | {"run": r["out_dir"]}
                  for r in results]).sort_values(["rate", "realization"]).to_csv(
        os.path.join(args.out, "runs.csv"), index=False)
    # pairing check: same packets per realization at every rate
    pairs = defaultdict(set)
    for r in results:
        pairs[r["realization"]].add((r["firstPacket"], r["lastPacket"]))
    unpaired = [k for k, v in pairs.items() if len(v) != 1]

    species = sorted({s for r in results for s in r["names"]} | {s for r in results for s in r["beamoff"]})
    bo = pd.DataFrame([{"rate": r["rate"], "realization": r["realization"], "species": s,
                        "N": r["beamoff"].get(s, 0), "E_eV": r["E_total"],
                        "G": 100 * r["beamoff"].get(s, 0) / r["E_total"]} for r in results for s in species])
    bo.to_csv(os.path.join(args.out, "beamoff_counts.csv"), index=False)
    ref = bo[bo["rate"] == 1.0].set_index(["realization", "species"])["G"]
    rows = []
    for (rate, s), g in bo.groupby(["rate", "species"]):
        d = (g.set_index("realization")["G"] - ref.xs(s, level="species")).dropna()
        rows.append({"rate": rate, "species": s, "G_mean": g["G"].mean(),
                     "G_se": g["G"].std(ddof=1) / math.sqrt(len(g)), "n": len(g),
                     "dG_vs_rate1": d.mean(), "dG_se": d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else float("nan"),
                     "n_paired": len(d)})
    pd.DataFrame(rows).to_csv(os.path.join(args.out, "paired_beamoff.csv"), index=False)

    rows = []
    for rate in sorted({r["rate"] for r in results}):
        rr = [r for r in results if r["rate"] == rate]
        x = [r["E_total"] for r in rr]
        for s in species:
            vals = {}
            for key in ("yield1ps", "produced", "consumed", "beamoff"):
                vals[key], vals[key + "_se"] = ratio_se([r[key].get(s, 0) for r in rr], x)
            vals["residual"] = vals["yield1ps"] + vals["produced"] - vals["consumed"] - vals["beamoff"]
            rows.append({"rate": rate, "species": s, "n": len(rr)} | vals)
    pd.DataFrame(rows).to_csv(os.path.join(args.out, "production.csv"), index=False)

    rows = []
    for rate in sorted({r["rate"] for r in results}):
        rr = [r for r in results if r["rate"] == rate]
        sums = pd.concat([r["pulse"]["sums"].reindex(columns=species, fill_value=0) for r in rr]).groupby(level=0).sum()
        es = pd.concat([r["pulse"]["E"] for r in rr]).groupby(level=0).sum()
        ns = pd.concat([r["pulse"]["n"] for r in rr]).groupby(level=0).sum()
        for b in sums.index:
            for s in species:
                rows.append({"rate": rate, "age_ns": 1e-3 * 10 ** (b / PER_DECADE), "species": s,
                             "G_pulse": 100 * sums.at[b, s] / es[b], "n_tracks": int(ns[b])})
    pd.DataFrame(rows).to_csv(os.path.join(args.out, "pulse_g.csv"), index=False)

    pd.concat([r["ptab"].assign(rate=r["rate"], realization=r["realization"]) for r in results]).to_csv(
        os.path.join(args.out, "pulse_by_pulse.csv"), index=False)
    print("phsp_study_analysis: %d runs, %d species, unpaired realizations: %s, failed ledgers: %d"
          % (len(results), len(species), unpaired or "none", sum(not r["allPassed"] for r in results)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
