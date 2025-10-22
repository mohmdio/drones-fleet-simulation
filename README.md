# Drones Fleet Simulation

## Overview
This project is simulation and analytics environment for managing drones fleet in real time.  
It provides a **Python backend** that simulates multiple drones and broadcasts live telemetry data over WebSockets, and a **Vue.js frontend** that visualises fleet status and activity through a responsive dashboard. In addtion to analytics component with **Streamlit** dashboard.

The setup is fully containerised with **Docker Compose**, ensuring a consistent development and runtime environment.

---
## Getting Started

### Prerequisites
- [Docker](https://docs.docker.com/get-docker/)
---

## Running the Project

1. **Clone the repository**

   ```bash
   git clone https://github.com/mohmdio/drones-fleet-simulation.git
   cd drones-fleet-simulation
   ```

2. **Run the services**

   ```bash
   docker compose up
   ```

   This will:

   * Build and start the **backend** on port **8888**
   * Build and start the **frontend** on port **8080**
   * Build and start the **analytics** dashboard on port **8501** (It's also accessible from the vue app)

3. **Access the app**

   * Frontend: [http://localhost:8080](http://localhost:8080)
   * Backend: WebSocket available at `ws://localhost:8888`
   * Analytics Dashboard: [http://localhost:8501/](http://localhost:8501/)

---

## Environment Variables

The backend uses an `.env` file for configuration (see `backend/.env`):

```bash
HOST=0.0.0.0
PORT=8888
EVENTS_LOG_DIR=../data
EVENTS_LOG_FILE=events.log
```

The frontend uses an `.env` file for configuration (see `frontend/.env`):

```bash
VITE_WEBSOCKET_URL=ws://localhost:8888
VITE_DASHBOARD_URL=http://localhost:8501
```

---

## License

This project is licensed under the **MIT License**.
See the [LICENSE](./LICENSE) file for full details.
