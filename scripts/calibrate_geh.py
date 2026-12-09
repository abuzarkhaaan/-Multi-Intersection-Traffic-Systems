import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

import math

ROOT = Path(__file__).resolve().parent.parent


def geh(m, c):
    if m + c == 0:
        return 0.0
    return math.sqrt(2.0 * (m - c) ** 2 / (m + c))


def read_counts(path):
    counts = {}
    for interval in ET.parse(path).getroot().iter("interval"):
        for edge in interval.iter("edge"):
            counts[edge.get("id")] = counts.get(edge.get("id"), 0) + float(edge.get("entered", 0))
    return counts


def read_observed(path):
    with open(path, newline="") as f:
        return {r["link_id"]: float(r["observed_vph"]) for r in csv.DictReader(f)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--observed", required=True)
    p.add_argument("--simulated", required=True)
    p.add_argument("--output", default=str(ROOT / "calibration" / "geh_report.csv"))
    p.add_argument("--threshold", type=float, default=5.0)
    a = p.parse_args()
    obs = read_observed(a.observed)
    sim = read_counts(a.simulated)
    rows = []
    for link, o in obs.items():
        s = sim.get(link, 0.0)
        rows.append((link, o, s, geh(s, o)))
    with open(a.output, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["link_id", "observed_vph", "simulated_vph", "geh"])
        for r in rows:
            w.writerow([r[0], f"{r[1]:.1f}", f"{r[2]:.1f}", f"{r[3]:.3f}"])
    ok = sum(1 for r in rows if r[3] < a.threshold)
    print(f"{ok}/{len(rows)} links with GEH<{a.threshold} ({100.0 * ok / max(len(rows), 1):.1f}%)")


if __name__ == "__main__":
    main()
