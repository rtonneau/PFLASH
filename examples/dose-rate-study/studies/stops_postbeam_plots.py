#!/usr/bin/env python
"""Figures of the beam-stop post-beam analysis (stops_postbeam.py output).

Usage:
    python stops_postbeam_plots.py --analysis <stops_postbeam output> --out <dir>
                                   [--runs-dir <rate run set dir> ...] [--ref-beamoff <paired_beamoff.csv>]

Figures (png):
  dne_vs_dose.png       one panel per dose rate: dN per 100 eV of active energy at 1 us after the
                        last track versus the dose at the stop, mean +- SE over realizations.
  trend_t.png           t-statistic of the paired dose slope, rate x (quantity, species); cells whose
                        verdict is 'change' are outlined.
  reaction_origin.png   one panel per dose rate: share of window reactions (cumulative to 1 us) by
                        origin group versus dose.
  beamoff_check.png     (with --runs-dir and --ref-beamoff) G at beam-off of the 560-track runs
                        against the 1 Gy study's beam-off G, per rate: a consistency check.
Colors: categorical slots 1-4 of the dataviz reference palette (validated, contrast WARN relieved by
markers, legend and direct labels); diverging blue <-> gray <-> red for t.
"""
import argparse
import csv
import os
import re
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

SLOTS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
MARKERS = ["o", "s", "^", "D"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
SPECIES = ["e_aq^-1", "°OH^0", "H_2^0", "H2O2^0"]
LABEL = {"e_aq^-1": "e$_{aq}^-$", "°OH^0": "·OH", "H^0": "H·", "H_2^0": "H$_2$", "H2O2^0": "H$_2$O$_2$",
         "H3O^1": "H$_3$O$^+$", "O_2^0": "O$_2$", "O_2^-1": "O$_2^-$", "HO_2°^0": "HO$_2$·"}
DIVERGING = LinearSegmentedColormap.from_list("bgr", ["#1757ac", "#84b9f3", "#efefef", "#f39a9a", "#b52a2b"])
ID = re.compile(r"^r(?P<rate>[^_]+)_k(?P<k>\d+)_(?P<rep>\d+)$")


def style(ax):
    ax.grid(color=GRID, lw=0.6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.xaxis.label.set_color(INK2)
    ax.yaxis.label.set_color(INK2)


def rate_label(r):
    return "%g Gy/s" % r


def dne_vs_dose(a, out):
    w = pd.read_csv(os.path.join(a, "postbeam_window.csv"))
    w = w[np.isclose(w["ageNs"], 1000.0, rtol=1e-3)]
    rates = sorted(w["rate_Gy_s"].unique())
    fig, axes = plt.subplots(2, 4, figsize=(13, 6.2), sharex=True)
    for ax, r in zip(axes.flat, rates):
        for i, s in enumerate(SPECIES):
            d = w[(w["rate_Gy_s"] == r) & (w["species"] == s)].sort_values("doseGy")
            ax.errorbar(d["doseGy"], d["dN_per100eVactive"], yerr=d["dN_per100eVactive_se"].fillna(0),
                        color=SLOTS[i], marker=MARKERS[i], ms=4, lw=1.5, capsize=2, elinewidth=0.8,
                        label=LABEL[s])
        ax.axhline(0, color=AXIS, lw=0.8)
        ax.set_title(rate_label(r), color=INK, fontsize=10)
        style(ax)
    axes.flat[-1].axis("off")
    h, l = axes.flat[0].get_legend_handles_labels()
    axes.flat[-1].legend(h, l, loc="center", frameon=False, fontsize=10, title="species", labelcolor=INK)
    for ax in axes[1]:
        ax.set_xlabel("dose at the stop (Gy)")
    for ax in axes[:, 0]:
        ax.set_ylabel("ΔN at 1 µs per 100 eV active")
    fig.suptitle("Post-beam change 1 µs after the last track, by dose at the stop (mean ± SE, 5 realizations)",
                 color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "dne_vs_dose.png"), dpi=150)
    plt.close(fig)


def trend_t(a, out):
    t = pd.read_csv(os.path.join(a, "dose_trend.csv"))
    t["age"] = t["ageNs"].fillna("")
    cols = []
    for q, ages in (("dN_per100eVactive", [10.0, 100.0, 1000.0]), ("integralDN_per100eVactive", [None])):
        for sp in ["e_aq^-1", "°OH^0", "H^0", "H_2^0", "H2O2^0", "H3O^1", "O_2^0"]:
            for ag in ages:
                cols.append((q, sp, ag))
    rates = sorted(t["rate_Gy_s"].unique())
    tv = np.full((len(rates), len(cols)), np.nan)
    ch = np.zeros_like(tv, dtype=bool)
    for j, (q, sp, ag) in enumerate(cols):
        sel = t[(t["quantity"] == q) & (t["species_or_class"] == sp)]
        if ag is not None:
            sel = sel[np.isclose(pd.to_numeric(sel["ageNs"], errors="coerce"), ag)]
        for i, r in enumerate(rates):
            row = sel[sel["rate_Gy_s"] == r]
            if len(row):
                tv[i, j] = row["t"].iloc[0]
                ch[i, j] = row["verdict"].iloc[0] == "change"
    lim = 10.0
    fig, ax = plt.subplots(figsize=(14, 4.2))
    im = ax.imshow(np.clip(tv, -lim, lim), cmap=DIVERGING, vmin=-lim, vmax=lim, aspect="auto")
    for i in range(len(rates)):
        for j in range(len(cols)):
            if np.isnan(tv[i, j]):
                continue
            ax.text(j, i, "%.0f" % tv[i, j] if abs(tv[i, j]) >= 10 else "%.1f" % tv[i, j], ha="center",
                    va="center", fontsize=6.5, color=INK, fontweight="bold" if ch[i, j] else "normal")
            if ch[i, j]:
                ax.add_patch(plt.Rectangle((j - 0.48, i - 0.48), 0.96, 0.96, fill=False, ec=INK, lw=1.2))
    ax.set_yticks(range(len(rates)), [rate_label(r) for r in rates], fontsize=8, color=INK2)
    xl = [("%s %s" % (LABEL[sp], {10.0: "10 ns", 100.0: "100 ns", 1000.0: "1 µs"}[ag])) if ag else
          ("∫ΔN %s" % LABEL[sp]) for q, sp, ag in cols]
    ax.set_xticks(range(len(cols)), xl, rotation=70, fontsize=7, color=INK2)
    ax.axvline(20.5, color=INK, lw=1)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label("t of the dose slope (clipped ±10)", color=INK2, fontsize=8)
    cb.ax.tick_params(labelsize=7, colors=INK2)
    ax.set_title("Paired dose-slope test: ΔN per 100 eV active at 10 ns, 100 ns, 1 µs | ∫ΔN dt over the window. "
                 "Outlined: |t| > 2.78 and change > 5 %", color=INK, fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "trend_t.png"), dpi=150)
    plt.close(fig)


def reaction_origin(a, out):
    x = pd.read_csv(os.path.join(a, "reaction_origin.csv"))
    x = x[np.isclose(x["ageNs"], 1000.0)]
    groups = {"recent tracks only": ["recent-recent"], "older products involved": ["recent-older", "older-older"],
              "bulk partner": ["recent-bulk", "older-bulk"]}
    rates = sorted(x["rate_Gy_s"].unique())
    fig, axes = plt.subplots(2, 4, figsize=(13, 6.2), sharex=True, sharey=True)
    for ax, r in zip(axes.flat, rates):
        for i, (g, cls) in enumerate(groups.items()):
            d = x[(x["rate_Gy_s"] == r) & (x["class"].isin(cls))].groupby("trackCount").agg(
                dose=("doseGy", "first"), share=("share", "sum"), se=("share_se", lambda s: np.sqrt((s ** 2).sum())))
            d = d.sort_values("dose")
            ax.errorbar(d["dose"], d["share"], yerr=d["se"].fillna(0), color=SLOTS[i], marker=MARKERS[i], ms=4,
                        lw=1.5, capsize=2, elinewidth=0.8, label=g)
        ax.set_title(rate_label(r), color=INK, fontsize=10)
        ax.set_ylim(-0.02, 1.02)
        style(ax)
    axes.flat[-1].axis("off")
    h, l = axes.flat[0].get_legend_handles_labels()
    axes.flat[-1].legend(h, l, loc="center", frameon=False, fontsize=10, title="reaction origin", labelcolor=INK)
    for ax in axes[1]:
        ax.set_xlabel("dose at the stop (Gy)")
    for ax in axes[:, 0]:
        ax.set_ylabel("share of window reactions")
    fig.suptitle("Origin of the reactions in the 1 µs after the last track (recent = activated in the last µs before "
                 "beam-off)", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "reaction_origin.png"), dpi=150)
    plt.close(fig)


def beamoff_check(run_dirs, ref, out):
    rows = defaultdict(list)
    for d in run_dirs:
        for rid in os.listdir(d):
            m = ID.match(rid)
            if not m or int(m["k"]) != 560:
                continue
            o = os.path.join(d, rid, "output")
            import json
            with open(os.path.join(o, "ledger.json"), encoding="utf-8") as h:
                led = json.load(h)
            off = led["dose"]["beamOff_ns"]
            rate = float(led["rates"]["doseRate_Gy_per_s"])
            best = {}
            with open(os.path.join(o, "species.csv"), newline="", encoding="utf-8") as h:
                for row in csv.DictReader(h):
                    t = float(row["timeNs"])
                    if abs(t - off) <= 1e-6 * off:
                        best[row["species"]] = float(row["gCumulativePer100eV"])
            for s, g in best.items():
                rows[(rate, s)].append(g)
    ref_df = pd.read_csv(ref)
    rates = sorted({r for r, _ in rows})
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.6), sharex=True)
    for ax, s in zip(axes, SPECIES):
        ours = [(r, np.mean(rows[(r, s)]), np.std(rows[(r, s)], ddof=1) / np.sqrt(len(rows[(r, s)])))
                for r in rates if rows.get((r, s))]
        ax.errorbar([o[0] for o in ours], [o[1] for o in ours], yerr=[o[2] for o in ours], color=SLOTS[0],
                    marker=MARKERS[0], ms=4, lw=1.5, capsize=2, label="this study, 560 tracks (5 real.)")
        d = ref_df[ref_df["species"] == s].sort_values("rate")
        ax.errorbar(d["rate"], d["G_mean"], yerr=d["G_se"], color=SLOTS[1], marker=MARKERS[1], ms=4, lw=1.5,
                    capsize=2, label="1 Gy study, dose cutoff (20 real.)")
        ax.set_xscale("log")
        ax.set_title(LABEL[s], color=INK, fontsize=10)
        ax.set_xlabel("dose rate (Gy/s)")
        style(ax)
    axes[0].set_ylabel("G at beam-off (/100 eV)")
    axes[0].legend(fontsize=7, frameon=False, labelcolor=INK)
    fig.suptitle("Check: beam-off G of the 560-track runs against the 1 Gy study", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "beamoff_check.png"), dpi=150)
    plt.close(fig)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--analysis", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--runs-dir", action="append", default=[])
    p.add_argument("--ref-beamoff")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    dne_vs_dose(a.analysis, a.out)
    trend_t(a.analysis, a.out)
    reaction_origin(a.analysis, a.out)
    if a.runs_dir and a.ref_beamoff:
        beamoff_check(a.runs_dir, a.ref_beamoff, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
