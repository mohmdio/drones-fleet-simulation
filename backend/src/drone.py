import math
import random
import time
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Dict, Any
from pathlib import Path
import os
from logging_utils import log_state_change



# Drone states per requirements
class DroneState(Enum):
    GROUNDED = auto()
    TAKING_OFF = auto()
    IN_FLIGHT = auto()
    RETURNING = auto()
    LANDING = auto()


@dataclass
class Drone:
    # The properties below are returned in the snapshot to the consumers
    drone_id: str
    state: DroneState = DroneState.GROUNDED
    altitude_m: float = 0.0
    battery_percentage: float = 100.0
    rate_of_climb_mps: float = 0.0

    @property
    def low_battery_warning(self) -> bool:
        return self.battery_percentage < 20.0

    # Internal state (not exposed)
    state_t0: float = field(default_factory=time.monotonic)
    target_altitude_m: float = 0.0
    mission_duration_s: float = 0.0
    last_update_t: float = field(default_factory=time.monotonic)
    last_altitude_m: float = 0.0

    # Simulation parameters (randomized per drone instance)
    takeoff_rate_mps: float = field(default_factory=lambda: random.uniform(1.8, 3.0))
    landing_rate_mps: float = field(default_factory=lambda: random.uniform(1.5, 2.5))
    cruise_altitude_m: float = field(default_factory=lambda: random.uniform(30.0, 60.0))
    nominal_mission_s: float = field(default_factory=lambda: random.uniform(45.0, 120.0))
    drain_takeoff: float = field(default_factory=lambda: random.uniform(0.08, 0.12))
    drain_inflight: float = field(default_factory=lambda: random.uniform(0.05, 0.08))
    drain_return: float = field(default_factory=lambda: random.uniform(0.06, 0.10))
    drain_landing: float = field(default_factory=lambda: random.uniform(0.03, 0.05))
    drain_grounded: float = 0.0
    # Added ground recharge just to simulate battery charging when grounded
    recharge_grounded: float = field(default_factory=lambda: random.uniform(0.20, 0.33))

    def _now(self) -> float:
        return time.monotonic()

    def _elapsed_in_state(self) -> float:
        return self._now() - self.state_t0

    def _set_state(self, new_state: DroneState) -> None:
        if new_state == self.state:
            return 

        old = self.state
        try:
            log_state_change(self.drone_id, old.name, new_state.name)
        except Exception:
            pass
    
        self.state = new_state
        self.state_t0 = self._now()
        if new_state == DroneState.TAKING_OFF:
            self.target_altitude_m = self.cruise_altitude_m
        elif new_state == DroneState.IN_FLIGHT:
            self.mission_duration_s = self.nominal_mission_s

    def _drain_battery(self, rate_pct_per_s: float, dt: float) -> None:
        self.battery_percentage = max(0.0, self.battery_percentage - rate_pct_per_s * dt)

    def _recharge_battery(self, dt: float) -> None:
        if self.battery_percentage < 100.0:
            self.battery_percentage = min(100.0, self.battery_percentage + self.recharge_grounded * dt)

    def _apply_altitude_noise(self, base: float) -> float:
        # small noise to avoid perfectly smooth altitude, trying to look more realistic :)
        return base + random.uniform(-0.15, 0.15)

    def update(self, dt: float) -> None:
        if dt > 0:
            # rate_of_climb in meter per second, calculated from the change in altitude over time
            self.rate_of_climb_mps = (self.altitude_m - self.last_altitude_m) / dt
        self.last_altitude_m = self.altitude_m

        # State-specific dynamics & transitions
        if self.state == DroneState.GROUNDED:
            # Recharge; auto-start a mission when charged enough and after a short idle
            self._recharge_battery(dt)

            # Idle time before next cycle to look realistic, and start only if battery > 30%
            if self._elapsed_in_state() > random.uniform(5.0, 12.0) and self.battery_percentage > 25.0:
                self._set_state(DroneState.TAKING_OFF)

        elif self.state == DroneState.TAKING_OFF:
            # Drain battery and climb
            self._drain_battery(self.drain_takeoff, dt)
            climbed = self.takeoff_rate_mps * dt
            self.altitude_m = self._apply_altitude_noise(min(self.target_altitude_m, self.altitude_m + climbed))

            # Transition when we reach cruise
            if self.altitude_m >= self.target_altitude_m - 0.5:
                self.altitude_m = self._apply_altitude_noise(self.target_altitude_m)
                self._set_state(DroneState.IN_FLIGHT)

            # If battery gets too low during takeoff, abort to LANDING
            if self.low_battery_warning:
                self._set_state(DroneState.LANDING)

        elif self.state == DroneState.IN_FLIGHT:
            # Drain, hold altitude with small oscillation
            self._drain_battery(self.drain_inflight, dt)
            # Gentle altitude wander to simulate minor adjustments
            wobble = math.sin(self._now() * 0.6 + hash(self.drone_id) % 7) * 0.5
            self.altitude_m = self._apply_altitude_noise(self.target_altitude_m + wobble)

            self.mission_duration_s -= dt
            if self.mission_duration_s <= 0:
                self._set_state(DroneState.RETURNING)
            # Early return if low battery
            if self.low_battery_warning:
                self._set_state(DroneState.RETURNING)

        elif self.state == DroneState.RETURNING:
            self._drain_battery(self.drain_return, dt)
            # gentle descent to simulate return flight
            desired = max(10.0, self.target_altitude_m - 0.6 * self.takeoff_rate_mps * self._elapsed_in_state())
            if self.altitude_m > desired:
                self.altitude_m = self._apply_altitude_noise(
                    max(desired, self.altitude_m - self.landing_rate_mps * 0.4 * dt))
            else:
                self.altitude_m = self._apply_altitude_noise(desired)

            # Decide to land when near home (simulate by timer) or battery getting critical
            if self._elapsed_in_state() > random.uniform(10.0, 25.0) or self.battery_percentage < 10.0:
                self._set_state(DroneState.LANDING)

        elif self.state == DroneState.LANDING:
            self._drain_battery(self.drain_landing, dt)
            self.altitude_m = self._apply_altitude_noise(max(0.0, self.altitude_m - self.landing_rate_mps * dt))
            if self.altitude_m <= 0.2:
                self.altitude_m = 0.0
                self._set_state(DroneState.GROUNDED)

        # Clamp altitude
        self.altitude_m = max(0.0, self.altitude_m)

    def snapshot(self) -> Dict[str, Any]:
        # This will be returned to the consumers (our vue.js app)
        return {
            "drone_id": self.drone_id,
            "state": self.state.name,
            "altitude_m": round(self.altitude_m, 2),
            "battery_pct": round(self.battery_percentage, 2),
            "low_battery_warning": self.low_battery_warning,
            "rate_of_climb_mps": round(self.rate_of_climb_mps, 2),
        }
