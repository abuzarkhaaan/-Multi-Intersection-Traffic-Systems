# Multi-Intersection Traffic Systems

SUMO-based traffic simulation datasets and tooling for multi-intersection signal control research.

## Contents
- `networks/` – SUMO networks: grids (1x2, 2x3, 4x4, 6x6, 8x8) and irregular layouts (d2_irregular_a/b/c)
- `routes/` – generated vehicle demand per network
- `detectors/` – detector (`.add.xml`) definitions
- `configs/` – `.sumocfg` files tying each scenario together
- `calibration/` – GEH calibration report
- `scripts/` – network/route generation, GEH calibration, episode runner, paired interventions, and a traffic RL environment (`traffic_env.py`)

## Usage
Requires [SUMO](https://sumo.dlr.de/) and Python 3.

```bash
sumo -c configs/grid_4x4.sumocfg
python scripts/run_episodes.py
```
