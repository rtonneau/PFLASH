#!/usr/bin/env python
"""H2O2 vs dose rate: Blain 2022 (exp.) vs PFLASH proton (study 2026-12-07) and electron simulations.

Usage:
    python blain_compare_plot.py --per-run <summary analysis>/per_run.csv --out <dir>

Left panel: absolute G(H2O2). Right panel: relative to the lowest rate of each series (proton
series: paired ratio per realization, mean +- SE). Proton series from per_run.csv
(blain_summary.py): at beam-off (open markers) and at beam-off + 1 ms (filled).
Electron series and Blain values are the ones of the 08/12 deck (slide 12, .scratch/deck/lit_h2o2.py):
  500 keV e-, 1 Gy, beam-off: study 2026-12-01__dose-rate-phsp500-10um-1Gy (report table)
  100 keV e-, at 1 ms:        study 2026-11-14 (5 um box, patched Geant4 11.4)
  Blain 2022 Table 2 means, 1e-7 mol/J x 0.9649 -> molecules/100 eV.
Writes h2o2_vs_rate_blain.png and h2o2_vs_rate_blain.csv (every plotted point).
"""
import argparse
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

K = 0.9649  # 1e-7 mol/J -> molecules / 100 eV
E500_R = [1, 10, 100, 1e3, 1e4, 1e5, 1e6]
E500_G = [0.68, 0.78, 0.73, 0.61, 0.55, 0.53, 0.53]
E100_R = [0.1, 1, 10, 100, 1000]
E100_G = [0.701, 0.700, 0.698, 0.731, 0.794]
# Blain 2022 Table 2 (1e-7 mol/J): rate -> (setup, table mean, individual measurements).
# The 0.2 Gy/s conventional reference is shared by both setups (three measurements, mean 0.98).
BLAIN = {0.2: (0, 0.98, [0.96, 1.03, 0.94]),
         40: (2, 0.75, [0.75]), 50: (1, 0.66, [0.66]), 100: (1, 0.64, [0.64]),
         500: (1, 0.57, [0.56, 0.57]), 1.5e3: (1, 0.54, [0.48, 0.60]), 7.5e3: (1, 0.62, [0.57, 0.67]),
         2e4: (2, 0.64, [0.67, 0.61]), 4e4: (2, 0.59, [0.58, 0.60]), 6e4: (2, 0.58, [0.60, 0.56])}
BLAIN_REF = 0.98
BLAIN_R = sorted(BLAIN)
BLAIN_G = [BLAIN[r][1] for r in BLAIN_R]
BLAIN_SETUPS = [(1, "D", "k", "Blain 2022 exp., setup 1 (50 Gy/s – 7.5 kGy/s)"),
                (2, "s", "#7f7f7f", "Blain 2022 exp., setup 2 (40 Gy/s, 20–60 kGy/s)")]


def plot_blain(a, scale, rel=False, labels=True):
    """One series per setup (both start at the shared 0.2 Gy/s reference): table mean, bar = min-max of
    the individual measurements. scale converts 1e-7 mol/J; rel divides by the reference mean."""
    arts = []
    for setup, marker, color, label in BLAIN_SETUPS:
        rates = [r for r in BLAIN_R if BLAIN[r][0] in (0, setup)]
        f = (1.0 / BLAIN_REF) if rel else scale
        mean = [BLAIN[r][1] * f for r in rates]
        lo = [m - min(BLAIN[r][2]) * f for r, m in zip(rates, mean)]
        hi = [max(BLAIN[r][2]) * f - m for r, m in zip(rates, mean)]
        arts.append(a.errorbar(rates, mean, yerr=[lo, hi], fmt=marker + ":", color=color, lw=2, ms=7,
                               capsize=4, label=label if labels else None))
    return arts


def mean_se(v):
    n = len(v)
    m = sum(v) / n
    se = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) / math.sqrt(n) if n > 1 else float("nan")
    return m, se


def proton_series(per_run, medium, column):
    d = per_run[(per_run["medium"] == medium) & (per_run["species"] == "H2O2^0")]
    ref_rate = d["rate"].min()
    ref = d[d["rate"] == ref_rate].set_index("realization")[column]
    rows = []
    for rate, g in sorted(d.groupby("rate"), key=lambda x: x[0]):
        gm, gse = mean_se(list(g[column]))
        ratios = [v / ref[r] for r, v in zip(g["realization"], g[column]) if r in ref.index]
        rm, rse = mean_se(ratios) if ratios else (float("nan"), float("nan"))
        rows.append({"rate": rate, "G": gm, "SE": gse, "rel": rm, "relSE": rse, "n": len(g)})
    return pd.DataFrame(rows)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--per-run", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    per_run = pd.read_csv(args.per_run, dtype={"realization": str})

    styles = [("no O2", "#d62728", "no O₂"), ("O2 21%", "#2ca02c", "21 % O₂")]
    kw = dict(lw=2, ms=6, capsize=3)
    fig, ax = plt.subplots(1, 2, figsize=(13, 6.8))
    table = []

    for panel, a in enumerate(ax):
        rel = panel == 1
        if rel:
            a.axhline(1, color="grey", lw=1)
        y = (lambda g: [x / g[0] for x in g]) if rel else (lambda g: g)
        plot_blain(a, K, rel=rel)
        a.plot(E500_R, y(E500_G), "o-", color="#1f77b4", lw=2, ms=6,
               label="PFLASH 500 keV e⁻, 1 Gy, beam-off")
        a.plot(E100_R, y(E100_G), "s-", color="#17becf", lw=2, ms=6,
               label="PFLASH 100 keV e⁻, at 1 ms")
        for medium, color, name in styles:
            for column, filled, when in (("G_beamoff", False, "beam-off"), ("G_end", True, "beam-off + 1 ms")):
                s = proton_series(per_run, medium, column)
                if s.empty:
                    continue
                yv, ye = (s["rel"], s["relSE"]) if rel else (s["G"], s["SE"])
                a.errorbar(s["rate"], yv, yerr=ye, fmt="^-" if filled else "^--", color=color,
                           mfc=color if filled else "white", label=f"PFLASH 56 MeV p⁺, 1 Gy, {name}, {when}", **kw)
                if not rel:
                    for _, r in s.iterrows():
                        table.append({"series": f"proton {medium} {when}", "rate_Gy_s": r["rate"],
                                      "G": r["G"], "SE": r["SE"], "rel": r["rel"], "relSE": r["relSE"],
                                      "n": r["n"]})
        a.set_xscale("log")
        a.set_xlabel("mean dose rate (Gy/s)", fontsize=12)
        a.set_ylabel("G(H₂O₂) / G at lowest rate" if rel else "G(H₂O₂) (molecules / 100 eV)", fontsize=12)
        a.set_title("Relative to the lowest rate" if rel else "Absolute G(H₂O₂)", fontsize=13)
        a.grid(alpha=.3)
    handles, labels = ax[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, fontsize=9, frameon=False)
    fig.tight_layout(rect=(0, 0.2, 1, 1))
    fig.savefig(os.path.join(args.out, "h2o2_vs_rate_blain.png"), dpi=200)

    for r in BLAIN_R:
        setup, g, vals = BLAIN[r]
        table.append({"series": f"Blain 2022 setup {setup or '1+2'}", "rate_Gy_s": r, "G": g * K,
                      "G_min": min(vals) * K, "G_max": max(vals) * K, "rel": g / BLAIN_REF})
    for name, rr, gg in (("e500 beam-off", E500_R, E500_G), ("e100 1 ms", E100_R, E100_G)):
        for r, g in zip(rr, gg):
            table.append({"series": name, "rate_Gy_s": r, "G": g, "rel": g / gg[0]})
    pd.DataFrame(table).to_csv(os.path.join(args.out, "h2o2_vs_rate_blain.csv"), index=False)
    write_build_up(per_run, args.out)
    print("blain_compare_plot: wrote", args.out)


def write_build_up(per_run, out):
    """Four absolute-G figures for a slide build-up: same axes and the full legend on each,
    the curves appear step by step (Blain; + 500 keV e-; + p+ no O2; + p+ 21 % O2)."""
    kw = dict(lw=2, ms=7, capsize=3)
    series = [[(None, lambda a, lab, alpha: [c for cont in plot_blain(a, K) for c in cont.get_children()])],
              [("PFLASH 500 keV e⁻, no O₂, at beam-off",
                lambda a, lab, alpha: a.plot(E500_R, E500_G, "o-", color="#1f77b4", lw=2, ms=7,
                                             label=lab, alpha=alpha))]]
    for medium, color, name in (("no O2", "#d62728", "no O₂"), ("O2 21%", "#2ca02c", "21 % O₂")):
        step = []
        for column, filled, when in (("G_beamoff", False, "at beam-off"), ("G_end", True, "beam-off + 1 ms")):
            s = proton_series(per_run, medium, column)

            def draw(a, lab, alpha, s=s, filled=filled, color=color):
                return a.errorbar(s["rate"], s["G"], yerr=s["SE"], fmt="^-" if filled else "^--",
                                  color=color, mfc=color if filled else "white", label=lab,
                                  alpha=alpha, **kw)
            step.append((f"PFLASH 56 MeV p⁺, {name}, {when}", draw))
        series.append(step)

    for k in range(1, len(series) + 1):
        fig, a = plt.subplots(figsize=(12, 6.2))
        hidden = []
        for i, step in enumerate(series):
            for lab, draw in step:
                art = draw(a, lab, 1.0)
                if i >= k:
                    hidden.extend(art if isinstance(art, list) else art.get_children())
        # legend first (it copies the artists' visibility), then hide the curves not yet shown
        order = [lab for _, _, _, lab in BLAIN_SETUPS] + [lab for step in series for lab, _ in step if lab]
        handles = dict(zip(*reversed(a.get_legend_handles_labels())))
        a.legend([handles[lab] for lab in order], order, loc="center left", bbox_to_anchor=(1.01, 0.5),
                 fontsize=11, frameon=False)
        for child in hidden:
            child.set_visible(False)
        a.set_xscale("log")
        a.set_xlim(0.05, 3e6)
        a.set_ylim(0.44, 1.0)
        a.set_xlabel("mean dose rate (Gy/s)", fontsize=14)
        a.set_ylabel("G(H₂O₂) (molecules / 100 eV)", fontsize=14)
        a.tick_params(labelsize=12)
        a.grid(alpha=.3)
        fig.tight_layout()
        fig.savefig(os.path.join(out, f"h2o2_build_{k}.png"), dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    main()
