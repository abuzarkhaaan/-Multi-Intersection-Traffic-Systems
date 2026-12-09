import argparse
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMES = ["grid_1x2", "grid_2x3", "grid_4x4", "grid_6x6", "grid_8x8",
         "d2_irregular_a", "d2_irregular_b", "d2_irregular_c"]


def tool(name):
    return str(Path(os.environ["SUMO_HOME"]) / "tools" / name)


def generate(name, counts=None, seed=0, period=1.2):
    net = ROOT / "networks" / f"{name}.net.xml"
    out = ROOT / "routes" / f"{name}.rou.xml"
    trips = ROOT / "routes" / f"{name}.trips.xml"
    subprocess.run([
        "python", tool("randomTrips.py"), "-n", str(net),
        "-e", "3600", "-p", str(period), "--seed", str(seed),
        "--fringe-factor", "10", "--lanes",
        "--validate", "-o", str(trips), "-r", str(out),
    ], check=True)
    if counts:
        subprocess.run([
            "python", tool("routeSampler.py"), "-r", str(out),
            "--edgedata-files", str(counts), "--edgedata-attribute", "entered",
            "-o", str(out), "--seed", str(seed),
        ], check=True)
    if trips.exists():
        trips.unlink()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--networks", nargs="*", default=NAMES)
    p.add_argument("--counts", default=None)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    for n in a.networks:
        generate(n, a.counts, a.seed)


if __name__ == "__main__":
    main()
