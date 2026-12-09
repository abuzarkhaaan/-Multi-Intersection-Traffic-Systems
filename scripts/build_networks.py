import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NET = ROOT / "networks"

GRIDS = {"grid_1x2": (1, 2), "grid_2x3": (2, 3), "grid_4x4": (4, 4), "grid_6x6": (6, 6), "grid_8x8": (8, 8)}


def build_grid(name, rows, cols):
    subprocess.run([
        "netgenerate", "--grid",
        f"--grid.x-number={cols}", f"--grid.y-number={rows}",
        "--grid.x-length=300", "--grid.y-length=300",
        "--grid.attach-length=300",
        "--default.lanenumber=2", "--default.speed=13.89",
        "--tls.guess=true", "--default-junction-type=traffic_light",
        "--output-file", str(NET / f"{name}.net.xml"),
    ], check=True)


def build_irregular(name):
    d2 = ROOT / "d2" / name
    subprocess.run([
        "netconvert",
        "--node-files", str(d2 / "nodes.nod.xml"),
        "--edge-files", str(d2 / "edges.edg.xml"),
        "--tls.guess=true", "--tls.default-type=static",
        "--output-file", str(NET / f"{name}.net.xml"),
    ], check=True)


def main():
    NET.mkdir(exist_ok=True)
    for name, (rows, cols) in GRIDS.items():
        build_grid(name, rows, cols)
    for name in ("d2_irregular_a", "d2_irregular_b", "d2_irregular_c"):
        build_irregular(name)


if __name__ == "__main__":
    main()
