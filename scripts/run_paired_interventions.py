import argparse
import csv
import random
from pathlib import Path

import numpy as np

from traffic_env import TrafficEnv

ROOT = Path(__file__).resolve().parent.parent
REGIMES = {"low": 0.6, "nominal": 1.0, "high": 1.4}
N_PAIRS = 200
LOOKAHEAD = 12


def rollout(env, actions, hold, steps):
    total = 0.0
    for k in range(steps):
        a = actions if k == 0 else {tl: env.phase[tl] for tl in env.tls}
        a = dict(a)
        for tl in env.tls:
            if k > 0 and tl not in hold:
                a[tl] = env.phase[tl]
        _, rew, _, _ = env.step(a)
        total += sum(rew.values())
    return total


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--network", default="grid_4x4")
    p.add_argument("--pairs", type=int, default=N_PAIRS)
    p.add_argument("--output", default=str(ROOT / "paired_interventions.csv"))
    a = p.parse_args()
    fields = ["network", "regime", "action", "pair", "treated_return", "control_return", "effect"]
    with open(a.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for regime in REGIMES:
            probe = TrafficEnv(a.network, demand_scale=REGIMES[regime], label="probe")
            probe.reset()
            n_actions = max(probe.n_phases.values())
            probe.close()
            for action in range(n_actions):
                for pair in range(a.pairs):
                    seed = pair
                    rng = random.Random(seed * 7919 + action)
                    returns = {}
                    for arm in ("treated", "control"):
                        env = TrafficEnv(a.network, demand_scale=REGIMES[regime], seed=seed,
                                         label=f"{regime}_{action}_{pair}_{arm}")
                        env.reset()
                        target = env.tls[rng.randrange(len(env.tls))]
                        acts = {tl: env.phase[tl] for tl in env.tls}
                        if arm == "treated":
                            acts[target] = action % env.n_phases[target]
                        returns[arm] = rollout(env, acts, {target}, LOOKAHEAD)
                        env.close()
                    w.writerow({"network": a.network, "regime": regime, "action": action, "pair": pair,
                                "treated_return": returns["treated"], "control_return": returns["control"],
                                "effect": returns["treated"] - returns["control"]})
                    f.flush()


if __name__ == "__main__":
    main()
