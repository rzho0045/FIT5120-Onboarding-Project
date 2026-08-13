<script setup>
import { computed, onMounted, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'
import AppHeader from '../components/common/AppHeader.vue'
import FeedbackToast from '../components/common/FeedbackToast.vue'
import SensoryRouteMap from '../components/map/SensoryRouteMap.vue'
import { useJourneyStore } from '../stores/journey'
import { useNavigationStore } from '../stores/navigation'
import { useRoutesStore } from '../stores/routes'

// -----------------------------------------------------------------------------
// Mock route data
// -----------------------------------------------------------------------------
const router = useRouter()
const journeyStore = useJourneyStore()
const routesStore = useRoutesStore()
const navigationStore = useNavigationStore()
const { items: routes, selectedRouteId, updatedAtLabel: lastUpdated } = storeToRefs(routesStore)
const activeState = ref('routes')
const detailRouteId = ref('')
const feedback = ref('')

// storeToRefs returns a Ref, so script-side array operations use routes.value.
const detailRoute = computed(() =>
  routes.value.find((route) => route.id === detailRouteId.value),
)

// -----------------------------------------------------------------------------
// User actions
// -----------------------------------------------------------------------------
// Mark a route as selected while keeping navigation to page three unavailable
// until the Live Navigation view is explicitly approved and implemented.
function selectRoute(route) {
  routesStore.selectRoute(route.id)
  feedback.value = `${route.name} selected.`
}

function openDetails(route) {
  detailRouteId.value = route.id
}

function closeDetails() {
  detailRouteId.value = ''
}

async function refreshConditions() {
  await routesStore.refreshConditions()
  feedback.value = 'Pedestrian data refreshed.'
}

// Direct visits still receive mock route data through the service boundary.
onMounted(() => {
  if (!routes.value.length) routesStore.loadRoutes(journeyStore.routeRequest)
})

function chooseLowestExposure() {
  const lowestExposure = routes.value[1] || routes.value[0]
  if (lowestExposure) selectRoute(lowestExposure)
  activeState.value = 'routes'
}

// Initialise the shared session before Vue Router mounts the navigation view.
async function beginNavigation() {
  if (!selectedRouteId.value) {
    feedback.value = 'Select a route before starting navigation.'
    return
  }
  try {
    await navigationStore.begin(routesStore.journeyId, selectedRouteId.value)
    router.push('/navigation')
  } catch {
    feedback.value = navigationStore.error
  }
}
</script>

<template>
  <main class="results-page">
    <!-- Shared header keeps page-specific actions inside a named slot. -->
    <AppHeader>
      <template #action>
        <button class="refresh-button" type="button" @click="refreshConditions">
          <span aria-hidden="true">↻</span>{{ lastUpdated }}
        </button>
      </template>
    </AppHeader>

    <div class="results-flow">
      <div class="results-layout">
        <div class="results-content">
      <!-- Page heading establishes the journey and provides a clear back action. -->
      <section class="results-intro" aria-labelledby="results-title">
        <button class="back-button" type="button" @click="router.push('/plan')">
          <span aria-hidden="true">←</span> Back to planner
        </button>
        <span class="eyebrow">{{ routes.length }} {{ routes.length === 1 ? 'route' : 'routes' }} found</span>
        <h1 id="results-title">Choose the route that feels right.</h1>
        <p>{{ journeyStore.startingPoint }} <span aria-hidden="true">→</span> {{ journeyStore.destination }}</p>
      </section>

      <section v-if="false" class="route-map" aria-label="Legacy simplified map">
        <div class="map-grid" aria-hidden="true"></div>
        <div class="busy-area" aria-hidden="true"></div>
        <span class="busy-label"><span aria-hidden="true">!</span> High-density area</span>
        <span class="street street-one">ELIZABETH ST</span>
        <span class="street street-two">SWANSTON ST</span>
        <span class="street street-three">RUSSELL ST</span>

        <!-- SVG paths are temporary mock geometry and will later use API coordinates. -->
        <svg class="route-lines" viewBox="0 0 820 360" role="img" aria-label="Three route lines between the selected locations">
          <path class="route-halo" d="M80 300 C180 260 180 190 280 180 S440 215 520 140 S660 110 740 55" />
          <path class="route-calm" d="M80 300 C180 260 180 190 280 180 S440 215 520 140 S660 110 740 55" />
          <path class="route-balanced" d="M80 300 C190 315 245 260 330 240 S430 175 510 165 S650 115 740 55" />
          <path class="route-fast" d="M80 300 C155 240 270 270 320 175 S490 110 590 105 S680 75 740 55" />
          <circle cx="80" cy="300" r="10" class="map-point" />
          <circle cx="740" cy="55" r="10" class="map-point destination-point" />
        </svg>

        <div class="map-legend" aria-label="Map legend">
          <span><i class="legend-line calm"></i> Calmest</span>
          <span><i class="legend-line balanced"></i> Balanced</span>
          <span><i class="legend-line fast"></i> Fastest</span>
        </div>
      </section>

      <!-- Prototype state controls expose the two important backend edge cases. -->
      <nav class="state-switcher" aria-label="Route result states">
        <button :class="{ active: activeState === 'routes' }" type="button" @click="activeState = 'routes'">Available routes</button>
        <button :class="{ active: activeState === 'unavailable' }" type="button" @click="activeState = 'unavailable'">Data unavailable</button>
        <button :class="{ active: activeState === 'no-route' }" type="button" @click="activeState = 'no-route'">No low-crowd route</button>
      </nav>

      <!-- Normal state: stack every option vertically for easy comparison. -->
      <section v-if="activeState === 'routes'" class="route-section" aria-labelledby="route-options-heading">
        <div class="section-title-row">
          <div><h2 id="route-options-heading">Available routes</h2><p>Compare time, distance and sensory load.</p></div>
          <span>Live pedestrian data</span>
        </div>

        <div class="route-list">
          <article
            v-for="route in routes"
            :key="route.id"
            class="route-card"
            :class="{ recommended: route.recommended, selected: selectedRouteId === route.id, warning: route.sensoryLoad === 'High' }"
          >
            <div class="route-card-top">
              <div>
                <span v-if="route.recommended" class="recommended-badge">Recommended</span>
                <h3>{{ route.name }}</h3>
              </div>
              <strong>{{ route.duration }} min <span>·</span> {{ route.distance }}</strong>
            </div>
            <span class="load-badge" :class="route.sensoryLoad.toLowerCase()">
              <span aria-hidden="true">{{ route.sensoryLoad === 'Low' ? '✓' : '!' }}</span>
              {{ route.sensoryLoad }} Sensory Load
            </span>
            <div class="route-facts">
              <p><span aria-hidden="true">◎</span>{{ route.exposure }}</p>
              <p><span aria-hidden="true">⌖</span>{{ route.detail }}</p>
            </div>
            <p class="route-comparison">{{ route.comparison }}</p>
            <div class="route-actions">
              <button class="select-button" type="button" @click="selectRoute(route)">
                {{ selectedRouteId === route.id ? 'Route Selected' : 'Select Route' }}
              </button>
              <button v-if="route.recommended" class="secondary-button" type="button" @click="openDetails(route)">View Details</button>
            </div>
          </article>
        </div>
      </section>

      <!-- Edge state: the backend cannot confidently classify route conditions. -->
      <section v-else-if="activeState === 'unavailable'" class="empty-state" aria-labelledby="unavailable-title">
        <span class="empty-icon" aria-hidden="true">?</span>
        <span class="notice-badge">Sensory data unavailable</span>
        <h2 id="unavailable-title">We cannot classify this journey yet.</h2>
        <p>There is not enough recent pedestrian data to calculate a reliable sensory load for these routes.</p>
        <button class="select-button" type="button" @click="activeState = 'routes'">View Available Routes</button>
      </section>

      <!-- Edge state: all calculated routes exceed the saved crowd preference. -->
      <section v-else class="empty-state alert-state" aria-labelledby="no-route-title">
        <span class="empty-icon" aria-hidden="true">!</span>
        <span class="notice-badge">Route notice</span>
        <h2 id="no-route-title">No low-crowd route is available.</h2>
        <p>All available routes include crowded areas. The Balanced Route currently has the lowest available crowd exposure.</p>
        <div class="lowest-summary"><strong>Balanced Route</strong><span>20 min · 1.5 km · Moderate exposure</span></div>
        <button class="select-button" type="button" @click="chooseLowestExposure">Use Lowest-Exposure Route</button>
      </section>

      <FeedbackToast :message="feedback" />

      <!-- Continue to live navigation only after the user explicitly selects a route. -->
      <section v-if="selectedRouteId" class="navigation-cta" aria-labelledby="navigation-cta-title">
        <div>
          <span class="recommended-badge">Route selected</span>
          <h2 id="navigation-cta-title">Ready to begin walking?</h2>
          <p>Your selected route and sensory preferences will be used during navigation.</p>
        </div>
        <button class="start-navigation-link" type="button" @click="beginNavigation">Start Navigation <span aria-hidden="true">→</span></button>
      </section>
        </div>

        <aside class="results-map" aria-label="Route map">
          <SensoryRouteMap :routes="routes" :selected-route-id="selectedRouteId" />
        </aside>
      </div>
    </div>

    <!-- Route details use a modal so supporting information does not disrupt flow. -->
    <div v-if="detailRoute" class="modal-backdrop" @click.self="closeDetails">
      <section class="detail-modal" role="dialog" aria-modal="true" aria-labelledby="detail-title">
        <button class="modal-close" type="button" aria-label="Close route details" @click="closeDetails">×</button>
        <span class="eyebrow">Why this route?</span>
        <h2 id="detail-title">{{ detailRoute.name }} is recommended</h2>
        <ul>
          <li><span aria-hidden="true">✓</span>Avoids Swanston Street congestion</li>
          <li><span aria-hidden="true">✓</span>Uses lower-density pedestrian corridors</li>
          <li><span aria-hidden="true">✓</span>Matches your preferred crowd level</li>
        </ul>
        <p>Pedestrian data {{ lastUpdated.toLowerCase() }}</p>
        <button class="select-button" type="button" @click="selectRoute(detailRoute); closeDetails()">Select This Route</button>
      </section>
    </div>
  </main>
</template>

<style scoped>
/* -------------------------------------------------------------------------- */
/* Results page shell and header actions                                      */
/* -------------------------------------------------------------------------- */
.results-page { min-height: 100vh; background: radial-gradient(circle at 92% 6%, rgba(151, 200, 192, 0.26), transparent 27rem), #f5f8f7; }
.results-flow { width: 100%; margin-inline: auto; padding: 32px clamp(24px, 3vw, 56px) 56px; }
.results-layout { display: grid; grid-template-columns: minmax(360px, 36%) minmax(0, 64%); gap: clamp(22px, 3vw, 48px); align-items: start; }
.results-content { min-width: 0; }
.results-map { position: sticky; top: 100px; min-width: 0; }
.results-map :deep(.sensory-map) { height: calc(100vh - 132px); min-height: 620px; margin: 0; border-radius: 24px; }
.refresh-button, .back-button { display: inline-flex; align-items: center; gap: 7px; border: 0; color: var(--green); background: transparent; font-size: 12px; font-weight: 700; }
.refresh-button { padding: 10px 12px; border: 1px solid var(--line); border-radius: 12px; background: #f8fbfa; }

/* -------------------------------------------------------------------------- */
/* Journey heading                                                            */
/* -------------------------------------------------------------------------- */
.results-intro { text-align: left; }
.back-button { display: flex; margin: 0 auto 30px 0; padding: 6px 0; }
.results-intro h1 { max-width: 680px; margin: 18px 0 0; font-family: 'Manrope', sans-serif; font-size: clamp(34px, 4vw, 50px); line-height: 1.1; letter-spacing: -0.045em; }
.results-intro > p { margin: 15px 0 0; color: var(--muted); font-size: 14px; font-weight: 600; }
.results-intro > p span { margin: 0 8px; color: var(--green); }

/* -------------------------------------------------------------------------- */
/* Full-width mock route map                                                  */
/* -------------------------------------------------------------------------- */
.route-map { position: relative; height: 400px; margin-top: 38px; overflow: hidden; border: 1px solid #cfdfdb; border-radius: 24px; background: #dce9e5; box-shadow: 0 12px 35px rgba(35, 67, 63, 0.08); }
.map-grid { position: absolute; inset: 0; opacity: .72; background-image: linear-gradient(90deg, rgba(255,255,255,.86) 1px, transparent 1px), linear-gradient(rgba(255,255,255,.86) 1px, transparent 1px); background-size: 44px 44px; }
.busy-area { position: absolute; left: 48%; top: 7%; width: 15%; height: 56%; border-radius: 8px; transform: rotate(9deg); background: repeating-linear-gradient(-45deg, #f2b596 0, #f2b596 6px, #f9d6c5 6px, #f9d6c5 12px); opacity: .85; }
.busy-label { position: absolute; z-index: 2; left: 49%; top: 8%; padding: 6px 9px; border-radius: 999px; color: white; background: #b85d3a; font-size: 9px; font-weight: 700; text-transform: uppercase; }
.busy-label span { display: inline-grid; place-items: center; width: 14px; height: 14px; margin-right: 3px; border: 1px solid white; border-radius: 50%; }
.street { position: absolute; color: #718985; font-size: 9px; font-weight: 700; letter-spacing: .12em; }
.street-one { left: 16%; top: 20%; transform: rotate(-53deg); }
.street-two { left: 53%; top: 68%; transform: rotate(8deg); }
.street-three { right: 11%; top: 31%; transform: rotate(-60deg); }
.route-lines { position: absolute; inset: 0; width: 100%; height: 100%; }
.route-lines path { fill: none; stroke-linecap: round; stroke-linejoin: round; }
.route-halo { stroke: white; stroke-width: 17; opacity: .85; }
.route-calm { stroke: #287d78; stroke-width: 8; }
.route-balanced { stroke: #6b9893; stroke-width: 5; stroke-dasharray: 4 8; }
.route-fast { stroke: #d0724e; stroke-width: 5; stroke-dasharray: 10 8; }
.map-point { fill: white; stroke: #287d78; stroke-width: 5; }
.destination-point { fill: #287d78; }
.map-legend { position: absolute; left: 18px; bottom: 18px; display: flex; gap: 14px; padding: 10px 12px; border: 1px solid white; border-radius: 12px; color: #49615e; background: rgba(255,255,255,.94); box-shadow: 0 4px 15px rgba(35,67,63,.08); font-size: 9px; font-weight: 600; }
.map-legend span { display: flex; align-items: center; gap: 5px; }
.legend-line { width: 17px; border-top: 3px solid; }
.legend-line.calm { border-color: #287d78; }
.legend-line.balanced { border-color: #6b9893; border-style: dashed; }
.legend-line.fast { border-color: #d0724e; border-style: dashed; }

/* -------------------------------------------------------------------------- */
/* State switcher and section heading                                         */
/* -------------------------------------------------------------------------- */
.state-switcher { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-top: 18px; padding: 6px; border: 1px solid var(--line); border-radius: 15px; background: #eaf1ef; }
.state-switcher button { min-height: 40px; padding: 7px 10px; border: 0; border-radius: 10px; color: #617775; background: transparent; font-size: 10px; font-weight: 700; }
.state-switcher button.active { color: var(--green); background: white; box-shadow: 0 3px 10px rgba(35,67,63,.08); }
.route-section { margin-top: 34px; }
.section-title-row { display: flex; align-items: end; justify-content: space-between; gap: 20px; margin-bottom: 14px; }
.section-title-row h2 { margin: 0; font-family: 'Manrope', sans-serif; font-size: 20px; }
.section-title-row p { margin: 5px 0 0; color: var(--muted); font-size: 12px; }
.section-title-row > span { padding: 6px 10px; border-radius: 999px; color: var(--green-dark); background: var(--green-soft); font-size: 9px; font-weight: 700; }

/* -------------------------------------------------------------------------- */
/* Vertically stacked route cards                                             */
/* -------------------------------------------------------------------------- */
.route-list { display: flex; flex-direction: column; gap: 12px; }
.route-card { padding: 24px; border: 1px solid var(--line); border-radius: 20px; background: white; box-shadow: 0 7px 24px rgba(35,67,63,.06); }
.route-card.recommended { border-color: #96c9c1; }
.route-card.selected { box-shadow: 0 0 0 3px rgba(40,125,120,.13), 0 7px 24px rgba(35,67,63,.06); }
.route-card.warning { border-color: #efd0c1; }
.route-card-top { display: flex; align-items: start; justify-content: space-between; gap: 16px; }
.route-card h3 { margin: 5px 0 0; font-family: 'Manrope', sans-serif; font-size: 18px; }
.route-card-top > strong { white-space: nowrap; color: #355854; font-size: 13px; }
.route-card-top > strong span { color: #a1afac; }
.recommended-badge, .notice-badge { display: inline-flex; padding: 4px 8px; border-radius: 999px; color: var(--green-dark); background: var(--green-soft); font-size: 8px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
.load-badge { display: inline-flex; align-items: center; gap: 5px; margin-top: 13px; padding: 6px 9px; border-radius: 9px; font-size: 10px; font-weight: 700; }
.load-badge.low { color: var(--green-dark); background: #edf7f4; }
.load-badge.high { color: #a75636; background: #fff1e9; }
.load-badge > span { display: inline-grid; place-items: center; width: 14px; height: 14px; border: 1px solid currentColor; border-radius: 50%; font-size: 8px; }
.route-facts { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 17px; }
.route-facts p { display: flex; gap: 8px; margin: 0; color: #526a66; font-size: 11px; }
.route-facts p span { color: var(--green); font-weight: 700; }
.route-comparison { margin: 10px 0 0; color: #7a8a87; font-size: 10px; }
.route-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 18px; }
.select-button, .secondary-button { min-height: 43px; padding: 10px 15px; border-radius: 12px; font-size: 11px; font-weight: 700; }
.select-button { border: 0; color: white; background: var(--green); box-shadow: 0 5px 13px rgba(40,125,120,.18); }
.secondary-button { border: 1px solid #b9d6d0; color: var(--green); background: white; }

/* -------------------------------------------------------------------------- */
/* Backend edge states and feedback                                           */
/* -------------------------------------------------------------------------- */
.empty-state { margin-top: 34px; padding: 42px; border: 1px solid #ead8b9; border-radius: 22px; background: white; box-shadow: 0 8px 28px rgba(35,67,63,.06); text-align: center; }
.empty-icon { width: 46px; height: 46px; display: grid; place-items: center; margin: 0 auto 13px; border-radius: 15px; color: #a86616; background: #ffedcf; font-weight: 700; }
.empty-state h2 { margin: 15px 0 0; font-family: 'Manrope', sans-serif; font-size: 20px; }
.empty-state > p { max-width: 530px; margin: 9px auto 0; color: var(--muted); font-size: 12px; line-height: 1.65; }
.empty-state .select-button { width: min(100%, 300px); margin-top: 22px; }
.alert-state { border-color: #efcabb; }
.alert-state .empty-icon { color: #b85d3a; background: #fff0e9; }
.lowest-summary { width: min(100%, 440px); display: flex; justify-content: space-between; gap: 15px; margin: 19px auto 0; padding: 13px; border-radius: 12px; color: #755044; background: #fff4ee; font-size: 10px; }
.results-feedback { position: fixed; left: 50%; bottom: 24px; z-index: 20; margin: 0; padding: 10px 16px; border-radius: 999px; transform: translateX(-50%); color: white; background: #223c39; box-shadow: 0 8px 24px rgba(24,58,56,.2); font-size: 11px; font-weight: 700; }
.navigation-cta { display: flex; align-items: center; justify-content: space-between; gap: 24px; margin-top: 18px; padding: 25px; border: 1px solid #9bc9c2; border-radius: 20px; background: #edf7f4; }
.navigation-cta h2 { margin: 8px 0 0; font-family: 'Manrope', sans-serif; font-size: 17px; }
.navigation-cta p { margin: 5px 0 0; color: var(--muted); font-size: 11px; }
.start-navigation-link { flex: none; display: inline-flex; align-items: center; gap: 8px; padding: 13px 18px; border: 0; border-radius: 12px; color: white; background: var(--green); box-shadow: 0 5px 13px rgba(40,125,120,.18); font-size: 11px; font-weight: 700; text-decoration: none; }

/* -------------------------------------------------------------------------- */
/* Route explanation modal                                                    */
/* -------------------------------------------------------------------------- */
.modal-backdrop { position: fixed; inset: 0; z-index: 30; display: grid; place-items: center; padding: 20px; background: rgba(23,58,56,.35); }
.detail-modal { position: relative; width: min(100%, 520px); padding: 32px; border-radius: 24px; background: white; box-shadow: 0 24px 60px rgba(23,58,56,.22); }
.modal-close { position: absolute; top: 17px; right: 17px; width: 34px; height: 34px; border: 0; border-radius: 50%; color: var(--green); background: #edf5f3; font-size: 20px; }
.detail-modal h2 { margin: 17px 0 0; font-family: 'Manrope', sans-serif; font-size: 22px; }
.detail-modal ul { display: flex; flex-direction: column; gap: 11px; margin: 20px 0 0; padding: 0; list-style: none; color: #526a66; font-size: 12px; }
.detail-modal li { display: flex; gap: 9px; }
.detail-modal li span { color: var(--green); font-weight: 700; }
.detail-modal > p { margin: 17px 0 0; color: var(--muted); font-size: 10px; }
.detail-modal .select-button { width: 100%; margin-top: 20px; }

/* Collapse supporting content while preserving the one-column page order. */
@media (max-width: 680px) {
  .results-flow { width: 100%; padding: 38px 14px 60px; }
  .refresh-button { width: 40px; height: 40px; justify-content: center; overflow: hidden; white-space: nowrap; font-size: 0; }
  .refresh-button span { font-size: 18px; }
  .route-map { height: 310px; border-radius: 20px; }
  .state-switcher button { font-size: 9px; }
  .section-title-row > span { display: none; }
  .route-card { padding: 19px; }
  .route-card-top { display: block; }
  .route-card-top > strong { display: block; margin-top: 8px; }
  .route-facts, .route-actions { grid-template-columns: 1fr; }
  .map-legend { right: 12px; left: 12px; bottom: 12px; justify-content: center; }
  .empty-state { padding: 30px 20px; }
  .lowest-summary { flex-direction: column; }
  .detail-modal { padding: 27px 22px; }
  .navigation-cta { align-items: stretch; flex-direction: column; }
  .start-navigation-link { justify-content: center; }
}

@media (max-width: 1100px) {
  .results-layout { grid-template-columns: 1fr; }
  .results-map { position: static; grid-row: 1; }
  .results-map :deep(.sensory-map) { height: 480px; min-height: 0; }
}

@media (max-width: 680px) {
  .results-map :deep(.sensory-map) { height: 330px; }
}
</style>
