#!/usr/bin/env python
"""Figures of the paired phase-space dose-rate study, plus one movie per rate.

Usage:
    python phsp_study_plots.py --pulse <phsp_study_analysis output> --gvalues <analyze.py output>
                               --out <dir> [--movie-run <snapshots.h5> ...]

Figures (png): beamoff_g.png (G at beam-off vs rate, mean +- SE), paired_dg.png (paired
difference to 1 Gy/s), pulse_g.png (per-track G(age) per rate, ages where at least half of the
tracks are still alone), pulse_by_pulse.png (per-track G at 1 and 100 ns vs track index, mean over
realizations), production.png (produced and consumed per species and rate), gcum_time.png
(G_cum(t) from analyze.py). Movies: scripts/movie.py on each --movie-run, named after its rate dir.
"""
import argparse
import os
import subprocess
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

KEY = ["e_aq^-1", "°OH^0", "H^0", "H_2^0", "H2O2^0", "H3O^1", "OH^-1"]
LABEL = {"e_aq^-1": "e$_{aq}^-$", "°OH^0": "·OH", "H^0": "H·", "H_2^0": "H$_2$", "H2O2^0": "H$_2$O$_2$",
         "H3O^1": "H$_3$O$^+$", "OH^-1": "OH$^-$"}


def rate_label(r):
    return "%g Gy/s" % r


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pulse", required=True)
    p.add_argument("--gvalues", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--movie-run", action="append", default=[])
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    pb = pd.read_csv(os.path.join(a.pulse, "paired_beamoff.csv"))
    rates = sorted(pb["rate"].unique())

    for col, se, name, ylabel in (("G_mean", "G_se", "beamoff_g.png", "G at beam-off (/100 eV)"),
                                  ("dG_vs_rate1", "dG_se", "paired_dg.png", "G - G(1 Gy/s), paired (/100 eV)")):
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for s in KEY:
            d = pb[pb["species"] == s].sort_values("rate")
            ax.errorbar(d["rate"], d[col], yerr=d[se].fillna(0), marker="o", capsize=3, label=LABEL[s])
        ax.set_xscale("log"); ax.set_xlabel("dose rate (Gy/s)"); ax.set_ylabel(ylabel)
        ax.axhline(0, color="k", lw=0.5); ax.legend(ncol=2, fontsize=8); ax.grid(alpha=0.3)
        fig.tight_layout(); fig.savefig(os.path.join(a.out, name), dpi=150); plt.close(fig)

    pg = pd.read_csv(os.path.join(a.pulse, "pulse_g.csv"))
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
    for ax, s in zip(axes.flat, ["e_aq^-1", "°OH^0", "H2O2^0", "H_2^0"]):
        for r in rates:
            d = pg[(pg["species"] == s) & (pg["rate"] == r)].sort_values("age_ns")
            d = d[d["n_tracks"] >= 0.5 * d["n_tracks"].max()]
            ax.plot(d["age_ns"], d["G_pulse"], label=rate_label(r))
        ax.set_xscale("log"); ax.set_title(LABEL[s]); ax.grid(alpha=0.3)
    for ax in axes[1]:
        ax.set_xlabel("age after the track (ns)")
    for ax in axes[:, 0]:
        ax.set_ylabel("per-track G (/100 eV)")
    axes[0, 0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(a.out, "pulse_g.png"), dpi=150); plt.close(fig)

    pp = pd.read_csv(os.path.join(a.pulse, "pulse_by_pulse.csv"))
    pp["G100"] = 100 * pp["dN_100ns"] / pp["E_eV"]
    pp["G1ps"] = 100 * pp["dN_0.001ns"] / pp["E_eV"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    for ax, (s, col) in zip(axes.flat, [(s, c) for c in ("1ns", "100ns") for s in ("e_aq^-1", "°OH^0")]):
        for r in rates:
            d = pp[(pp["species"] == s) & (pp["rate"] == r)]
            reach = d["dN_%s" % col].notna().mean()
            d = d.dropna(subset=["dN_%s" % col])
            g = d.groupby("track").apply(lambda x: 100 * x["dN_%s" % col].sum() / x["E_eV"].sum(), include_groups=False)
            if reach >= 0.5:
                ax.plot(g.index, g.rolling(10, min_periods=1).mean(), label=rate_label(r))
        ax.set_xlabel("track index (arrival order)"); ax.set_ylabel("per-track G (10-track mean)")
        ax.set_title("%s at %s (rates where >= 50%% of tracks reach it)" % (LABEL[s], col), fontsize=9)
        ax.grid(alpha=0.3)
    axes[0, 0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(a.out, "pulse_by_pulse.png"), dpi=150); plt.close(fig)

    pr = pd.read_csv(os.path.join(a.pulse, "production.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    w = 0.8 / len(rates)
    for ax, col in zip(axes, ["produced", "consumed"]):
        for i, r in enumerate(rates):
            d = pr[pr["rate"] == r].set_index("species").reindex(KEY)
            ax.bar(np.arange(len(KEY)) + i * w, d[col], w, label=rate_label(r))
        ax.set_xticks(np.arange(len(KEY)) + 0.4 - w / 2, [LABEL[s] for s in KEY])
        ax.set_title("%s by reactions over the irradiation (/100 eV)" % col); ax.grid(alpha=0.3, axis="y")
    axes[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(a.out, "production.png"), dpi=150); plt.close(fig)

    gv = pd.read_csv(os.path.join(a.gvalues, "gvalues_time.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, s in zip(axes, ["e_aq^-1", "H2O2^0"]):
        for r in rates:
            d = gv[(gv["species"] == s) & (gv["rate_Gy_s"] == r)].sort_values("time_ns")
            ax.plot(d["time_ns"], d["G_cum"], label=rate_label(r))
        ax.set_xscale("log"); ax.set_xlabel("time since first track (ns)"); ax.set_ylabel("G_cum (/100 eV)")
        ax.set_title(LABEL[s]); ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(a.out, "gcum_time.png"), dpi=150); plt.close(fig)

    movie = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "movie.py")
    for h5 in a.movie_run:
        name = os.path.basename(os.path.dirname(os.path.dirname(h5)))
        subprocess.run([sys.executable, movie, h5, "--out", os.path.join(a.out, "movie_%s.mp4" % name),
                        "--box-half-side-nm", "2000", "--spin", "1"], check=True)
    print("phsp_study_plots: figures and %d movies in %s" % (len(a.movie_run), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
