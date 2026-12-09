import argparse
import csv
import itertools
from pathlib import Path

import numpy as np

from traffic_env import TrafficEnv

ROOT = Path(__file__).resolve().parent.parent
DEMANDS = [0.4, 0.6, 0.8, 1.0, 1.2, 1.4]
SEEDS = list(range(10))


def fixed_policy(env, obs):
    return {tl: env.phase[tl] for tl in env.tls}


def cyclic_policy(period):
    state = {"k": 0}

    def policy(env, obs):
        state["k"] += 1
        if state["k"] % period == 0:
            return {tl: (env.phase[tl] + 1) % env.n_phases[tl] for tl in env.tls}
        return {tl: env.phase[tl] for tl in env.tls}

    return policy


def max_pressure_policy(env, obs):
    acts = {}
    for tl in env.tls:
        n = env.n_phases[tl]
        q = obs[tl][n:n + len(env.lanes[tl])]
        half = len(q) // n if n else 1
        scores = [q[i * half:(i + 1) * half].sum() for i in range(n)]
        acts[tl] = int(np.argmax(scores))
    return acts


POLICIES = {"fixed": lambda: fixed_policy, "cyclic": lambda: cyclic_policy(6), "maxpressure": lambda: max_pressure_policy}


def run(network, demand, seed, policy_name):
    env = TrafficEnv(network, demand_scale=demand, seed=seed, warmup=300, horizon=3600,
                     label=f"{network}_{demand}_{seed}")
    policy = POLICIES[policy_name]()
    obs = env.reset()
    ret = 0.0
    queues, waits = [], []
    done = False
    while not done:
        obs, rew, done, info = env.step(policy(env, obs))
        ret += sum(rew.values())
        queues.append(info["mean_queue"])
        waits.append(info["mean_wait"])
    env.close()
    return {"network": network, "demand": demand, "seed": seed, "policy": policy_name,
            "return": ret, "mean_queue": float(np.mean(queues)), "mean_wait": float(np.mean(waits))}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--network", default="grid_4x4")
    p.add_argument("--policy", default="maxpressure", choices=list(POLICIES))
    p.add_argument("--output", default=str(ROOT / "episodes.csv"))
    a = p.parse_args()
    fields = ["network", "demand", "seed", "policy", "return", "mean_queue", "mean_wait"]
    with open(a.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for demand, seed in itertools.product(DEMANDS, SEEDS):
            w.writerow(run(a.network, demand, seed, a.policy))
            f.flush()


if __name__ == "__main__":
    main()
