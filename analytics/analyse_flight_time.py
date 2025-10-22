from __future__ import annotations
from pathlib import Path
from datetime import datetime
import os
import time

LOG_PATH = os.environ.get("ANALYTICS_LOG_PATH", "../data/events.log")
POLL_SECONDS = float(os.environ.get("POLL_SECONDS", "30")
                     )  # run indefinitely every 30 seconds
STATE_IN_FLIGHT = "IN_FLIGHT"


def parse_iso_exact(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def load_events(path: str):
    events = []
    p = Path(path)
    if not p.exists():
        return events
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(",")
            if len(parts) != 4:
                continue
            ts_s, drone_id, old_state, new_state = parts
            ts = parse_iso_exact(ts_s)
            events.append((ts, drone_id, old_state, new_state))
    events.sort(key=lambda x: x[0])
    return events


def compute_in_flight_stats(events):
    last_state = {}
    last_ts = {}
    total_in_flight_seconds = 0.0
    in_flight_segments = 0

    if not events:
        return {
            "num_drones": 0,
            "segments": 0,
            "total_seconds": 0.0,
            "avg_seconds": 0.0,
            "per_drone": {},
            "last_ts_global": None,
        }

    last_ts_global = events[-1][0]
    per_drone = {}

    for ts, drone_id, old_state, new_state in events:
        if drone_id not in last_state:
            last_state[drone_id] = old_state
            last_ts[drone_id] = ts
            per_drone.setdefault(
                drone_id, {"segments": 0, "total_seconds": 0.0, "current_state": old_state})

        prev_state = last_state[drone_id]
        prev_start = last_ts[drone_id]

        if prev_state == STATE_IN_FLIGHT and ts > prev_start:
            seg = (ts - prev_start).total_seconds()
            total_in_flight_seconds += seg
            in_flight_segments += 1
            pd = per_drone[drone_id]
            pd["segments"] += 1
            pd["total_seconds"] += seg

        last_state[drone_id] = new_state
        last_ts[drone_id] = ts
        per_drone[drone_id]["current_state"] = new_state

    for drone_id, st in last_state.items():
        if st == STATE_IN_FLIGHT:
            seg = (last_ts_global - last_ts[drone_id]).total_seconds()
            if seg > 0:
                total_in_flight_seconds += seg
                in_flight_segments += 1
                pd = per_drone[drone_id]
                pd["segments"] += 1
                pd["total_seconds"] += seg

    avg_seconds = (total_in_flight_seconds /
                   in_flight_segments) if in_flight_segments else 0.0

    return {
        "num_drones": len(per_drone),
        "segments": in_flight_segments,
        "total_seconds": total_in_flight_seconds,
        "avg_seconds": avg_seconds,
        "per_drone": per_drone,
        "last_ts_global": last_ts_global,
    }


def hhmmss(seconds: float) -> str:
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def print_report(stats):
    print("=== In Flight summary ===")
    print(f"Drones seen: {stats['num_drones']}")
    print(f"In Flight segments: {stats['segments']}")
    print(f"Total In Flight time: {hhmmss(stats['total_seconds'])}")
    print(f"Average In Flight segment: {hhmmss(stats['avg_seconds'])}")
    if stats["last_ts_global"]:
        print(f"Up to: {stats['last_ts_global'].isoformat()}")
    print("Per-drone breakdown:")
    for drone_id, d in stats["per_drone"].items():
        print(
            f"  {drone_id}: {hhmmss(d['total_seconds'])} across {d['segments']} segment(s)")


def run_once():
    events = load_events(LOG_PATH)
    print_report(compute_in_flight_stats(events))


def main():
    if POLL_SECONDS <= 0:
        run_once()
        return
    print(f"Analytics watching {LOG_PATH} every {POLL_SECONDS:.0f}s")
    last_size = -1
    while True:
        try:
            size = Path(LOG_PATH).stat().st_size if Path(
                LOG_PATH).exists() else -1
            if size != last_size:
                run_once()
                last_size = size
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
