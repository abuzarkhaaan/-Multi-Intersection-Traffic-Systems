import os
import sys
from pathlib import Path

import numpy as np

if "SUMO_HOME" in os.environ:
    sys.path.append(str(Path(os.environ["SUMO_HOME"]) / "tools"))
import traci

ROOT = Path(__file__).resolve().parent.parent


class TrafficEnv:
    def __init__(self, network, demand_scale=1.0, seed=0, warmup=300, horizon=3600,
                 delta_time=5, yellow=3, gui=False, label="env"):
        self.network = network
        self.demand_scale = demand_scale
        self.seed = seed
        self.warmup = warmup
        self.horizon = horizon
        self.delta_time = delta_time
        self.yellow = yellow
        self.gui = gui
        self.label = label
        self.cfg = ROOT / "configs" / f"{network}.sumocfg"
        self.conn = None
        self.tls = []
        self.lanes = {}
        self.n_phases = {}
        self.phase = {}
        self.prev_wait = {}
        self.t = 0

    def start(self):
        binary = "sumo-gui" if self.gui else "sumo"
        cmd = [binary, "-c", str(self.cfg), "--seed", str(self.seed),
               "--scale", str(self.demand_scale), "--no-warnings", "true",
               "--no-step-log", "true"]
        traci.start(cmd, label=self.label)
        self.conn = traci.getConnection(self.label)

    def reset(self):
        if self.conn is not None:
            self.conn.close()
        self.start()
        self.tls = list(self.conn.trafficlight.getIDList())
        self.lanes = {}
        self.n_phases = {}
        for tl in self.tls:
            ls = []
            for lane in self.conn.trafficlight.getControlledLanes(tl):
                if lane not in ls:
                    ls.append(lane)
            self.lanes[tl] = ls
            logic = self.conn.trafficlight.getAllProgramLogics(tl)[0]
            self.n_phases[tl] = len([p for p in logic.phases if "y" not in p.state])
            self.phase[tl] = 0
        for _ in range(self.warmup):
            self.conn.simulationStep()
        self.t = 0
        self.prev_wait = {tl: self._wait(tl) for tl in self.tls}
        return self.observe()

    def _queue(self, tl):
        return sum(self.conn.lane.getLastStepHaltingNumber(l) for l in self.lanes[tl])

    def _wait(self, tl):
        return sum(self.conn.lane.getWaitingTime(l) for l in self.lanes[tl])

    def observe(self):
        obs = {}
        for tl in self.tls:
            q = [self.conn.lane.getLastStepHaltingNumber(l) for l in self.lanes[tl]]
            d = [self.conn.lane.getLastStepVehicleNumber(l) for l in self.lanes[tl]]
            ph = np.zeros(self.n_phases[tl])
            ph[self.phase[tl] % self.n_phases[tl]] = 1.0
            obs[tl] = np.concatenate([ph, np.array(q, dtype=np.float32), np.array(d, dtype=np.float32)])
        return obs

    def _apply(self, tl, action):
        if action == self.phase[tl]:
            return False
        self.conn.trafficlight.setPhase(tl, self._yellow_index(tl, self.phase[tl]))
        self.phase[tl] = action
        return True

    def _yellow_index(self, tl, green_phase):
        return min(2 * green_phase + 1, len(self.conn.trafficlight.getAllProgramLogics(tl)[0].phases) - 1)

    def step(self, actions):
        switched = {tl: self._apply(tl, int(actions[tl])) for tl in self.tls}
        for _ in range(self.yellow):
            self.conn.simulationStep()
        for tl in self.tls:
            if switched[tl]:
                self.conn.trafficlight.setPhase(tl, 2 * self.phase[tl])
        for _ in range(max(self.delta_time - self.yellow, 1)):
            self.conn.simulationStep()
        self.t += self.delta_time
        rewards = {}
        for tl in self.tls:
            w = self._wait(tl)
            rewards[tl] = self.prev_wait[tl] - w
            self.prev_wait[tl] = w
        done = self.t >= self.horizon
        info = {
            "mean_queue": float(np.mean([self._queue(tl) for tl in self.tls])),
            "mean_wait": float(np.mean([self.prev_wait[tl] for tl in self.tls])),
            "arrived": self.conn.simulation.getArrivedNumber(),
        }
        return self.observe(), rewards, done, info

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None
