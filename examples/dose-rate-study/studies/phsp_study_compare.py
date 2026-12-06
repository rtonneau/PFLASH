#!/usr/bin/env python
"""Dose-, integral- and normalized-time comparison of e_aq and OH across dose rates.

Usage:
    python phsp_study_compare.py --runs-dir <run set dir> [--runs-dir ...] --out <dir> [--jobs N]

Inputs per run (<run set dir>/<id>/output, history doseCutoff): ledger.json, activations.csv,
species_age.csv (every species, per arrival, 50 ages per decade), reactions.csv (source of each
reactant). The box is the 4 um reflecting box of the ledger; concentrations are counts / (N_A V).

A. Absorbed dose.  For every track k: cumulative dose D_k (deposit up to and including k), counts
   just before k (base_k = last row of the previous arrival) and just after k (first row, 1 ps),
   and the cumulative number of molecules consumed by reactions before k, split by channel class.
   Binned on D (0.02 Gy), mean over realizations.  G_cum(D) = 100 N_after / E_cum.
   Removal per dose (ROD-like, uM/Gy) is the slope of the cumulative consumption.
B. Time integrals over the exposure (first track to beam-off = last arrival):
   AUC = integral N dt, the counts held constant between the last age row of an arrival and the
   next arrival.  history stops at beam-off, so the tail after it is missing.  Bounds on the full
   AUC: lower = exposure AUC; upper = exposure AUC + N(beam-off) * tau_bulk, tau_bulk the
   first-order lifetime against the pH 7 buffer and water alone (any tracked partner only
   shortens it).  Integrated reaction fluxes: every logged reaction that consumes e_aq or OH,
   by partner and class: bulk (partner source -2: H3Op(B), OHm(B), H2O), intra-track (same
   source, neither reactant mixed), inter-track (otherwise).
C. Normalized time.  Mean concentration in 100 bins of t / T_irr (T_irr = beam-off time of the
   run).  Per-track response: for each track that is the only one in the box during its first
   age a (next arrival later than a), the fate of its own e_aq / OH (reaction log, consumed
   molecules whose source is that track) at ages 1, 10, 100, 1000 ns, against the background
   scavenging capacity k_s = sum_X k(S + X) [X]_bg left by the earlier tracks (s^-1).
   Arrivals merged into the next one (< 1 ps apart) are left out of the per-track response.

Writes in --out: dose_tracks.csv (per run and track), dose_binned.csv, auc.csv, auc_runs.csv,
flux.csv, tnorm.csv, track_response.csv, track_response_binned.csv, and figures A_dose.png,
B_integrals.png, C_tnorm.png, C_track_response.png.
"""
import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

AVOGADRO = 6.02214076e23
EAQ, OH = "e_aq^-1", "°OH^0"
TARGETS = {EAQ: "e_aq", OH: "OH"}
CLASSES = ("intra", "inter", "bulk")
RESPONSE_AGES_NS = (1.0, 10.0, 100.0, 1e3, 1e4, 1e5, 1e6)
ALONE_AGES_NS = (1.0, 10.0, 100.0, 1e3)        # conditional: no other arrival during the age
LIFE_AGES_NS = (1e3, 1e4, 1e5, 1e6)            # unconditional: arrival + age before beam-off
DOSE_BIN_GY = 0.02
TNORM_BINS = 100

# PureWater rate constants (M^-1 s^-1) of examples/dose-rate-study/src/PureWaterReactions.cc,
# partners of e_aq and OH among the tracked species (output names of species_age.csv).
K_EAQ = {"°OH^0": 2.95e10, "H^0": 2.65e10, "e_aq^-1": 0.5e10, "H2O2^0": 1.41e10,
         "H3O^1": 2.11e10, "O_2^0": 1.74e10, "O_2^-1": 1.3e10, "HO_2^-1": 3.51e9,
         "O^-1": 2.31e10, "HO_2°^0": 1.29e10}
K_OH = {"e_aq^-1": 2.95e10, "°OH^0": 0.44e10, "H^0": 1.44e10, "OH^-1": 1.27e10,
        "O_2^-1": 1.07e10, "HO_2°^0": 7.9e9, "HO_2^-1": 8.32e9, "O^-1": 1.0e9,
        "O_3^-1": 8.5e9, "H2O2^0": 2.88e7, "H_2^0": 3.28e7, "°O^0": 2.0e10}
K_BG = {EAQ: K_EAQ, OH: K_OH}
# first-order bulk loss at pH 7 (PureWater bulk list): e_aq + H3Op(B) 2.11e10 * 1e-7, e_aq + H2O
# 15.7 * 55.3; OH + OHm(B) 1.27e10 * 1e-7, OH + H2O 0.0602.
K_BULK_S = {EAQ: 2.11e10 * 1e-7 + 15.7 * 55.3}

# Homogeneous tail after beam-off: the PureWater network of PureWaterReactions.cc (M^-1 s^-1),
# bulk partners folded into first-order constants at pH 7 (H3Op(B) = OHm(B) = 1e-7 M, H2O 55.3 M).
# The bulk entries of reaction types 6, 7 and 8 (O2m + H3Op(B), HO2 + H2O, HO2m + H2O,
# H2O2 + OHm(B), OH + OHm(B), Om + H2O) are left out, as in the simulation: G4ChemEquilibrium
# finds its reactants in the reaction table, which holds no bulk reaction in `history`, so
# G4DNAScavengerProcess never fires them.
_E, _OH, _H, _H2, _OHM, _H3O, _H2O2, _O2 = ("e_aq^-1", "°OH^0", "H^0", "H_2^0", "OH^-1", "H3O^1",
                                            "H2O2^0", "O_2^0")
_OM, _HO2, _HO2M, _O2M, _O3M, _OXY = "O^-1", "HO_2°^0", "HO_2^-1", "O_2^-1", "O_3^-1", "°O^0"
NETWORK = [  # (reactant A, reactant B or None for first order, k, products)
    (_H, _H, 1.2e10, [_H2]), (_E, _H, 2.65e10, [_H2, _OHM]), (_E, _E, 0.5e10, [_H2, _OHM, _OHM]),
    (_H3O, _OHM, 1.43e11, []), (_E, _OH, 2.95e10, [_OHM]), (_OH, _OH, 0.44e10, [_H2O2]),
    (_E, _H2O2, 1.41e10, [_OHM, _OH]), (_E, _H3O, 2.11e10, [_H]), (_OH, _H, 1.44e10, []),
    (_E, _O2, 1.74e10, [_O2M]), (_H, _O2, 2.1e10, [_HO2]), (_OM, _O2, 3.7e9, [_O3M]),
    (_H, _OM, 2.0e10, [_OHM]), (_H3O, _O3M, 9.0e10, [_OH, _O2]), (_OXY, _OH, 2.0e10, [_HO2]),
    (_O2M, _O2M, 1.0e2, [_H2O2, _O2, _OHM, _OHM]), (_H, _HO2, 1.0e10, [_H2O2]),
    (_H, _O2M, 1.0e10, [_HO2M]), (_OH, _O2M, 1.07e10, [_O2, _OHM]),
    (_E, _O2M, 1.3e10, [_H2O2, _OHM, _OHM]), (_E, _HO2M, 3.51e9, [_OM, _OHM]),
    (_E, _OM, 2.31e10, [_OHM, _OHM]), (_H3O, _O2M, 4.78e10, [_HO2]), (_H3O, _HO2M, 4.78e10, [_H2O2]),
    (_H3O, _OM, 4.78e10, [_OH]), (_E, _HO2, 1.29e10, [_HO2M]), (_OH, _OHM, 1.27e10, [_OM]),
    (_OH, _HO2, 7.9e9, [_O2]), (_OH, _HO2M, 8.32e9, [_HO2, _OHM]), (_OH, _OM, 1.0e9, [_HO2M]),
    (_OH, _O3M, 8.5e9, [_O2M, _HO2]), (_OHM, _HO2, 1.27e10, [_O2M]), (_H2O2, _OHM, 1.3e10, [_HO2M]),
    (_H2O2, _OM, 5.55e8, [_HO2, _OHM]), (_H2, _OM, 1.21e8, [_H, _OHM]),
    (_O2M, _OM, 6.0e8, [_O2, _OHM, _OHM]), (_HO2M, _OM, 3.5e8, [_O2M, _OHM]),
    (_OM, _OM, 1.0e8, [_H2O2, _OHM, _OHM]), (_OM, _O3M, 7.0e8, [_O2M, _O2M]),
    (_H, _OHM, 2.51e7, [_E]), (_H, _H2O2, 3.5e7, [_OH]), (_OH, _H2O2, 2.88e7, [_HO2]),
    (_OH, _H2, 3.28e7, [_H]), (_HO2, _HO2, 9.8e5, [_H2O2, _O2]), (_HO2, _O2M, 9.7e7, [_HO2M, _O2]),
    # bulk, first order (s^-1)
    (_H, None, 6.32 + 2.49e7 * 1e-7, [_E]), (_E, None, 2.11e10 * 1e-7 + 15.7 * 55.3, [_H]),
    (_O2M, None, 0.15 * 55.3, [_HO2]), (_HO2, None, 1.27e10 * 1e-7, [_O2M]),
    (_HO2M, None, 4.78e10 * 1e-7, [_H2O2]), (_OM, None, 9.56e10 * 1e-7, [_OH]),
    (_O3M, None, 9.0e10 * 1e-7, [_OH, _O2]), (_O3M, None, 2.66e3, [_OM, _O2]),
    (_H2O2, None, 7.86e-2, [_HO2M]), (_OH, None, 0.060176635, [_OM]),
    (_OHM, None, 1.13e11 * 1e-7, []), (_H3O, None, 1.13e11 * 1e-7, []),
]
TAIL_END_S = 10.0


def tail_ode(n_off, names, count_to_m):
    """Homogeneous chemistry after beam-off from the beam-off counts n_off (one per name).
    Returns AUC (molecule ns) and consumption per reaction (molecules) of e_aq and OH, and the
    counts left at TAIL_END_S."""
    from scipy.integrate import solve_ivp
    sp = sorted({x for r in NETWORK for x in (r[0], r[1]) + tuple(r[3]) if x} | set(names))
    ix = {s: i for i, s in enumerate(sp)}
    ns, nr = len(sp), len(NETWORK)
    a_i = np.array([ix[r[0]] for r in NETWORK])
    b_i = np.array([ix[r[1]] if r[1] else -1 for r in NETWORK])
    k = np.array([r[2] for r in NETWORK])
    nu = np.zeros((ns, nr))
    for j, (a, b, _, prods) in enumerate(NETWORK):
        nu[ix[a], j] -= 1
        if b:
            nu[ix[b], j] -= 1
        for p in prods:
            nu[ix[p], j] += 1
    c0 = np.zeros(ns)
    for s, n in zip(names, n_off):
        c0[ix[s]] = n * count_to_m
    first = b_i < 0
    e_i, oh_i = ix[EAQ], ix[OH]

    def rates(c):
        cb = np.where(first, 1.0, c[np.where(first, 0, b_i)])
        return k * c[a_i] * cb

    def f(_, y):
        c = np.clip(y[:ns], 0, None)
        r = rates(c)
        return np.concatenate([nu @ r, [c[e_i], c[oh_i]], r])

    y0 = np.concatenate([c0, np.zeros(2 + nr)])
    sol = solve_ivp(f, (0, TAIL_END_S), y0, method="LSODA", rtol=1e-7, atol=1e-6 * count_to_m)
    y = sol.y[:, -1]
    ext = y[ns + 2:] / count_to_m                                # reaction events (molecules)
    cons = {}
    for s in (EAQ, OH):
        per = {}
        for j, (a, b, _, _) in enumerate(NETWORK):
            m = (a == s) + (b == s)
            if m:
                partner = "bulk" if b is None else (b if a == s else a)
                per[partner] = per.get(partner, 0.0) + m * ext[j]
        cons[s] = per
    return {"auc": y[ns:ns + 2] / count_to_m * 1e9, "consumed": cons,
            "left": y[[e_i, oh_i]] / count_to_m, "ok": bool(sol.success)}


def classify(rx, own):
    """Rows of rx consuming species `own`: (source of the consumed molecule, class, time, partner)."""
    out = []
    for me, other in (("A", "B"), ("B", "A")):
        sel = rx[rx["reactant" + me] == own]
        src_o = sel["source" + other].to_numpy()
        same = (sel["source" + me].to_numpy() == src_o) & (sel["mixed" + me].to_numpy() == 0) \
            & (sel["mixed" + other].to_numpy() == 0)
        cls = np.where(src_o == -2, 2, np.where(same, 0, 1))
        out.append(pd.DataFrame({"source": sel["source" + me].to_numpy(), "cls": cls,
                                 "t": sel["timeNs"].to_numpy(),
                                 "partner": sel["reactant" + other].to_numpy()}))
    return pd.concat(out, ignore_index=True)


def analyze_run(out_dir):
    with open(os.path.join(out_dir, "ledger.json"), encoding="utf-8") as handle:
        ledger = json.load(handle)
    rate = float(ledger["rates"]["doseRate_Gy_per_s"])
    half_nm = float(ledger["settings"]["reflectingHalfBox_nm"])
    vol_l = (2 * half_nm * 1e-8) ** 3                   # nm -> dm, dm^3 = L
    to_um = 1e6 / (AVOGADRO * vol_l)                    # count -> uM
    act = pd.read_csv(os.path.join(out_dir, "activations.csv"))
    energy = act.set_index("sourceIndex")["energyDepositEv"]
    arrival = act.set_index("sourceIndex")["observedActivationTimeNs"]
    e_total = float(energy.sum())
    gy_per_ev = float(ledger["dose"]["final_Gy"]) / e_total

    age = pd.read_csv(os.path.join(out_dir, "species_age.csv"),
                      usecols=["arrivalIndex", "ageNs", "timeNs", "species", "count"],
                      dtype={"arrivalIndex": np.int32, "ageNs": np.float64, "timeNs": np.float64,
                             "species": "category", "count": np.int64})
    wide = age.pivot_table(index=["arrivalIndex", "ageNs", "timeNs"], columns="species", values="count",
                           fill_value=0, observed=True, aggfunc="sum")
    del age
    names = list(wide.columns)
    col = {s: i for i, s in enumerate(names)}
    arr = wide.index.get_level_values(0).to_numpy()
    ages = wide.index.get_level_values(1).to_numpy()
    times = wide.index.get_level_values(2).to_numpy()
    counts = wide.to_numpy(dtype=np.int64)
    del wide

    uniq, first_rows = np.unique(arr, return_index=True)
    last_rows = np.r_[first_rows[1:] - 1, len(arr) - 1]
    prev = np.r_[-1, uniq[:-1]]
    merged = (uniq - prev) > 1                          # entry carries an arrival without rows
    e_entry = np.array([float(energy.reindex(range(int(lo) + 1, int(hi) + 1)).fillna(0).sum())
                        for lo, hi in zip(prev, uniq)])
    e_cum = np.cumsum(e_entry)
    zero = np.zeros(len(names), dtype=np.int64)
    base = np.vstack([zero] + [counts[i] for i in last_rows[:-1]])
    after = counts[first_rows]
    t_arr = arrival.reindex(uniq).to_numpy()
    beamoff = float(max(times.max(), arrival.max()))

    # --- reactions: consumption of e_aq and OH by class
    rx = pd.read_csv(os.path.join(out_dir, "reactions.csv"), keep_default_na=False,
                     usecols=["timeNs", "reactantA", "sourceA", "mixedA", "reactantB", "sourceB", "mixedB"])
    cons = {s: classify(rx, s) for s in TARGETS}
    n_rx = len(rx)
    del rx

    flux = []
    for s, c in cons.items():
        g = c.groupby(["partner", "cls"]).size()
        for (partner, cl), n in g.items():
            flux.append({"species": TARGETS[s], "partner": partner, "class": CLASSES[cl], "n": int(n)})

    # --- A: per-track table
    dose_rows = {"track": uniq, "arrival_ns": t_arr, "E_eV": e_entry, "D_Gy": e_cum * gy_per_ev,
                 "E_cum_eV": e_cum, "merged": merged}
    for s, short in TARGETS.items():
        dose_rows["before_" + short] = base[:, col[s]]
        dose_rows["after_" + short] = after[:, col[s]]
        c = cons[s]
        for ci, cl in enumerate(CLASSES):
            tt = np.sort(c.loc[c["cls"] == ci, "t"].to_numpy())
            dose_rows["consumed_%s_%s" % (short, cl)] = np.searchsorted(tt, t_arr, side="left")
    dose_tab = pd.DataFrame(dose_rows)

    # --- B and C: hold-augmented timeline of e_aq and OH
    idx = [col[s] for s in TARGETS]
    t_line = np.concatenate([times, t_arr[1:] - 1e-9])
    n_line = np.vstack([counts[:, idx], counts[last_rows[:-1]][:, idx]]).astype(float)
    order = np.argsort(t_line, kind="stable")
    t_line, n_line = t_line[order], n_line[order]
    t_line = np.r_[0.0, t_line]
    n_line = np.vstack([after[0, idx].astype(float), n_line])
    cum = np.vstack([np.zeros(2), np.cumsum(0.5 * (n_line[1:] + n_line[:-1]) * np.diff(t_line)[:, None], axis=0)])
    edges = np.linspace(0, beamoff, TNORM_BINS + 1)
    cum_e = np.column_stack([np.interp(edges, t_line, cum[:, j]) for j in range(2)])
    tbin = np.diff(cum_e, axis=0) / np.diff(edges)[:, None]       # mean count per bin
    auc = cum[-1]                                                 # molecule ns
    n_off = counts[last_rows[-1], idx]
    tail = tail_ode(counts[last_rows[-1]], names, to_um * 1e-6)

    # --- C: per-track response (own molecules, reaction log), background capacity
    resp = pd.DataFrame({"track": uniq, "E_eV": e_entry, "arrival_ns": t_arr, "merged": merged,
                         "gap_ns": np.r_[t_arr[1:], np.inf] - t_arr, "to_beamoff_ns": beamoff - t_arr})
    for s, short in TARGETS.items():
        ks = np.zeros(len(uniq))
        for partner, k in K_BG[s].items():
            if partner in col:
                ks += k * base[:, col[partner]] * to_um * 1e-6
        resp["ks_" + short] = ks
        resp["bg_" + short] = base[:, col[s]]
        resp["n0_" + short] = after[:, col[s]] - base[:, col[s]]
        c = cons[s]
        c = c[c["source"] >= 0]
        c_age = c["t"].to_numpy() - arrival.reindex(c["source"]).to_numpy()
        for a in RESPONSE_AGES_NS:
            ok = c_age <= a
            for ci, cl in enumerate(CLASSES):
                n = pd.Series(1, index=c["source"].to_numpy()[ok & (c["cls"].to_numpy() == ci)]).groupby(level=0).sum()
                resp["%s_%s_%gns" % (short, cl, a)] = n.reindex(uniq).fillna(0).to_numpy()
        # increment-based pulse G for comparison (includes the background's own decay)
        for a in ALONE_AGES_NS:
            b = np.rint(np.log10(ages / 1e-3) * 50).astype(int) == int(round(np.log10(a / 1e-3) * 50))
            dn = pd.Series(counts[b, col[s]] - base[np.searchsorted(uniq, arr[b]), col[s]], index=arr[b])
            dn = dn.groupby(level=0).first()
            resp["dN_%s_%gns" % (short, a)] = dn.reindex(uniq).to_numpy()

    return {"out_dir": out_dir, "rate": rate, "seed": int(ledger["seeds"]["sourceSeed"]),
            "dose_Gy": float(ledger["dose"]["final_Gy"]), "E_total": e_total, "beamoff_ns": beamoff,
            "to_um": to_um, "tracks": int(ledger["dose"]["arrivalCount"]), "reactions": n_rx,
            "auc": auc, "n_off": n_off, "tail": tail, "tbin": tbin, "flux": flux, "dose_tab": dose_tab, "resp": resp}


def mean_se(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return float("nan"), float("nan"), 0
    return x.mean(), (x.std(ddof=1) / math.sqrt(len(x)) if len(x) > 1 else float("nan")), len(x)


def rate_label(r):
    return "%g Gy/s" % r if r < 1e3 else "1e%d Gy/s" % round(math.log10(r))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs-dir", action="append", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--jobs", type=int, default=6)
    args = p.parse_args(argv)
    outs = []
    for d in args.runs_dir:
        for rid in sorted(os.listdir(d)):
            o = os.path.join(d, rid, "output")
            if os.path.isfile(os.path.join(o, "ledger.json")):
                outs.append(o)
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(analyze_run, outs))
    seed0 = min(r["seed"] for r in results)
    for r in results:
        r["realization"] = r["seed"] - seed0
    os.makedirs(args.out, exist_ok=True)
    rates = sorted({r["rate"] for r in results})
    to_um = results[0]["to_um"]

    # ---------------- A
    dt = pd.concat([r["dose_tab"].assign(rate=r["rate"], realization=r["realization"]) for r in results])
    dt.to_csv(os.path.join(args.out, "dose_tracks.csv"), index=False)
    dt["Dbin"] = np.floor(dt["D_Gy"] / DOSE_BIN_GY).astype(int)
    value_cols = [c for c in dt.columns if c.startswith(("before_", "after_", "consumed_"))]
    per_run = dt.groupby(["rate", "realization", "Dbin"])[value_cols + ["E_cum_eV"]].mean().reset_index()
    for short in TARGETS.values():
        per_run["G_" + short] = 100 * per_run["after_" + short] / per_run["E_cum_eV"]
    rows = []
    for (rate, b), g in per_run.groupby(["rate", "Dbin"]):
        row = {"rate": rate, "D_Gy": (b + 0.5) * DOSE_BIN_GY, "n_runs": len(g)}
        for c in value_cols + ["G_e_aq", "G_OH"]:
            m, se, _ = mean_se(g[c])
            scale = 1.0 if c.startswith("G_") else to_um
            row[c + ("" if c.startswith("G_") else "_uM")] = m * scale
            row[c + ("_se" if c.startswith("G_") else "_uM_se")] = se * scale
        rows.append(row)
    dose_binned = pd.DataFrame(rows)
    dose_binned.to_csv(os.path.join(args.out, "dose_binned.csv"), index=False)

    # ---------------- B
    auc_rows = []
    for r in results:
        row = {"rate": r["rate"], "realization": r["realization"], "dose_Gy": r["dose_Gy"],
               "beamoff_ns": r["beamoff_ns"], "tracks": r["tracks"]}
        for j, (s, short) in enumerate(TARGETS.items()):
            auc_um_s = r["auc"][j] * to_um * 1e-9
            tail_est = r["tail"]["auc"][j] * to_um * 1e-9
            row.update({"AUC_%s_exposure_uMs" % short: auc_um_s, "N_off_%s_uM" % short: r["n_off"][j] * to_um,
                        "AUC_%s_tail_ode_uMs" % short: tail_est,
                        "AUC_%s_exposure_per_Gy" % short: auc_um_s / r["dose_Gy"],
                        "AUC_%s_total_ode_per_Gy" % short: (auc_um_s + tail_est) / r["dose_Gy"],
                        "left_%s_at_%gs" % (short, TAIL_END_S): r["tail"]["left"][j]})
            if s in K_BULK_S:   # strict upper bound: bulk loss alone (every other channel shortens it)
                row["AUC_%s_upper_per_Gy" % short] = (auc_um_s + r["n_off"][j] * to_um / K_BULK_S[s]) / r["dose_Gy"]
        row["ode_ok"] = r["tail"]["ok"]
        auc_rows.append(row)
    auc_runs = pd.DataFrame(auc_rows).sort_values(["rate", "realization"])
    auc_runs.to_csv(os.path.join(args.out, "auc_runs.csv"), index=False)
    rows = []
    for rate, g in auc_runs.groupby("rate"):
        row = {"rate": rate, "n": len(g)}
        for c in auc_runs.columns[5:]:
            row[c], row[c + "_se"], _ = mean_se(g[c])
        rows.append(row)
    auc = pd.DataFrame(rows)
    auc.to_csv(os.path.join(args.out, "auc.csv"), index=False)

    for r in results:   # after beam-off, homogeneous ODE estimate
        for s, short in TARGETS.items():
            for partner, n in r["tail"]["consumed"][s].items():
                r["flux"].append({"species": short, "partner": partner, "class": "tail", "n": float(n)})
    fl = pd.DataFrame([f | {"rate": r["rate"], "realization": r["realization"], "E_total": r["E_total"]}
                       for r in results for f in r["flux"]])
    e_rate = {rate: sum(r["E_total"] for r in results if r["rate"] == rate) for rate in rates}
    flux = fl.groupby(["rate", "species", "partner", "class"])["n"].sum().reset_index()
    flux["G_consumed"] = 100 * flux["n"] / flux["rate"].map(e_rate)
    flux["fraction_to_relaxation"] = flux["n"] / flux.groupby(["rate", "species"])["n"].transform("sum")
    exp = flux["class"] != "tail"
    flux["fraction_exposure"] = (flux["n"] / flux[exp].groupby(["rate", "species"])["n"].sum()
                                 .reindex(pd.MultiIndex.from_frame(flux[["rate", "species"]])).to_numpy()).where(exp)
    flux.to_csv(os.path.join(args.out, "flux.csv"), index=False)

    # ---------------- C
    rows = []
    for rate in rates:
        rr = [r for r in results if r["rate"] == rate]
        stack = np.stack([r["tbin"] for r in rr]) * to_um
        m, se = stack.mean(0), stack.std(0, ddof=1) / math.sqrt(len(rr))
        for i in range(TNORM_BINS):
            rows.append({"rate": rate, "t_over_T": (i + 0.5) / TNORM_BINS,
                         "e_aq_uM": m[i, 0], "e_aq_uM_se": se[i, 0], "OH_uM": m[i, 1], "OH_uM_se": se[i, 1]})
    tnorm = pd.DataFrame(rows)
    tnorm.to_csv(os.path.join(args.out, "tnorm.csv"), index=False)

    resp = pd.concat([r["resp"].assign(rate=r["rate"], realization=r["realization"]) for r in results])
    resp.to_csv(os.path.join(args.out, "track_response.csv"), index=False)
    resp = resp[~resp["merged"]]
    rows = []
    for short in TARGETS.values():
        ks_edges = np.r_[0, np.logspace(1, 6, 26)]
        resp["ksbin"] = np.digitize(resp["ks_" + short], ks_edges)
        for mode, ages_m, cond in (("alone", ALONE_AGES_NS, "gap_ns"), ("life", LIFE_AGES_NS, "to_beamoff_ns")):
            for a in ages_m:
                sel = resp[resp[cond] > a]
                for (rate, kb), g in sel.groupby(["rate", "ksbin"]):
                    n0 = g["n0_" + short].sum()
                    e = g["E_eV"].sum()
                    if len(g) < 20 or n0 <= 0:
                        continue
                    lost = {cl: g["%s_%s_%gns" % (short, cl, a)].sum() for cl in CLASSES}
                    dn_col = "dN_%s_%gns" % (short, a)
                    rows.append({"mode": mode, "species": short, "age_ns": a, "rate": rate, "ks_bin": int(kb),
                                 "ks_mean": g["ks_" + short].mean(), "bg_uM_mean": g["bg_" + short].mean() * to_um,
                                 "n_tracks": len(g), "G0": 100 * n0 / e,
                                 "G_own_survivors": 100 * (n0 - sum(lost.values())) / e,
                                 "G_increment": 100 * g[dn_col].sum() / e if mode == "alone" else float("nan")}
                                | {"frac_" + cl: lost[cl] / n0 for cl in CLASSES})
    trb = pd.DataFrame(rows)
    trb.to_csv(os.path.join(args.out, "track_response_binned.csv"), index=False)

    plots(args.out, rates, dose_binned, auc, flux, tnorm, trb)
    print("phsp_study_compare: %d runs, rates %s" % (len(results), ", ".join("%g" % r for r in rates)))
    return 0


def plots(out, rates, dose_binned, auc, flux, tnorm, trb):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cmap = plt.get_cmap("viridis")
    colors = {r: cmap(i / max(1, len(rates) - 1)) for i, r in enumerate(rates)}
    shorts = list(TARGETS.values())
    pretty = {"e_aq": "e$^-_{aq}$", "OH": "$^\\bullet$OH"}

    # A: concentration, G_cum and cumulative removal vs dose
    fig, ax = plt.subplots(3, 2, figsize=(11, 11), sharex=True)
    for j, s in enumerate(shorts):
        for rate in rates:
            g = dose_binned[(dose_binned["rate"] == rate) & (dose_binned["n_runs"] >= 10)]
            c = colors[rate]
            ax[0, j].plot(g["D_Gy"], g["after_%s_uM" % s], color=c, label=rate_label(rate))
            ax[0, j].plot(g["D_Gy"], g["before_%s_uM" % s], color=c, ls=":", lw=1)
            ax[1, j].plot(g["D_Gy"], g["G_" + s], color=c)
            tot = sum(g["consumed_%s_%s_uM" % (s, cl)] for cl in CLASSES)
            ax[2, j].plot(g["D_Gy"], tot, color=c)
            ax[2, j].plot(g["D_Gy"], g["consumed_%s_inter_uM" % s], color=c, ls="--", lw=1)
        ax[0, j].set_yscale("log")
        ax[0, j].set_ylabel("%s (uM): after track (solid), before next (dotted)" % pretty[s], fontsize=8)
        ax[1, j].set_yscale("log")
        ax[1, j].set_ylabel("G_cum(D) of %s (/100 eV)" % pretty[s])
        ax[2, j].set_ylabel("%s consumed (uM): all (solid), inter-track (dashed)" % pretty[s], fontsize=8)
        ax[2, j].set_xlabel("cumulative absorbed dose D (Gy)")
        ax[0, j].set_title(pretty[s])
    ax[0, 0].legend(fontsize=7)
    fig.suptitle("A. e$^-_{aq}$ and $^\\bullet$OH at matched cumulative dose, sampled at each track arrival")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "A_dose.png"), dpi=150)
    plt.close(fig)

    # B: AUC per Gy and channel fractions
    fig, ax = plt.subplots(2, 2, figsize=(12, 9))
    for j, s in enumerate(shorts):
        a = auc.sort_values("rate")
        ax[0, j].errorbar(a["rate"], a["AUC_%s_exposure_per_Gy" % s], a["AUC_%s_exposure_per_Gy_se" % s],
                          marker="o", label="exposure only (to beam-off, simulated)")
        ax[0, j].errorbar(a["rate"], a["AUC_%s_total_ode_per_Gy" % s], a["AUC_%s_total_ode_per_Gy_se" % s],
                          marker="s", label="+ tail after beam-off (homogeneous ODE)")
        if "AUC_%s_upper_per_Gy" % s in a:
            ax[0, j].plot(a["rate"], a["AUC_%s_upper_per_Gy" % s], "v:", color="grey",
                          label="+ tail, strict upper bound (bulk loss only)")
        ax[0, j].set_xscale("log")
        ax[0, j].set_yscale("log")
        ax[0, j].set_xlabel("dose rate (Gy/s)")
        ax[0, j].set_ylabel("AUC of %s per Gy (uM s / Gy)" % pretty[s])
        ax[0, j].legend(fontsize=7)
        f = flux[flux["species"] == s]
        rr = f["partner"] != "bulk"
        groups = {"exposure: intra-track radical/ion": (f["class"] == "intra"),
                  "exposure: inter-track radical/ion": (f["class"] == "inter"),
                  "exposure: bulk (H3O+(B), H2O)": (f["class"] == "bulk"),
                  "after beam-off: radical/ion (ODE)": (f["class"] == "tail") & rr,
                  "after beam-off: bulk (ODE)": (f["class"] == "tail") & ~rr}
        bottom = np.zeros(len(rates))
        x = np.arange(len(rates))
        cols = ["#9ecae1", "#e6550d", "#3182bd", "#fdae6b", "#6baed6"]
        hatch = ["", "", "", "//", "//"]
        for i, (lab, m) in enumerate(groups.items()):
            vals = np.array([f[m & (f["rate"] == r)]["G_consumed"].sum() for r in rates])
            ax[1, j].bar(x, vals, bottom=bottom, color=cols[i], hatch=hatch[i], label=lab, edgecolor="white")
            bottom += vals
        ax[1, j].set_xticks(x, [rate_label(r) for r in rates], rotation=45, fontsize=8)
        ax[1, j].set_ylabel("%s consumed to relaxation, G (/100 eV)" % pretty[s])
        ax[1, j].legend(fontsize=7, loc="lower left")
    fig.suptitle("B. Time-integrated exposure and integrated reaction fluxes, to relaxation "
                 "(simulated to beam-off, homogeneous ODE after)")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "B_integrals.png"), dpi=150)
    plt.close(fig)

    # C1: normalized time
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
    for j, s in enumerate(shorts):
        for rate in rates:
            g = tnorm[tnorm["rate"] == rate]
            ax[j].plot(g["t_over_T"], g["%s_uM" % s], color=colors[rate], label=rate_label(rate))
        ax[j].set_yscale("log")
        ax[j].set_xlabel("t / T_irr")
        ax[j].set_ylabel("mean %s in the box (uM)" % pretty[s])
    ax[0].legend(fontsize=7)
    fig.suptitle("C. Concentration versus normalized irradiation time")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "C_tnorm.png"), dpi=150)
    plt.close(fig)

    # C2: per-track response vs background capacity
    for mode, ages_m, fname, title in (
            ("alone", ALONE_AGES_NS, "C_track_response.png",
             "tracks alone in the box during their first age a (next arrival later)"),
            ("life", LIFE_AGES_NS, "C_track_fate.png",
             "every track whose age a is reached before beam-off (later tracks may arrive)")):
        fig, ax = plt.subplots(2, len(ages_m), figsize=(16, 8), sharey="row")
        for i, s in enumerate(shorts):
            for j, a in enumerate(ages_m):
                g0 = trb[(trb["mode"] == mode) & (trb["species"] == s) & (trb["age_ns"] == a)]
                for rate in rates:
                    g = g0[g0["rate"] == rate]
                    if g.empty:
                        continue
                    ax[i, j].plot(g["ks_mean"].clip(lower=3), g["frac_inter"], "o-", ms=3, color=colors[rate],
                                  label=rate_label(rate))
                ax[i, j].set_xscale("log")
                ax[i, j].set_title("%s, age %g ns" % (pretty[s], a), fontsize=9)
                ax[i, j].set_xlabel("background capacity k_s at arrival (1/s)")
            ax[i, 0].set_ylabel("fraction of the track's own %s\nlost to other tracks' species" % pretty[s])
        ax[0, 0].legend(fontsize=7)
        fig.suptitle("C. Per-track response: inter-track loss of a track's own radicals vs the background "
                     "left by earlier tracks;\n" + title)
        fig.tight_layout()
        fig.savefig(os.path.join(out, fname), dpi=150)
        plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
