#!/usr/bin/env python
"""Write one doseCutoff history config per dose rate and realization, plus plan.json.

Usage:
    python make_configs.py --library <capture library dir> --study study.json --out <plan dir>
                           [--output-root <dir>] [--realizations RATE=N ...] [--snapshots]

Every run gets distinct chemistry and source seeds (chemistrySeedBase + k, sourceSeedBase + k,
k counting all runs of all rates in order). The library may be shared by all runs; each run starts
at its own packet offset (`firstPacket`), drawn uniformly (PCG64 seeded by sourceSeedBase) among
the offsets from which the library still holds the target dose plus one maximum track, so that
`history` never runs out of packets. `--realizations 0.1=4 1e4=20` overrides study.json.

Beam stops (`stopTracks` in study.json, with `--paired-blocks`): one config per rate, stop and
realization. The run of stop k delivers exactly k tracks (`trackCount = k`, no doseGy), realization r
of every rate and stop uses block r of the library (packets r*K .. r*K + K - 1, K the largest stop)
and the seeds base + r, so the run of stop k replays the first k arrivals of the run of the largest
stop. `postBeamNs`, `ageGridArrivals`, `commonGridPointsPerDecade`, `pH` (a value or "none"),
`o2Percent` and `chemistry` are written when set.
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

DEFAULTS = {
    "doseGy": 1.0,
    "halfBoxUm": 2.0,
    "worldHalfSideUm": 3.0,
    "steadyStateWindow": 50,
    "steadyStateTolerance": 0.05,
    "steadyStateMinMean": 0.0,
    "ageGridPointsPerDecade": 0,
    "chemistrySeedBase": 1000,
    "sourceSeedBase": 500000,
    "firstPacket": None,
    "maxArrivals": 100000,
    "progressIntervalS": 30,
    "wallTimeCapS": 2700,
    "stopTracks": None,
    "postBeamNs": None,
    "ageGridArrivals": None,
    "commonGridPointsPerDecade": None,
    "pH": None,          # "none" or a value; omitted = history's default (pH 7 buffer)
    "o2Percent": None,   # omitted = no O2
    "chemistry": None,   # omitted = PureWater
}
MAX_SEED = 2147483647
EV_TO_J = 1.602176634e-19


def rate_key(rate):
    return "%g" % float(rate)


def box_mass_kg(half_box_um):
    return 1000.0 * (2.0 * half_box_um * 1e-6) ** 3


def target_energy_ev(dose_gy, half_box_um):
    return dose_gy * box_mass_kg(half_box_um) / EV_TO_J


def load_study(path, overrides=None):
    with open(path, encoding="utf-8") as handle:
        raw = json.load(handle)
    study = dict(DEFAULTS)
    study.update(raw)
    if "rates" not in study:
        raise ValueError("study.json: missing key 'rates'")
    study["rates"] = [float(r) for r in study["rates"]]
    if not study["rates"] or any(r <= 0 for r in study["rates"]):
        raise ValueError("study.json: rates must be positive")
    counts = {}
    given = dict(study.get("realizations", {}))
    given.update(overrides or {})
    for rate in study["rates"]:
        found = [k for k in given if float(k) == rate]
        if not found:
            raise ValueError("no realization count for rate %s" % rate_key(rate))
        n = int(given[found[-1]])
        if n < 0:
            raise ValueError("negative realization count for rate %s" % rate_key(rate))
        counts[rate_key(rate)] = n
    study["realizations"] = counts
    if study["doseGy"] <= 0 or study["halfBoxUm"] <= 0:
        raise ValueError("doseGy and halfBoxUm must be positive")
    if study["stopTracks"] is not None:
        stops = [int(k) for k in study["stopTracks"]]
        if not stops or any(k < 1 for k in stops) or stops != sorted(set(stops)):
            raise ValueError("stopTracks must be increasing positive track counts")
        if stops[-1] > int(study["maxArrivals"]):
            raise ValueError("the largest stop exceeds maxArrivals")
        study["stopTracks"] = stops
    if study["postBeamNs"] is not None:
        if float(study["postBeamNs"]) < 0:
            raise ValueError("postBeamNs must not be negative")
        if float(study["postBeamNs"]) > 0 and int(study["steadyStateWindow"]) != 0:
            raise ValueError("postBeamNs > 0 needs steadyStateWindow = 0")
    if study["ageGridArrivals"] not in (None, "all", "last"):
        raise ValueError("ageGridArrivals must be all or last")
    return study


def feasible_offsets(deposits, target_ev):
    """Offsets i such that the packets from i hold target_ev plus one maximum-deposit track."""
    deposits = np.asarray(deposits, dtype=float)
    need = target_ev + deposits.max()
    tail = np.cumsum(deposits[::-1])[::-1]   # tail[i] = sum of deposits[i:]
    return np.nonzero(tail >= need)[0]


def build_runs(study, deposits, snapshots=False):
    """Pure: the run list (no files)."""
    target = target_energy_ev(study["doseGy"], study["halfBoxUm"])
    offsets = feasible_offsets(deposits, target)
    if len(offsets) == 0:
        raise ValueError("the library holds %.4g eV, less than the %.4g eV of %g Gy plus one track"
                         % (float(np.sum(deposits)), target, study["doseGy"]))
    rng = np.random.Generator(np.random.PCG64(int(study["sourceSeedBase"])))
    runs = []
    k = 0
    for rate in study["rates"]:
        key = rate_key(rate)
        for r in range(study["realizations"][key]):
            chem = int(study["chemistrySeedBase"]) + k
            src = int(study["sourceSeedBase"]) + k
            if not (1 <= chem <= MAX_SEED and 1 <= src <= MAX_SEED):
                raise ValueError("seed out of range for run %d" % k)
            first = study["firstPacket"]
            first = int(first) if first is not None else int(rng.choice(offsets))
            if first not in set(offsets.tolist()):
                raise ValueError("firstPacket %d cannot reach the target dose" % first)
            runs.append({"id": "r%s_%03d" % (key, r), "rate_Gy_s": rate, "realization": r,
                         "chemistrySeed": chem, "sourceSeed": src, "firstPacket": first,
                         "snapshots": bool(snapshots)})
            k += 1
    return runs


def paired_block_starts(deposits, target_ev, count):
    """Consecutive disjoint blocks: block r starts where block r-1 reached target_ev.

    Returns the first packet of each of `count` blocks; raises ValueError when the
    library cannot hold them all (each block must reach the target)."""
    deposits = np.asarray(deposits, dtype=float)
    starts = []
    start = 0
    for r in range(count):
        cum = np.cumsum(deposits[start:])
        hit = np.nonzero(cum >= target_ev)[0]
        if len(hit) == 0:
            raise ValueError("the library holds only %d paired blocks of %.4g eV, %d requested"
                             % (r, target_ev, count))
        starts.append(start)
        start += int(hit[0]) + 1
    return starts


def build_paired_runs(study, deposits, snapshots=False):
    """Paired blocks (pure): realization r of EVERY rate starts at block r (consecutive,
    disjoint blocks, each holding the target dose) with the same chemistry and source seeds
    (chemistrySeedBase + r, sourceSeedBase + r), so all rates consume the same tracks in the
    same order and their arrival times differ only by the 1/rate scale. Priority: lower
    realizations first, then slower rates first (study["rateOrder"], default the given order)."""
    target = target_energy_ev(study["doseGy"], study["halfBoxUm"])
    n_max = max(study["realizations"].values())
    starts = paired_block_starts(deposits, target, n_max)
    order = [float(r) for r in study.get("rateOrder", study["rates"])]
    runs = []
    for rate in study["rates"]:
        key = rate_key(rate)
        rank = order.index(rate) if rate in order else len(order)
        for r in range(study["realizations"][key]):
            chem = int(study["chemistrySeedBase"]) + r
            src = int(study["sourceSeedBase"]) + r
            if not (1 <= chem <= MAX_SEED and 1 <= src <= MAX_SEED):
                raise ValueError("seed out of range for realization %d" % r)
            runs.append({"id": "r%s_%03d" % (key, r), "rate_Gy_s": rate, "realization": r,
                         "chemistrySeed": chem, "sourceSeed": src, "firstPacket": starts[r],
                         "snapshots": bool(snapshots),
                         "priority": int(max(-1000, 1000 - 10 * r - rank))})
    return runs


def build_stop_runs(study, deposits, snapshots=False):
    """Beam stops (pure): one run per rate, stop and realization. Realization r of every rate and
    stop starts at packet r*K (K the largest stop) with the seeds base + r. Priority (orket,
    -1000..1000): lower realizations first; within one, the larger stops first (the longest runs
    start early); rates tie."""
    stops = study["stopTracks"]
    block = stops[-1]
    n_max = max(study["realizations"].values())
    if n_max * block > len(deposits):
        raise ValueError("the library holds %d packets, %d realizations of %d tracks need %d"
                         % (len(deposits), n_max, block, n_max * block))
    runs = []
    for rate in study["rates"]:
        key = rate_key(rate)
        for r in range(study["realizations"][key]):
            chem = int(study["chemistrySeedBase"]) + r
            src = int(study["sourceSeedBase"]) + r
            if not (1 <= chem <= MAX_SEED and 1 <= src <= MAX_SEED):
                raise ValueError("seed out of range for realization %d" % r)
            for s, k in enumerate(stops):
                priority = 1000 - 100 * r - min(99, 4 * (len(stops) - 1 - s))
                runs.append({"id": "r%s_k%03d_%03d" % (key.replace("e+0", "e").replace("e+", "e"), k, r), "rate_Gy_s": rate, "realization": r,
                             "trackCount": k, "chemistrySeed": chem, "sourceSeed": src,
                             "firstPacket": r * block, "snapshots": bool(snapshots),
                             "priority": int(max(-1000, priority))})
    return runs


def config_text(study, run, library_path):
    lines = [
        "# generated by make_configs.py",
        "mode = doseCutoff",
        "libraryDir = %s" % library_path,
        "halfBoxUm = %r" % float(study["halfBoxUm"]),
        "worldHalfSideUm = %r" % float(study["worldHalfSideUm"]),
        "chemistrySeed = %d" % run["chemistrySeed"],
        "sourceSeed = %d" % run["sourceSeed"],
        "doseRateGyPerS = %r" % float(run["rate_Gy_s"]),
        ("trackCount = %d" % run["trackCount"]) if run.get("trackCount") else "doseGy = %r" % float(study["doseGy"]),
        "firstPacket = %d" % run["firstPacket"],
        "maxArrivals = %d" % int(study["maxArrivals"]),
        "steadyStateWindow = %d" % int(study["steadyStateWindow"]),
        "steadyStateTolerance = %r" % float(study["steadyStateTolerance"]),
        "steadyStateMinMean = %r" % float(study["steadyStateMinMean"]),
        "ageGridPointsPerDecade = %d" % int(study["ageGridPointsPerDecade"]),
    ]
    if study.get("postBeamNs") is not None:
        lines.append("postBeamNs = %r" % float(study["postBeamNs"]))
    if study.get("ageGridArrivals") is not None:
        lines.append("ageGridArrivals = %s" % study["ageGridArrivals"])
    if study.get("commonGridPointsPerDecade") is not None:
        lines.append("commonGridPointsPerDecade = %d" % int(study["commonGridPointsPerDecade"]))
    if study.get("pH") is not None:
        lines.append("pH = %s" % study["pH"])
    if study.get("o2Percent") is not None:
        lines.append("o2Percent = %r" % float(study["o2Percent"]))
    if study.get("chemistry") is not None:
        lines.append("chemistry = %s" % study["chemistry"])
    if float(study["progressIntervalS"]) > 0:
        lines.append("progressIntervalS = %r" % float(study["progressIntervalS"]))
    if run["snapshots"]:
        lines.append("snapshots = true")
        if study.get("snapshotsPerDecade") is not None:
            lines.append("snapshotsPerDecade = %d" % int(study["snapshotsPerDecade"]))
    return "\n".join(lines) + "\n"


def read_deposits(library_dir):
    with open(os.path.join(library_dir, "library.csv"), newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if [int(r["packetIndex"]) for r in rows] != list(range(len(rows))):
        raise ValueError("library.csv packet indices are not 0..N-1")
    return [float(r["energyDepositEv"]) for r in rows]


def relpath_or_abs(path, start):
    try:
        return os.path.relpath(path, start).replace("\\", "/")
    except ValueError:
        return os.path.abspath(path).replace("\\", "/")


def parse_overrides(items):
    out = {}
    for item in items or []:
        rate, _, n = item.partition("=")
        if not n:
            raise ValueError("--realizations takes RATE=N, got %r" % item)
        out[rate] = int(n)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--library", required=True)
    parser.add_argument("--study", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--output-root")
    parser.add_argument("--realizations", nargs="*")
    parser.add_argument("--snapshots", action="store_true", help="snapshots = true in every config")
    parser.add_argument("--paired-blocks", action="store_true",
                        help="realization r of every rate uses block r of the library and seeds base + r "
                             "(build_paired_runs); each run gets an orket priority")
    parser.add_argument("--absolute-library", action="store_true",
                        help="write libraryDir as an absolute path (configs copied by g4-study)")
    args = parser.parse_args(argv)
    if os.path.isdir(args.out) and os.listdir(args.out):
        print("make_configs: output directory is not empty: " + args.out, file=sys.stderr)
        return 2
    try:
        study = load_study(args.study, parse_overrides(args.realizations))
        deposits = read_deposits(args.library)
        if study["stopTracks"] is not None and not args.paired_blocks:
            raise ValueError("stopTracks needs --paired-blocks")
        builder = build_paired_runs if args.paired_blocks else build_runs
        if study["stopTracks"] is not None:
            builder = build_stop_runs
        runs = builder(study, deposits, args.snapshots)
    except (ValueError, OSError) as error:
        print("make_configs: " + str(error), file=sys.stderr)
        return 2
    output_root = args.output_root or os.path.join(args.out, "out")
    entries = []
    for run in runs:
        run_dir = os.path.join(args.out, "runs", run["id"])
        os.makedirs(run_dir, exist_ok=True)
        cfg = os.path.join(run_dir, "history.cfg")
        with open(cfg, "w", encoding="utf-8", newline="\n") as handle:
            library = (os.path.abspath(args.library).replace("\\", "/") if args.absolute_library
                       else relpath_or_abs(args.library, run_dir))
            handle.write(config_text(study, run, library))
        entries.append(dict(run, config=relpath_or_abs(cfg, args.out),
                            output=relpath_or_abs(os.path.join(output_root, run["id"]), args.out)))
    plan = {
        "formatVersion": 1,
        "library": relpath_or_abs(args.library, args.out),
        "librarySize": len(deposits),
        "libraryEnergyDeposit_eV": float(sum(deposits)),
        "boxMass_kg": box_mass_kg(study["halfBoxUm"]),
        "targetEnergy_eV": target_energy_ev(study["doseGy"], study["halfBoxUm"]),
        "study": {k: v for k, v in study.items()},
        "outputRoot": relpath_or_abs(output_root, args.out),
        "runs": entries,
    }
    with open(os.path.join(args.out, "plan.json"), "w", encoding="utf-8") as handle:
        json.dump(plan, handle, indent=2)
    print("plan: %d runs over %d rates, library %d packets" % (len(entries), len(study["rates"]), len(deposits)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
