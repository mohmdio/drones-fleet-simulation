<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue";

const env = import.meta.env;
const WEBSOCKET_URL = env.VITE_WEBSOCKET_URL || `ws://${location.hostname}:8888`;
const DASHBOARD_URL = env.VITE_DASHBOARD_URL || `http://${location.hostname}:8501`;

const connected = ref(false);
const fleet = ref([]);
const lastTimestamp = ref(null);
let websocket;

function connectWebSocket() {
  websocket = new WebSocket(WEBSOCKET_URL);
  websocket.onopen = () => {
    connected.value = true;
  };
  websocket.onclose = () => {
    connected.value = false;
    setTimeout(connectWebSocket, 1500);
  };
  websocket.onmessage = (e) => {
    const data = JSON.parse(e.data);
    if (data.fleet) {
      fleet.value = data.fleet;
      lastTimestamp.value = new Date((data.timestamp ?? data.ts) * 1000);
    }
  };
}

function batteryIcon(percentage) {
  if (percentage >= 95) return "mdi-battery";
  if (percentage >= 85) return "mdi-battery-90";
  if (percentage >= 75) return "mdi-battery-80";
  if (percentage >= 65) return "mdi-battery-70";
  if (percentage >= 55) return "mdi-battery-60";
  if (percentage >= 45) return "mdi-battery-50";
  if (percentage >= 35) return "mdi-battery-40";
  if (percentage >= 25) return "mdi-battery-30";
  if (percentage >= 15) return "mdi-battery-20";
  return "mdi-battery-alert";
}

function stateColour(state) {
  switch (state) {
    case "IN_FLIGHT":
      return "blue";
    case "TAKING_OFF":
      return "indigo";
    case "RETURNING":
      return "orange";
    case "LANDING":
      return "purple";
    default:
      return "grey";
  }
}

onMounted(connectWebSocket);
onBeforeUnmount(() => {
  try {
    websocket && websocket.close();
  } catch (_) {}
});
</script>

<template>
  <v-app>
    <v-app-bar elevation="2" density="comfortable">
      <v-spacer />
      <v-chip :color="connected ? 'green' : 'red'" size="small" label class="mr-2">
        {{ connected ? "Connected" : "Disconnected" }}
      </v-chip>
      <span class="text-caption mr-4">
        {{ lastTimestamp ? lastTimestamp.toLocaleTimeString() : "—" }}
      </span>
      <v-btn
        :href="DASHBOARD_URL"
        target="_blank"
        rel="noopener"
        variant="elevated"
        color="primary"
        prepend-icon="mdi-chart-bar"
        class="ml-2"
      >
        Log Dashboard
      </v-btn>
    </v-app-bar>

    <v-main>
      <v-container class="py-6" fluid>
        <v-row dense justify="center" align="start">
          <v-col
            v-for="d in fleet"
            :key="d.drone_id"
            cols="12"
            sm="6"
            md="4"
            lg="2"
            class="d-flex justify-center"
          >
            <v-card
              :elevation="3"
              class="drone-card h-100 pa-4"
              :class="d.low_battery_warning ? 'border-warning' : 'border-normal'"
            >
              <div class="text-center mb-2">
                <v-icon size="42">mdi-drone</v-icon>
              </div>

              <div class="d-flex align-center justify-space-between mb-3">
                <div class="text-subtitle-1 font-weight-bold">{{ d.drone_id }}</div>
                <v-chip
                  :color="stateColour(d.state)"
                  text-color="white"
                  size="small"
                  label
                >
                  {{ d.state.replace("_", " ") }}
                </v-chip>
              </div>

              <v-divider class="mb-3" />

              <div class="d-flex align-center mb-3">
                <v-icon :icon="batteryIcon(d.battery_pct)" class="mr-2" />
                <div class="font-weight-medium">{{ d.battery_pct }}%</div>
                <v-spacer />
                <div v-if="d.low_battery_warning" class="text-warning text-caption">
                  Low battery
                </div>
              </div>

              <v-progress-linear
                :model-value="d.battery_pct"
                height="6"
                rounded
                class="mb-3"
              />

              <div class="text-body-2 flex-1">
                <div class="d-flex justify-space-between mb-1">
                  <span class="text-medium-emphasis">Altitude</span>
                  <span>{{ d.altitude_m }} m</span>
                </div>
                <div class="d-flex justify-space-between mb-1">
                  <span class="text-medium-emphasis">Rate of climb</span>
                  <span>{{ d.rate_of_climb_mps }} m/s</span>
                </div>
              </div>
            </v-card>
          </v-col>
        </v-row>

        <v-row v-if="!fleet.length" align="center" justify="center" class="mt-10">
          <v-col cols="12" class="text-center text-medium-emphasis">
            Waiting for data…
          </v-col>
        </v-row>
      </v-container>
    </v-main>
  </v-app>
</template>

<style>
.drone-card {
  max-width: 360px;
  width: 100%;
  height: 280px;
  display: flex;
  flex-direction: column;
}

.border-warning {
  border-left: 6px solid #ffb300;
}

.border-normal {
  border-left: 6px solid rgba(0, 0, 0, 0.12);
}

.flex-1 {
  flex: 1 1 auto;
}
</style>
