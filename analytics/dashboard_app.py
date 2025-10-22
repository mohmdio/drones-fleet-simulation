from __future__ import annotations
import os
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

LOG_PATH = os.environ.get("ANALYTICS_LOG_PATH", "../backend/logs/events.log")
STATE_IN_FLIGHT = "IN_FLIGHT"


def load_df(path: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        return pd.DataFrame(columns=["ts", "drone_id", "old_state", "new_state", "ts_dt"])
    rows = []
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(",")
            if len(parts) != 4:
                continue
            rows.append(parts)
    df = pd.DataFrame(
        rows, columns=["ts", "drone_id", "old_state", "new_state"])
    df["ts_dt"] = df["ts"].map(datetime.fromisoformat)
    df = df.sort_values("ts_dt")
    return df


def _bare_stop(msg: str):
    try:
        st.info(msg)
        st.stop()
    except Exception:
        print(msg)
        raise SystemExit(0)


st.title("In-Flight analytics")
df = load_df(LOG_PATH)
st.caption(f"Loaded {len(df)} events from {LOG_PATH}")

if df.empty:
    _bare_stop("No events yet.")

durations = []
last_state = {}
last_ts = {}

for row in df.itertuples():
    ts = row.ts_dt
    drone = row.drone_id
    old_s, new_s = row.old_state, row.new_state

    if drone not in last_state:
        last_state[drone] = old_s
        last_ts[drone] = ts

    if last_state[drone] == STATE_IN_FLIGHT:
        durations.append({"drone_id": drone, "seconds": (
            ts - last_ts[drone]).total_seconds()})

    last_state[drone] = new_s
    last_ts[drone] = ts

last_ts_global = df["ts_dt"].iloc[-1]
for drone, st_name in last_state.items():
    if st_name == STATE_IN_FLIGHT:
        durations.append({"drone_id": drone, "seconds": (
            last_ts_global - last_ts[drone]).total_seconds()})

dur = pd.DataFrame(durations)
if dur.empty:
    _bare_stop("No In-Flight time observed yet.")

agg = dur.groupby("drone_id", as_index=False)[
    "seconds"].sum().sort_values("seconds", ascending=False)
agg["minutes"] = agg["seconds"] / 60.0

st.subheader("Total In-Flight time per drone (minutes)")
st.dataframe(agg[["drone_id", "minutes"]].round(2), use_container_width=True)
st.bar_chart(agg.set_index("drone_id")["minutes"])
