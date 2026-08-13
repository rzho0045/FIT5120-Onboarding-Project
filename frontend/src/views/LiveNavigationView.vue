<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'
import AppHeader from '../components/common/AppHeader.vue'
import FeedbackToast from '../components/common/FeedbackToast.vue'
import SensoryRouteMap from '../components/map/SensoryRouteMap.vue'
import { useNavigationStore } from '../stores/navigation'
import { useRoutesStore } from '../stores/routes'
import { useJourneyStore } from '../stores/journey'
import { useMockApi } from '../services/apiClient'

// -----------------------------------------------------------------------------
// Mock navigation session
// -----------------------------------------------------------------------------
const router = useRouter()
const navigationStore = useNavigationStore()
const routesStore = useRoutesStore()
const journeyStore = useJourneyStore()
const { session: navigation, updatedAtLabel: conditionsUpdatedAt } = storeToRefs(navigationStore)
const showCrowdAlert = ref(false)
const showEndDialog = ref(false)
const showOverview = ref(false)
const zoomLevel = ref(1)
const feedback = ref('')
let refreshTimer
let geolocationWatchId

const mapTransform = computed(() => ({ transform: `scale(${zoomLevel.value})` }))
const activeMapRoutes = computed(() => {
  const selected = routesStore.items.find((route) => route.id === navigation.value?.selectedRouteId)
  return selected ? [selected] : []
})
const activeRoute = computed(() =>
  routesStore.items.find((route) => route.id === navigation.value?.selectedRouteId),
)
const completedDistance = computed(() => {
  const total = activeRoute.value?.distanceMetres || 0
  const remaining = navigation.value?.remainingDistanceMetres || total
  return `${Math.max(0, total - remaining)} m`
})

// -----------------------------------------------------------------------------
// Navigation controls
// -----------------------------------------------------------------------------
async function refreshConditions() {
  await navigationStore.refreshConditions()
  feedback.value = navigationStore.error || 'Live pedestrian conditions refreshed.'
}

function startLiveUpdates() {
  refreshTimer = window.setInterval(() => navigationStore.refreshConditions(), 30000)
  if (useMockApi || !navigator.geolocation) return
  geolocationWatchId = navigator.geolocation.watchPosition(
    ({ coords, timestamp }) => navigationStore.updateCurrentLocation({
      latitude: coords.latitude,
      longitude: coords.longitude,
      accuracyMetres: Math.max(coords.accuracy, 1),
      recordedAt: new Date(timestamp).toISOString(),
    }),
    () => { navigationStore.error = 'Live location permission is unavailable.' },
    { enableHighAccuracy: true, maximumAge: 15000, timeout: 10000 },
  )
}

onMounted(startLiveUpdates)
onBeforeUnmount(() => {
  window.clearInterval(refreshTimer)
  if (geolocationWatchId !== undefined) navigator.geolocation.clearWatch(geolocationWatchId)
})

watch(() => navigation.value?.crowdLevel, (level, previous) => {
  if (level === 'High' && previous && previous !== 'High') showCrowdAlert.value = true
})

// Limit mock zooming to a useful visual range so the route remains visible.
function changeZoom(amount) {
  zoomLevel.value = Math.min(1.3, Math.max(1, zoomLevel.value + amount))
}

async function simulateCrowdIncrease() {
  await navigationStore.simulateHighCrowd()
  showCrowdAlert.value = true
}

async function stayOnCurrentRoute() {
  await navigationStore.keepCurrent()
  showCrowdAlert.value = false
  feedback.value = 'Continuing on the current route.'
}

async function requestAlternativeRoute() {
  await navigationStore.loadAlternatives()
  showCrowdAlert.value = false
  router.push('/alternative-route')
}

async function endNavigation() {
  await navigationStore.end()
  showEndDialog.value = false
  router.push('/routes')
}
</script>

<template>
  <main class="navigation-page">
    <!-- Shared header switches to the filled navigation marker for active trips. -->
    <AppHeader title="Live Navigation" :subtitle="activeRoute?.name || 'Active walking route'" navigation-icon>
      <template #action>
        <button class="end-header-button" type="button" @click="showEndDialog = true">
          <span aria-hidden="true">×</span> End Navigation
        </button>
      </template>
    </AppHeader>

    <div v-if="navigation" class="navigation-flow">
      <div class="navigation-layout">
        <div class="navigation-content">
      <!-- Current instruction is deliberately first in the vertical walking flow. -->
      <section class="instruction-card" aria-labelledby="instruction-title">
        <span class="turn-icon" aria-hidden="true">↗</span>
        <div>
          <span class="live-label"><i aria-hidden="true"></i> Navigation active</span>
          <h1 id="instruction-title">{{ navigation.instruction }}</h1>
          <p>{{ navigation.nextInstruction }}</p>
          <div class="journey-progress">
            <span>◷ {{ navigation.remainingMinutes }} min remaining</span>
            <span>·</span>
            <span>{{ navigation.remainingDistance }}</span>
          </div>
        </div>
      </section>

      <section v-if="false" class="live-map" aria-label="Legacy live route map">
        <div class="live-map-content" :style="mapTransform">
          <div class="navigation-grid" aria-hidden="true"></div>
          <span class="nav-street queen">QUEEN ST</span>
          <span class="nav-street lonsdale">LONSDALE ST</span>
          <span class="nav-street swanston">SWANSTON ST</span>
          <span class="nav-street collins">LITTLE COLLINS ST</span>
          <svg viewBox="0 0 820 430" role="img" aria-label="Current low sensory route">
            <path class="live-route-halo" d="M100 355 C205 315 220 250 315 235 S435 280 520 205 S650 125 730 75" />
            <path class="live-route-line" d="M100 355 C205 315 220 250 315 235 S435 280 520 205 S650 125 730 75" />
            <path class="crowded-segment" d="M590 150 C635 115 680 95 730 75" />
            <path class="direction-arrow" d="M485 222 l38 -15 -17 35 z" />
          </svg>
          <span class="user-marker" aria-label="Your current location">●</span>
        </div>

        <span v-if="navigation.crowdLevel === 'High'" class="map-warning">! Crowd level increasing</span>
        <div class="zoom-controls" aria-label="Map zoom controls">
          <button type="button" aria-label="Zoom in" @click="changeZoom(0.1)">+</button>
          <button type="button" aria-label="Zoom out" @click="changeZoom(-0.1)">−</button>
        </div>
      </section>

      <!-- Conditions are displayed after the map to preserve the requested flow. -->
      <section class="conditions-card" aria-labelledby="conditions-title">
        <div class="conditions-heading">
          <div><span class="step-label">Current conditions</span><h2 id="conditions-title">{{ navigation.currentStreet }}</h2></div>
          <span>{{ conditionsUpdatedAt }}</span>
        </div>
        <div class="condition-summary" :class="{ warning: navigation.sensoryLoad === 'High' }">
          <span class="condition-icon" aria-hidden="true">{{ navigation.sensoryLoad === 'Low' ? '✓' : '!' }}</span>
          <div><strong>{{ navigation.sensoryLoad }} Sensory Load</strong><small>Crowd level: {{ navigation.crowdLevel }}</small></div>
          <span class="preference-match">{{ navigation.sensoryLoad === 'Low' ? 'Matches your preference' : 'Above your preference' }}</span>
        </div>
        <div class="condition-actions">
          <button type="button" @click="refreshConditions">↻ Refresh Conditions</button>
          <!-- This control demonstrates the backend-triggered crowd warning state. -->
          <button class="simulate-button" type="button" @click="simulateCrowdIncrease">Simulate Crowd Increase</button>
        </div>
      </section>

      <!-- Secondary navigation actions stay at the end of the page flow. -->
      <section class="navigation-actions" aria-label="Navigation actions">
        <button class="overview-button" type="button" @click="showOverview = !showOverview">
          {{ showOverview ? 'Hide Route Overview' : 'View Route Overview' }}
        </button>
        <button class="end-page-button" type="button" @click="showEndDialog = true">End Navigation</button>
      </section>

      <section v-if="showOverview" class="overview-card" aria-labelledby="overview-title">
        <span class="eyebrow">Route overview</span>
        <h2 id="overview-title">{{ activeRoute?.name }} to {{ journeyStore.destination }}</h2>
        <dl>
          <div><dt>Completed</dt><dd>{{ completedDistance }}</dd></div>
          <div><dt>Remaining</dt><dd>{{ navigation.remainingDistance }}</dd></div>
          <div><dt>Estimated arrival</dt><dd>{{ navigation.remainingMinutes }} minutes</dd></div>
        </dl>
      </section>

      <FeedbackToast :message="feedback" />
        </div>

        <aside class="navigation-map" aria-label="Live navigation map">
          <SensoryRouteMap mode="navigation" :routes="activeMapRoutes" :selected-route-id="navigation.selectedRouteId" />
        </aside>
      </div>
    </div>

    <!-- Crowd alerts require confirmation and never change the route automatically. -->
    <div v-if="navigation && showCrowdAlert" class="navigation-overlay">
      <section class="crowd-dialog" role="dialog" aria-modal="true" aria-labelledby="crowd-alert-title">
        <span class="alert-icon" aria-hidden="true">!</span>
        <span class="notice-label">Live route alert</span>
        <h2 id="crowd-alert-title">Crowd level above your preference</h2>
        <p>Crowd density ahead on Swanston Street has exceeded your saved preference.</p>
        <div class="crowd-comparison">
          <span>Current level<strong>High</strong></span>
          <span>Your preference<strong>Low</strong></span>
        </div>
        <small>Your route will not change automatically. Choose how you want to continue.</small>
        <div class="dialog-actions">
          <button type="button" @click="requestAlternativeRoute">View Alternative Route</button>
          <button type="button" @click="stayOnCurrentRoute">Stay on Current Route</button>
        </div>
      </section>
    </div>

    <!-- Ending navigation is destructive to the session, so it needs confirmation. -->
    <div v-if="navigation && showEndDialog" class="navigation-overlay" @click.self="showEndDialog = false">
      <section class="end-dialog" role="dialog" aria-modal="true" aria-labelledby="end-title">
        <span class="eyebrow">End journey</span>
        <h2 id="end-title">End live navigation?</h2>
        <p>Your current navigation progress will be cleared.</p>
        <div class="dialog-actions">
          <button type="button" @click="endNavigation">End Navigation</button>
          <button type="button" @click="showEndDialog = false">Keep Navigating</button>
        </div>
      </section>
    </div>
  </main>
</template>

<style scoped>
/* -------------------------------------------------------------------------- */
/* Navigation page shell and header                                           */
/* -------------------------------------------------------------------------- */
.navigation-page { min-height: 100vh; background: radial-gradient(circle at 8% 8%, rgba(151,200,192,.27), transparent 26rem), #f5f8f7; }
.navigation-flow { width: 100%; margin-inline: auto; padding: 32px clamp(24px, 3vw, 56px) 56px; }
.navigation-layout { display: grid; grid-template-columns: minmax(360px, 36%) minmax(0, 64%); gap: clamp(22px, 3vw, 48px); align-items: start; }
.navigation-content { min-width: 0; }
.navigation-map { position: sticky; top: 100px; min-width: 0; }
.navigation-map :deep(.sensory-map) { height: calc(100vh - 132px); min-height: 620px; margin: 0; border-radius: 24px; }
.navigation-brand { color: white; background: var(--green); }
.end-header-button { min-height: 40px; display: inline-flex; align-items: center; gap: 7px; padding: 0 13px; border: 1px solid var(--line); border-radius: 12px; color: #45645f; background: #f9fbfa; font-size: 11px; font-weight: 700; }
.end-header-button span { font-size: 18px; font-weight: 400; }

/* -------------------------------------------------------------------------- */
/* Primary walking instruction                                                */
/* -------------------------------------------------------------------------- */
.instruction-card { display: flex; align-items: flex-start; gap: 22px; padding: 30px; border: 1px solid var(--line); border-radius: 24px; background: white; box-shadow: 0 12px 35px rgba(35,67,63,.07); }
.turn-icon { width: 58px; height: 58px; flex: none; display: grid; place-items: center; border-radius: 17px; color: var(--green); background: var(--green-soft); font-size: 29px; font-weight: 600; }
.live-label { display: inline-flex; align-items: center; gap: 6px; color: var(--green); font-size: 9px; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; }
.live-label i { width: 7px; height: 7px; border-radius: 50%; background: #4d9b68; box-shadow: 0 0 0 4px #e3f2e7; }
.instruction-card h1 { margin: 10px 0 0; font-family: 'Manrope', sans-serif; font-size: clamp(25px, 5vw, 36px); line-height: 1.15; letter-spacing: -.035em; }
.instruction-card p { margin: 8px 0 0; color: var(--muted); font-size: 13px; }
.journey-progress { display: flex; align-items: center; gap: 9px; margin-top: 18px; color: #52716d; font-size: 11px; font-weight: 700; }
.journey-progress span:nth-child(2) { color: #a5b5b2; }

/* -------------------------------------------------------------------------- */
/* Live map and temporary route geometry                                      */
/* -------------------------------------------------------------------------- */
.live-map { position: relative; height: 470px; margin-top: 18px; overflow: hidden; border: 1px solid #cfdfdb; border-radius: 24px; background: #dce9e5; box-shadow: 0 12px 35px rgba(35,67,63,.08); }
.live-map-content { position: absolute; inset: 0; transform-origin: center; transition: transform 180ms ease; }
.navigation-grid { position: absolute; inset: 0; opacity: .7; background-image: linear-gradient(32deg, transparent 46%, white 46%, white 49%, transparent 49%), linear-gradient(90deg, transparent 47%, white 47%, white 50%, transparent 50%), linear-gradient(-22deg, transparent 47%, white 47%, white 50%, transparent 50%); background-size: 190px 145px, 145px 175px, 220px 165px; }
.live-map svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.live-map path { fill: none; stroke-linecap: round; stroke-linejoin: round; }
.live-route-halo { stroke: white; stroke-width: 25; }
.live-route-line { stroke: #287d78; stroke-width: 13; }
.crowded-segment { stroke: #e59a56; stroke-width: 15; }
.direction-arrow { fill: #287d78 !important; stroke: none; }
.nav-street { position: absolute; z-index: 1; color: #668680; font-size: 9px; font-weight: 700; letter-spacing: .12em; }
.queen { left: 15%; top: 26%; transform: rotate(-55deg); }
.lonsdale { left: 47%; top: 16%; transform: rotate(31deg); }
.swanston { right: 11%; top: 48%; transform: rotate(-80deg); }
.collins { left: 35%; bottom: 14%; }
.user-marker { position: absolute; left: 10%; bottom: 12%; width: 50px; height: 50px; display: grid; place-items: center; border: 5px solid white; border-radius: 50%; color: white; background: var(--green); box-shadow: 0 5px 14px rgba(35,67,63,.18); font-size: 18px; }
.map-warning { position: absolute; top: 18px; right: 18px; z-index: 2; padding: 8px 11px; border: 1px solid #efc28d; border-radius: 11px; color: #9a531d; background: #fffaf5; font-size: 9px; font-weight: 700; }
.zoom-controls { position: absolute; right: 18px; bottom: 18px; z-index: 2; display: flex; flex-direction: column; gap: 7px; }
.zoom-controls button { width: 38px; height: 38px; border: 0; border-radius: 11px; color: var(--green); background: white; box-shadow: 0 4px 12px rgba(35,67,63,.12); font-size: 20px; }

/* -------------------------------------------------------------------------- */
/* Live conditions and demonstration controls                                 */
/* -------------------------------------------------------------------------- */
.conditions-card, .overview-card { margin-top: 18px; padding: 26px; border: 1px solid var(--line); border-radius: 22px; background: white; box-shadow: 0 8px 28px rgba(35,67,63,.06); }
.conditions-heading { display: flex; align-items: start; justify-content: space-between; gap: 18px; }
.step-label { color: var(--green); font-size: 9px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
.conditions-heading h2 { margin: 5px 0 0; font-family: 'Manrope', sans-serif; font-size: 18px; }
.conditions-heading > span { padding: 5px 8px; border-radius: 999px; color: #417d58; background: #e9f5ed; font-size: 8px; font-weight: 700; }
.condition-summary { display: flex; align-items: center; gap: 12px; margin-top: 19px; padding: 15px; border-radius: 14px; color: #356e4c; background: #eff8f2; }
.condition-summary.warning { color: #9a531d; background: #fff5eb; }
.condition-icon { width: 38px; height: 38px; flex: none; display: grid; place-items: center; border-radius: 50%; background: rgba(255,255,255,.7); font-weight: 700; }
.condition-summary strong, .condition-summary small { display: block; }
.condition-summary strong { font-size: 12px; }
.condition-summary small { margin-top: 3px; font-size: 9px; }
.preference-match { margin-left: auto; font-size: 9px; font-weight: 700; }
.condition-actions { display: flex; justify-content: flex-end; gap: 9px; margin-top: 14px; }
.condition-actions button { padding: 7px 0; border: 0; color: var(--green); background: transparent; font-size: 10px; font-weight: 700; }
.condition-actions .simulate-button { padding: 8px 11px; border: 1px solid #edc6aa; border-radius: 9px; color: #a65c2c; background: #fff8f2; }

/* -------------------------------------------------------------------------- */
/* Overview, page actions and feedback                                        */
/* -------------------------------------------------------------------------- */
.navigation-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 18px; }
.navigation-actions button { min-height: 50px; border-radius: 13px; font-size: 11px; font-weight: 700; }
.overview-button { border: 0; color: white; background: var(--green); box-shadow: 0 5px 13px rgba(40,125,120,.18); }
.end-page-button { border: 1px solid #b9ccca; color: #45645f; background: white; }
.overview-card h2 { margin: 14px 0 0; font-family: 'Manrope', sans-serif; font-size: 18px; }
.overview-card dl { display: grid; grid-template-columns: repeat(3, 1fr); gap: 9px; margin: 18px 0 0; }
.overview-card dl div { padding: 13px; border-radius: 12px; background: #f3f8f6; }
.overview-card dt { color: var(--muted); font-size: 9px; }
.overview-card dd { margin: 4px 0 0; color: var(--ink); font-size: 12px; font-weight: 700; }
.navigation-feedback { position: fixed; left: 50%; bottom: 24px; z-index: 20; margin: 0; padding: 10px 16px; border-radius: 999px; transform: translateX(-50%); color: white; background: #223c39; box-shadow: 0 8px 24px rgba(24,58,56,.2); font-size: 10px; font-weight: 700; white-space: nowrap; }

/* -------------------------------------------------------------------------- */
/* Crowd warning and end-navigation dialogs                                   */
/* -------------------------------------------------------------------------- */
.navigation-overlay { position: fixed; inset: 0; z-index: 30; display: grid; place-items: center; padding: 20px; background: rgba(23,58,56,.35); }
.crowd-dialog, .end-dialog { width: min(100%, 540px); padding: 30px; border-radius: 24px; background: white; box-shadow: 0 24px 60px rgba(23,58,56,.22); }
.alert-icon { width: 46px; height: 46px; display: grid; place-items: center; border-radius: 15px; color: #b75d25; background: #fff0e2; font-size: 19px; font-weight: 700; }
.notice-label { display: inline-flex; margin-top: 14px; color: #b45e2c; font-size: 9px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
.crowd-dialog h2, .end-dialog h2 { margin: 8px 0 0; font-family: 'Manrope', sans-serif; font-size: 22px; }
.crowd-dialog > p, .end-dialog > p { margin: 8px 0 0; color: var(--muted); font-size: 12px; line-height: 1.55; }
.crowd-comparison { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 18px; padding: 13px; border-radius: 13px; background: #fff8f2; }
.crowd-comparison span { color: #7a6454; font-size: 9px; }
.crowd-comparison strong { display: block; margin-top: 4px; color: #a85620; font-size: 12px; }
.crowd-comparison span:last-child strong { color: var(--green); }
.crowd-dialog > small { display: block; margin-top: 14px; color: #6c7d79; font-size: 9px; line-height: 1.5; }
.dialog-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 20px; }
.dialog-actions button { min-height: 44px; border-radius: 12px; font-size: 10px; font-weight: 700; }
.dialog-actions button:first-child { border: 0; color: white; background: var(--green); }
.dialog-actions button:last-child { border: 1px solid #b9ccca; color: #45645f; background: white; }

/* Keep all navigation content in one readable column on small screens. */
@media (max-width: 680px) {
  .navigation-flow { width: 100%; padding: 32px 14px 60px; }
  .end-header-button { width: 40px; justify-content: center; padding: 0; font-size: 0; }
  .end-header-button span { font-size: 20px; }
  .instruction-card { gap: 14px; padding: 21px; }
  .turn-icon { width: 45px; height: 45px; border-radius: 14px; font-size: 23px; }
  .instruction-card h1 { font-size: 24px; }
  .live-map { height: 340px; border-radius: 20px; }
  .condition-summary { align-items: flex-start; flex-wrap: wrap; }
  .preference-match { width: 100%; margin-left: 50px; }
  .condition-actions { align-items: stretch; flex-direction: column; }
  .condition-actions button { min-height: 38px; }
  .overview-card dl { grid-template-columns: 1fr; }
  .dialog-actions { grid-template-columns: 1fr; }
  .navigation-feedback { width: calc(100% - 32px); text-align: center; white-space: normal; }
}

@media (max-width: 1100px) {
  .navigation-layout { grid-template-columns: 1fr; }
  .navigation-map { position: static; grid-row: 1; }
  .navigation-map :deep(.sensory-map) { height: 480px; min-height: 0; }
}

@media (max-width: 680px) {
  .navigation-map :deep(.sensory-map) { height: 330px; }
}
</style>
