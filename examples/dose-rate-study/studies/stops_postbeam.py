#!/usr/bin/env python
"""Beam-stop study: does the post-beam relaxation change with the dose accumulated before the stop?

Usage:
    python stops_postbeam.py --runs-dir <run set dir> [--runs-dir ...] --out <dir>

Each run set dir holds runs `r<rate>_k<k>_<rep>/output/` (make_configs.build_stop_runs). Plan:
.claude/plans/2026-12-06-stops-1us-analysis.md. Terms (Beam stop, Post-beam window, Stop series,
Active energy) are in CONTEXT.md.

Per run:
  Active energy  E_active = deposit of the tracks activated in [beam-off - 1 us, beam-off]
                 (activations.csv); at low dose rates the last track alone.
  dN(age)        N(age) - N(1 ps) on the last arrival's age grid (species_age.csv), and
                 100 * dN / E_active (molecules per 100 eV of active energy).
  shape(age)     dN(age) / dN(1 us).
  integral       100 * trapezoid of N over the age grid (1 ps .. 1 us, linear time) / E_active,
                 molecule ns per 100 eV. It includes the inventory left by earlier tracks, so it
                 grows with dose by construction: reported, not tested.
  integral dN    the same for dN = N(age) - N(1 ps): the window's own change; this one is tested.
  reactions      reactions of the window (time > last activation), classed by the reactants'
                 source tracks: recent (activated in the last 1 us) or older; bulk (-2) and
                 unknown (-1) partners kept apart.

Outputs (CSV in --out):
  prefix_check.csv     rate, rep, k, compared points, max |dN|: the k-track run against the
                       560-track run of its Stop series at common-grid times before its beam-off.
  runs.csv             one row per run: rate, k, rep, dose, E_total, E_active, active tracks.
  postbeam_window.csv  rate, k, species, ageNs, mean and SE over realizations of dN and shape;
                       dN/E_active (and the window integrals) as ratio estimators, 100 * sum dN /
                       sum E_active with delta-method SE; dose; n. The dose-trend test still uses
                       the per-run ratios (one slope per realization).
  window_integral.csv  rate, k, species, integral per E_active, mean and SE.
  reaction_origin.csv  rate, k, class, ageNs (decade points), cumulative count and share, mean, SE.
  dose_trend.csv       rate, quantity, species/class, ageNs, mean slope (per Gy), SE, t, value at the
                       first stop, relative change over the dose span, verdict.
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
ACTIVE_WINDOW_NS = 1000.0
TEST_AGES_NS = (10.0, 100.0, 1000.0)
DECADE_AGES_NS = (1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0, 1000.0)
CORE_SPECIES = ("e_aq^-1", "°OH^0", "H^0", "H2O2^0", "H_2^0", "H3O^1", "O_2^0", "O_2^-1", "HO_2°^0")
REACTION_CLASSES = ("recent-recent", "recent-older", "older-older", "recent-bulk", "older-bulk", "unknown")
T_CRIT_95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
             9: 2.262, 10: 2.228, 19: 2.093}
MIN_RELATIVE_CHANGE = 0.05


# ---------------------------------------------------------------- pure functions (unit-tested)

def active_tracks(activation_times_ns, deposits_ev, last_activation_ns, window_ns=ACTIVE_WINDOW_NS):
    """-> (E_active eV, set of source indices) for tracks activated in [last - window, last]."""
    lo = last_activation_ns - window_ns
    idx = {i for i, t in enumerate(activation_times_ns) if lo <= t <= last_activation_ns}
    return sum(deposits_ev[i] for i in idx), idx


def trapezoid(xs, ys):
    """Integral of y over x (linear), xs ascending."""
    return sum(0.5 * (ys[i] + ys[i + 1]) * (xs[i + 1] - xs[i]) for i in range(len(xs) - 1))


def nearest_index(values, target, rel_tol=1e-3):
    """Index of the value nearest target (relative), or None when farther than rel_tol."""
    best = min(range(len(values)), key=lambda i: abs(values[i] - target))
    return best if abs(values[best] - target) <= rel_tol * abs(target) else None


def reaction_class(source_a, source_b, recent):
    """Class of one reaction from its reactants' source indices (-1 unknown, -2 bulk partner)."""
    def kind(s):
        if s == -2:
            return "bulk"
        if s == -1:
            return "unknown"
        return "recent" if s in recent else "older"
    a, b = sorted((kind(source_a), kind(source_b)), key=["recent", "older", "bulk", "unknown"].index)
    if "unknown" in (a, b):
        return "unknown"
    if b == "bulk":
        return "unknown" if a == "bulk" else f"{a}-bulk"
    return f"{a}-{b}"


def slope(xs, ys):
    """Least-squares slope of y on x; NaN when x has no spread."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return float("nan")
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def mean_se(values):
    v = [x for x in values if not math.isnan(x)]
    n = len(v)
    if n == 0:
        return float("nan"), float("nan"), 0
    m = sum(v) / n
    if n < 2:
        return m, float("nan"), n
    return m, math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1) / n), n


def paired_slope_test(series, min_rel=MIN_RELATIVE_CHANGE):
    """series: {rep: [(dose, y), ...]} over the stops of each realization.

    Per realization a least-squares slope of y on dose; then mean +- SE over realizations,
    t = mean / SE (n - 1 d.o.f.). The relative change is mean slope x (mean top dose - mean bottom
    dose) over |mean y at the lowest stop|. Verdict 'change' when |t| > t_crit(95 %) and
    |relative change| > min_rel, else 'none'; 'n/a' when it cannot be computed.
    """
    slopes, lows, highs, y0 = [], [], [], []
    for points in series.values():
        pts = sorted(points)
        if len(pts) < 3:
            continue
        s = slope([p[0] for p in pts], [p[1] for p in pts])
        if math.isnan(s):
            continue
        slopes.append(s)
        lows.append(pts[0][0])
        highs.append(pts[-1][0])
        y0.append(pts[0][1])
    m, se, n = mean_se(slopes)
    out = {"slope": m, "slope_se": se, "n": n, "t": float("nan"), "y_first": float("nan"),
           "rel_change": float("nan"), "verdict": "n/a"}
    if n < 2 or math.isnan(se):
        return out
    y_first = sum(y0) / n
    span = sum(highs) / n - sum(lows) / n
    out["y_first"] = y_first
    out["t"] = m / se if se > 0 else (float("inf") if m != 0 else 0.0)
    out["rel_change"] = m * span / abs(y_first) if y_first != 0 else float("nan")
    tcrit = T_CRIT_95.get(n - 1, 1.96)
    rel_ok = (not math.isnan(out["rel_change"])) and abs(out["rel_change"]) > min_rel
    out["verdict"] = "change" if abs(out["t"]) > tcrit and rel_ok else "none"
    return out


# ---------------------------------------------------------------- run reading

def read_run(out_dir):
    with open(os.path.join(out_dir, "ledger.json"), encoding="utf-8") as h:
        led = json.load(h)
    dose = led["dose"]
    if dose.get("stopRule") != "trackCount" or not led.get("checks", {}).get("allPassed"):
        raise ValueError(f"{out_dir}: not a passed track-count run")
    last_act = float(dose["cutoffActivation_ns"])
    times, deps = [], []
    with open(os.path.join(out_dir, "activations.csv"), newline="", encoding="utf-8") as h:
        for row in csv.DictReader(h):
            times.append(float(row["observedActivationTimeNs"]))
            deps.append(float(row["energyDepositEv"]))
    e_active, recent = active_tracks(times, deps, last_act)
    age = defaultdict(dict)
    with open(os.path.join(out_dir, "species_age.csv"), newline="", encoding="utf-8") as h:
        for row in csv.DictReader(h):
            age[row["species"]][float(row["ageNs"])] = float(row["count"])
    common = {}
    with open(os.path.join(out_dir, "species.csv"), newline="", encoding="utf-8") as h:
        for row in csv.DictReader(h):
            common[(row["timeNs"], row["species"])] = float(row["count"])
    reactions = []
    with open(os.path.join(out_dir, "reactions.csv"), newline="", encoding="utf-8") as h:
        for row in csv.DictReader(h):
            t = float(row["timeNs"])
            if t > last_act:
                reactions.append((t - last_act, int(row["sourceA"]), int(row["sourceB"])))
    return {"rate": float(led["rates"]["doseRate_Gy_per_s"]), "k": int(dose["trackCount"]),
            "dose": float(dose["final_Gy"]), "E": float(dose["finalEnergy_eV"]),
            "beamOff": float(dose["beamOff_ns"]), "lastAct": last_act, "Eactive": e_active,
            "recent": recent, "age": age, "common": common, "reactions": reactions}


def per_run_quantities(run):
    """-> dict of per-run observables keyed for aggregation."""
    q = {"dN": {}, "dNE": {}, "shape": {}, "integral": {}, "integralDN": {}, "rx": {}}
    e = run["Eactive"]
    for sp, series in run["age"].items():
        ages = sorted(series)
        counts = [series[a] for a in ages]
        n0 = counts[0]
        i_end = nearest_index(ages, 1000.0)
        dn_end = counts[i_end] - n0 if i_end is not None else float("nan")
        for a, c in zip(ages, counts):
            dn = c - n0
            q["dN"][(sp, a)] = dn
            q["dNE"][(sp, a)] = 100.0 * dn / e if e > 0 else float("nan")
            q["shape"][(sp, a)] = dn / dn_end if dn_end not in (0.0,) and not math.isnan(dn_end) else float("nan")
        q["integral"][sp] = 100.0 * trapezoid(ages, counts) / e if e > 0 else float("nan")
        q["integralDN"][sp] = 100.0 * trapezoid(ages, [c - n0 for c in counts]) / e if e > 0 else float("nan")
    cum = {c: [0] * len(DECADE_AGES_NS) for c in REACTION_CLASSES}
    for t, sa, sb in run["reactions"]:
        c = reaction_class(sa, sb, run["recent"])
        for j, a in enumerate(DECADE_AGES_NS):
            if t <= a * (1 + 1e-9):
                cum[c][j] += 1
    total = [sum(cum[c][j] for c in REACTION_CLASSES) for j in range(len(DECADE_AGES_NS))]
    for c in REACTION_CLASSES:
        for j, a in enumerate(DECADE_AGES_NS):
            q["rx"][(c, a)] = (cum[c][j], cum[c][j] / total[j] if total[j] else float("nan"))
    return q


# ---------------------------------------------------------------- main

def fmt(x):
    return "" if x is None else (f"{x:.10g}" if isinstance(x, float) else str(x))


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as h:
        w = csv.writer(h)
        w.writerow(header)
        for r in rows:
            w.writerow([fmt(v) for v in r])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs-dir", action="append", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)

    runs = {}   # (rate, k, rep) -> run summary + quantities
    commons = {}
    for d in a.runs_dir:
        for rid in sorted(os.listdir(d)):
            m = ID.match(rid)
            if not m:
                continue
            run = read_run(os.path.join(d, rid, "output"))
            key = (run["rate"], run["k"], int(m["rep"]))
            commons[key] = (run["common"], run["beamOff"])
            run["q"] = per_run_quantities(run)
            for drop in ("age", "common", "reactions"):
                run.pop(drop)
            runs[key] = run
        print(f"read {d}", file=sys.stderr)
    rates = sorted({k[0] for k in runs})
    stops = sorted({k[1] for k in runs})
    reps = sorted({k[2] for k in runs})
    kmax = max(stops)

    # 1. nested-prefix gate
    prefix_rows = []
    for rate in rates:
        for rep in reps:
            ref, _ = commons.get((rate, kmax, rep), (None, None))
            for k in stops:
                if ref is None or (rate, k, rep) not in commons:
                    continue
                cm, off = commons[(rate, k, rep)]
                pts, maxd = 0, 0.0
                for (t, sp), c in cm.items():
                    if float(t) < off and (t, sp) in ref:
                        pts += 1
                        maxd = max(maxd, abs(c - ref[(t, sp)]))
                prefix_rows.append((rate, rep, k, pts, maxd, "identical" if maxd == 0 else "differs"))
    write_csv(os.path.join(a.out, "prefix_check.csv"),
              ["rate_Gy_s", "rep", "trackCount", "points", "maxAbsDiff", "result"], prefix_rows)
    del commons

    write_csv(os.path.join(a.out, "runs.csv"),
              ["rate_Gy_s", "trackCount", "rep", "doseGy", "energy_eV", "activeEnergy_eV", "activeTracks"],
              [(r, k, rep, v["dose"], v["E"], v["Eactive"], len(v["recent"])) for (r, k, rep), v in sorted(runs.items())])

    # 2. window tables (mean +- SE over realizations)
    win_rows, int_rows, rx_rows = [], [], []
    for rate in rates:
        for k in stops:
            group = [runs[(rate, k, rep)] for rep in reps if (rate, k, rep) in runs]
            dm, dse, _ = mean_se([g["dose"] for g in group])
            keys = sorted(group[0]["q"]["dN"])
            for key in keys:
                vals = [mean_se([g["q"][name].get(key, float("nan")) for g in group]) for name in ("dN", "dNE", "shape")]
                # dN per active energy: ratio estimator (sum dN / sum E_active) over realizations, so a
                # run whose last track deposited little energy does not dominate the mean.
                re_, rse = ratio_estimate([g["q"]["dN"].get(key, 0.0) for g in group], [g["Eactive"] for g in group])
                vals[1] = (re_, rse, vals[1][2])
                win_rows.append((rate, k, key[0], key[1], dm, vals[0][0], vals[0][1], vals[1][0], vals[1][1],
                                 vals[2][0], vals[2][1], vals[0][2]))
            for sp in sorted(group[0]["q"]["integral"]):
                m, se, n = mean_se([g["q"]["integral"].get(sp, float("nan")) for g in group])
                md, sed = ratio_estimate([g["q"]["integralDN"].get(sp, 0.0) * g["Eactive"] / 100.0 for g in group],
                                         [g["Eactive"] for g in group])
                int_rows.append((rate, k, sp, dm, m, se, md, sed, n))
            for c in REACTION_CLASSES:
                for age in DECADE_AGES_NS:
                    cnt = mean_se([float(g["q"]["rx"][(c, age)][0]) for g in group])
                    shr = mean_se([g["q"]["rx"][(c, age)][1] for g in group])
                    rx_rows.append((rate, k, c, age, dm, cnt[0], cnt[1], shr[0], shr[1], cnt[2]))
    write_csv(os.path.join(a.out, "postbeam_window.csv"),
              ["rate_Gy_s", "trackCount", "species", "ageNs", "doseGy", "dN", "dN_se", "dN_per100eVactive",
               "dN_per100eVactive_se", "shape", "shape_se", "n"], win_rows)
    write_csv(os.path.join(a.out, "window_integral.csv"),
              ["rate_Gy_s", "trackCount", "species", "doseGy", "integralN_moleculeNs_per100eVactive", "integralN_se",
               "integralDN_moleculeNs_per100eVactive", "integralDN_se", "n"], int_rows)
    write_csv(os.path.join(a.out, "reaction_origin.csv"),
              ["rate_Gy_s", "trackCount", "class", "ageNs", "doseGy", "cumulativeCount", "cumulativeCount_se",
               "share", "share_se", "n"], rx_rows)

    # 3. dose-trend tests
    trend_rows = []

    def test(rate, quantity, label, age, getter):
        series = defaultdict(list)
        for k in stops:
            for rep in reps:
                if (rate, k, rep) in runs:
                    y = getter(runs[(rate, k, rep)])
                    if y is not None and not math.isnan(y):
                        series[rep].append((runs[(rate, k, rep)]["dose"], y))
        r = paired_slope_test(series)
        trend_rows.append((rate, quantity, label, age, r["slope"], r["slope_se"], r["t"], r["n"],
                           r["y_first"], r["rel_change"], r["verdict"]))

    for rate in rates:
        any_q = runs[(rate, stops[0], reps[0])]["q"]
        ages = sorted({a for (_, a) in any_q["dNE"]})
        for sp in CORE_SPECIES:
            if sp not in any_q["integral"]:
                continue
            for target in TEST_AGES_NS:
                i = nearest_index(ages, target)
                if i is None:
                    continue
                age = ages[i]
                test(rate, "dN_per100eVactive", sp, target, lambda r, sp=sp, age=age: r["q"]["dNE"].get((sp, age)))
            test(rate, "integralDN_per100eVactive", sp, "", lambda r, sp=sp: r["q"]["integralDN"].get(sp))
        for c in REACTION_CLASSES:
            test(rate, "reactionShare_1us", c, 1000.0, lambda r, c=c: r["q"]["rx"][(c, 1000.0)][1])
    write_csv(os.path.join(a.out, "dose_trend.csv"),
              ["rate_Gy_s", "quantity", "species_or_class", "ageNs", "slope_perGy", "slope_se", "t", "n",
               "valueFirstStop", "relativeChange", "verdict"], trend_rows)
    n_change = sum(1 for r in trend_rows if r[-1] == "change")
    n_ident = sum(1 for r in prefix_rows if r[-1] == "identical")
    print(f"runs {len(runs)}; prefix identical {n_ident}/{len(prefix_rows)}; "
          f"trend tests {len(trend_rows)}, 'change' {n_change}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
