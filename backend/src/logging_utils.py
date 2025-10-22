from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import os

LOG_DIR = os.environ.get("EVENTS_LOG_DIR", "../../data/")
LOG_FILE = os.environ.get("EVENTS_LOG_FILE", "events.log")

def log_state_change(drone_id: str, old_state: str, new_state: str) -> None:
    Path(LOG_DIR).mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    line = f"{ts},{drone_id},{old_state},{new_state}\n"
    
    with open(Path(LOG_DIR) / LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line)
