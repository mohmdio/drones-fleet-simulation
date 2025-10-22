import random
import time
from typing import Dict, Any, List

from drone import Drone


class Simulator:
    def __init__(self, n: int = 3):
        self.drones: List[Drone] = [
            Drone(drone_id=f"Drone {i + 1}",
                  # Keeping smaller initial battery to see more activity in the demo
                  battery_percentage=random.uniform(25.0, 30.0),
                  altitude_m=0.0)
            for i in range(n)
        ]
        self._last_tick = time.monotonic()

    def step(self) -> None:
        now = time.monotonic()
        dt = now - self._last_tick
        self._last_tick = now

        # To prevent unrealistic jumps like a drone instantly draining its battery if the app lagged
        dt = min(dt, 0.2)

        for drone in self.drones:
            drone.update(dt)

    def snapshot(self) -> Dict[str, Any]:
        return {
            "timestamp": time.time(),
            "fleet": [drone.snapshot() for drone in self.drones]
        }
