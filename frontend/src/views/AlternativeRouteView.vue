<script setup>
import { ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'
import AppHeader from '../components/common/AppHeader.vue'
import FeedbackToast from '../components/common/FeedbackToast.vue'
import { useNavigationStore } from '../stores/navigation'
import { useJourneyStore } from '../stores/journey'

// -----------------------------------------------------------------------------
// Alternative-route state
// -----------------------------------------------------------------------------
// This page compares the active route with a newly calculated option. The mock
// values follow the shape expected from a future rerouting API response.
const router = useRouter()
const navigationStore = useNavigationStore()
const journeyStore = useJourneyStore()
const { alternatives } = storeToRefs(navigationStore)
const viewState = ref('available')
const feedback = ref('')
const showConfirmation = ref(false)
const confirmationAction = ref(null)

// Alias store-backed records to keep the template concise and readable.
const currentRoute = alternatives.value.current
const alternativeRoute = alternatives.value.alternative
const lowestExposureRoute = alternatives.value.lowestExposure

// -----------------------------------------------------------------------------
// Route decision controls
// -----------------------------------------------------------------------------
// Open a confirmation dialog before changing or retaining the active route.
function confirmDecision(action) {
  confirmationAction.value = action
  showConfirmation.value = true
}

async function applyDecision() {
  showConfirmation.value = false

  if (confirmationAction.value === 'alternative') {
    await navigationStore.acceptAlternative(alternativeRoute.id)
    feedback.value = 'Alternative route accepted. Navigation has been updated.'
  } else if (confirmationAction.value === 'lowest') {
    await navigationStore.acceptAlternative(lowestExposureRoute.id)
    feedback.value = 'Lowest-exposure route selected. Navigation has been updated.'
  } else {
    await navigationStore.keepCurrent()
    feedback.value = 'You are continuing on the current route.'
  }

  // Return after a short delay so users can read the decision confirmation.
  window.setTimeout(() => router.push('/navigation'), 900)
}

function cancelDecision() {
  showConfirmation.value = false
  confirmationAction.value = null
}
</script>

<template>
  <main class="alternative-page">
    <!-- Reuse the shared product header to connect the four-page experience. -->
    <AppHeader subtitle="Live route update" home-path="/navigation" navigation-icon>
      <template #action>
        <span class="header-note">Destination unchanged</span>
      </template>
    </AppHeader>

    <div class="alternative-flow">
      <!-- Introduce why rerouting was triggered and preserve a clear back action. -->
      <section class="alternative-intro" aria-labelledby="alternative-title">
        <RouterLink class="back-link" to="/navigation"><span aria-hidden="true">←</span> Return to navigation</RouterLink>
        <span class="eyebrow">Live route update</span>
        <h1 id="alternative-title">A calmer way forward.</h1>
        <p>Your destination is still {{ journeyStore.destination }}. We found another route because crowd conditions changed ahead.</p>
      </section>

      <!-- State controls expose both successful and exception API responses. -->
      <nav class="alternative-switcher" aria-label="Alternative route states">
        <button :class="{ active: viewState === 'available' }" type="button" @click="viewState = 'available'">Calmer route available</button>
        <button :class="{ active: viewState === 'exception' }" type="button" @click="viewState = 'exception'">No preference match</button>
      </nav>

      <template v-if="viewState === 'available'">
        <!-- Explain the live condition that caused the alternative calculation. -->
        <section class="route-notice" aria-labelledby="available-title">
          <span class="notice-icon" aria-hidden="true">✓</span>
          <div>
            <span>Alternative found in 6 seconds</span>
            <h2 id="available-title">A calmer route is available.</h2>
            <p>Crowd density ahead has exceeded your preferred level.</p>
          </div>
        </section>

        <!-- Route cards are stacked vertically to match the product-wide flow. -->
        <section class="comparison-section" aria-labelledby="comparison-title">
          <div class="section-heading-row">
            <div><span class="step-label">Compare options</span><h2 id="comparison-title">Current and alternative routes</h2></div>
            <span>Same destination</span>
          </div>

          <article class="comparison-card current-card">
            <div class="card-heading">
              <div><span class="card-label">Current route</span><h3>{{ currentRoute.name }}</h3></div>
              <span class="sensory-badge high"><i aria-hidden="true">!</i>{{ currentRoute.sensoryLoad }} Sensory Load</span>
            </div>
            <p class="route-measure"><strong>{{ currentRoute.remainingMinutes }} min</strong> remaining <span>·</span> {{ currentRoute.remainingDistance }}</p>
            <div class="metric-grid">
              <div><span>Crowd level</span><strong>{{ currentRoute.crowdLevel }}</strong></div>
              <div><span>Preference</span><strong>Exceeds yours</strong></div>
            </div>
            <p class="affected-area"><span aria-hidden="true">⌖</span>Route summary: {{ currentRoute.summary }}</p>
          </article>

          <div class="comparison-arrow" aria-hidden="true"><span>↓</span><small>Alternative</small></div>

          <article class="comparison-card recommended-card">
            <div class="card-heading">
              <div><span class="recommended-label">Recommended</span><h3>{{ alternativeRoute.name }}</h3></div>
              <span class="sensory-badge low"><i aria-hidden="true">✓</i>{{ alternativeRoute.sensoryLoad }} Sensory Load</span>
            </div>
            <p class="route-measure"><strong>{{ alternativeRoute.remainingMinutes }} min</strong> remaining <span>·</span> {{ alternativeRoute.remainingDistance }}</p>
            <ul class="route-benefits">
              <li><span aria-hidden="true">◷</span>Adds only {{ alternativeRoute.additionalMinutes }} minutes</li>
              <li><span aria-hidden="true">✓</span>Avoids the high-density segment</li>
              <li><span aria-hidden="true">✓</span>Matches your preferred crowd level</li>
            </ul>
          </article>
        </section>

        <!-- Explainability helps users understand why the system recommends change. -->
        <section class="reason-card" aria-labelledby="reason-title">
          <span class="reason-icon" aria-hidden="true">i</span>
          <div><h2 id="reason-title">Why we suggested this change</h2><ul><li>Crowd density along the current path increased above your preference.</li><li>The alternative has lower measured exposure.</li><li>Your destination remains unchanged.</li></ul></div>
        </section>

        <section class="decision-card" aria-label="Alternative route actions">
          <div><h2>Choose how to continue</h2><p>Your route will not change without your confirmation.</p></div>
          <div class="decision-actions">
            <button type="button" @click="confirmDecision('alternative')">Accept Alternative</button>
            <button type="button" @click="confirmDecision('current')">Keep Current Route</button>
          </div>
        </section>
      </template>

      <!-- Exception flow appears when no calculated route meets the preference. -->
      <template v-else>
        <section class="route-notice exception-notice" aria-labelledby="exception-title">
          <span class="notice-icon" aria-hidden="true">!</span>
          <div><span>Route exception</span><h2 id="exception-title">No route matches your preference.</h2><p>All available routes currently exceed your preferred crowd level.</p></div>
        </section>

        <article class="comparison-card lowest-card">
          <div class="card-heading">
            <div><span class="recommended-label">Lowest available crowd exposure</span><h3>{{ lowestExposureRoute.name }}</h3></div>
            <span class="sensory-badge moderate"><i aria-hidden="true">~</i>{{ lowestExposureRoute.sensoryLoad }} Load</span>
          </div>
          <p class="route-measure"><strong>{{ lowestExposureRoute.remainingMinutes }} min</strong> remaining <span>·</span> {{ lowestExposureRoute.remainingDistance }}</p>
          <p class="exception-explanation">{{ lowestExposureRoute.summary }}</p>
        </article>

        <section class="choice-card" aria-labelledby="choice-title">
          <span aria-hidden="true">◇</span>
          <div><h2 id="choice-title">Your choice still comes first.</h2><p>We will not change your route automatically. Use the lowest-exposure option or return to your current navigation.</p></div>
        </section>

        <section class="decision-card" aria-label="Lowest exposure route actions">
          <div><h2>Choose how to continue</h2><p>Your route will not change without your confirmation.</p></div>
          <div class="decision-actions">
            <button type="button" @click="confirmDecision('lowest')">Use Lowest-Exposure Route</button>
            <button type="button" @click="confirmDecision('current')">Return to Navigation</button>
          </div>
        </section>
      </template>

      <FeedbackToast :message="feedback" />
    </div>

    <!-- Every route decision is confirmed before the navigation session changes. -->
    <div v-if="showConfirmation" class="confirmation-overlay" @click.self="cancelDecision">
      <section class="confirmation-dialog" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
        <span class="eyebrow">Confirm route choice</span>
        <h2 id="confirm-title">
          {{ confirmationAction === 'alternative' ? 'Switch to the calmer route?' : confirmationAction === 'lowest' ? 'Use the lowest-exposure route?' : 'Keep your current route?' }}
        </h2>
        <p>The navigation map and remaining journey time will update after confirmation.</p>
        <div class="dialog-actions">
          <button type="button" @click="applyDecision">Confirm Choice</button>
          <button type="button" @click="cancelDecision">Cancel</button>
        </div>
      </section>
    </div>
  </main>
</template>

<style scoped>
/* -------------------------------------------------------------------------- */
/* Page shell and introductory content                                        */
/* -------------------------------------------------------------------------- */
.alternative-page { min-height: 100vh; background: radial-gradient(circle at 92% 7%, rgba(151,200,192,.26), transparent 27rem), #f5f8f7; }
.alternative-flow { width: min(100% - 40px, 820px); margin-inline: auto; padding: 50px 0 90px; }
.alternative-intro { text-align: center; }
.back-link { display: flex; align-items: center; gap: 7px; width: fit-content; margin-bottom: 30px; color: var(--green); font-size: 11px; font-weight: 700; text-decoration: none; }
.alternative-intro h1 { margin: 18px 0 0; font-family: 'Manrope', sans-serif; font-size: clamp(35px,6vw,50px); line-height: 1.1; letter-spacing: -.045em; }
.alternative-intro p { max-width: 630px; margin: 15px auto 0; color: var(--muted); font-size: 13px; line-height: 1.65; }

/* -------------------------------------------------------------------------- */
/* Prototype state switch and live route notice                               */
/* -------------------------------------------------------------------------- */
.alternative-switcher { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 34px; padding: 6px; border: 1px solid var(--line); border-radius: 15px; background: #eaf1ef; }
.alternative-switcher button { min-height: 42px; border: 0; border-radius: 10px; color: #617775; background: transparent; font-size: 10px; font-weight: 700; }
.alternative-switcher button.active { color: var(--green); background: white; box-shadow: 0 3px 10px rgba(35,67,63,.08); }
.route-notice { display: flex; align-items: flex-start; gap: 14px; margin-top: 18px; padding: 20px; border: 1px solid #bcded9; border-radius: 18px; background: #edf8f6; }
.notice-icon { width: 39px; height: 39px; flex: none; display: grid; place-items: center; border-radius: 12px; color: var(--green); background: white; font-weight: 700; box-shadow: 0 3px 10px rgba(35,67,63,.07); }
.route-notice div > span { color: var(--green); font-size: 8px; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; }
.route-notice h2 { margin: 5px 0 0; font-family: 'Manrope', sans-serif; font-size: 16px; }
.route-notice p { margin: 4px 0 0; color: var(--muted); font-size: 11px; }
.exception-notice { border-color: #efd3b5; background: #fff7ee; }
.exception-notice .notice-icon { color: #b66c28; }
.exception-notice div > span { color: #a96322; }

/* -------------------------------------------------------------------------- */
/* Vertically stacked route comparison                                        */
/* -------------------------------------------------------------------------- */
.comparison-section { margin-top: 34px; }
.section-heading-row { display: flex; align-items: end; justify-content: space-between; gap: 20px; margin-bottom: 14px; }
.step-label { color: var(--green); font-size: 8px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
.section-heading-row h2 { margin: 5px 0 0; font-family: 'Manrope', sans-serif; font-size: 19px; }
.section-heading-row > span { padding: 6px 9px; border-radius: 999px; color: var(--green); background: var(--green-soft); font-size: 8px; font-weight: 700; }
.comparison-card { padding: 24px; border: 1px solid var(--line); border-radius: 20px; background: white; box-shadow: 0 8px 26px rgba(35,67,63,.06); }
.current-card { border-color: #ecd5c6; }
.recommended-card { border: 2px solid #78b9b2; box-shadow: 0 9px 28px rgba(40,125,120,.1); }
.card-heading { display: flex; align-items: start; justify-content: space-between; gap: 15px; }
.card-label, .recommended-label { color: #75827f; font-size: 8px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
.recommended-label { display: inline-flex; padding: 5px 8px; border-radius: 999px; color: var(--green); background: var(--green-soft); }
.card-heading h3 { margin: 7px 0 0; font-family: 'Manrope', sans-serif; font-size: 18px; }
.sensory-badge { display: inline-flex; align-items: center; gap: 5px; padding: 6px 9px; border-radius: 9px; font-size: 9px; font-weight: 700; white-space: nowrap; }
.sensory-badge i { width: 14px; height: 14px; display: grid; place-items: center; border: 1px solid currentColor; border-radius: 50%; font-size: 7px; font-style: normal; }
.sensory-badge.high { color: #ae5d24; background: #fff1e3; }
.sensory-badge.low { color: var(--green); background: #eaf6f3; }
.sensory-badge.moderate { color: #527b77; background: #edf4f3; }
.route-measure { margin: 18px 0 0; color: #536662; font-size: 12px; }
.route-measure strong { color: var(--ink); font-size: 18px; }
.route-measure span { margin: 0 5px; color: #a4b1ae; }
.metric-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 16px; }
.metric-grid div { padding: 12px; border-radius: 12px; background: #fff7ef; }
.metric-grid span, .metric-grid strong { display: block; }
.metric-grid span { color: var(--muted); font-size: 8px; }
.metric-grid strong { margin-top: 4px; color: #ab5e25; font-size: 10px; }
.affected-area { margin: 14px 0 0; color: #657470; font-size: 10px; }
.affected-area span { margin-right: 6px; color: #c8742e; }
.comparison-arrow { height: 56px; display: flex; align-items: center; justify-content: center; flex-direction: column; color: var(--green); }
.comparison-arrow span { font-size: 20px; }
.comparison-arrow small { color: var(--muted); font-size: 7px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
.route-benefits { display: grid; grid-template-columns: repeat(3,1fr); gap: 8px; margin: 17px 0 0; padding: 0; list-style: none; }
.route-benefits li { padding: 11px; border-radius: 11px; color: #536a66; background: #f2f8f6; font-size: 9px; line-height: 1.45; }
.route-benefits li span { display: block; margin-bottom: 5px; color: var(--green); font-weight: 700; }

/* -------------------------------------------------------------------------- */
/* Recommendation explanation and decision actions                            */
/* -------------------------------------------------------------------------- */
.reason-card, .choice-card { display: flex; align-items: flex-start; gap: 13px; margin-top: 18px; padding: 22px; border: 1px solid var(--line); border-radius: 18px; background: white; }
.reason-icon, .choice-card > span { width: 34px; height: 34px; flex: none; display: grid; place-items: center; border-radius: 11px; color: var(--green); background: var(--green-soft); font-weight: 700; }
.reason-card h2, .choice-card h2 { margin: 0; font-family: 'Manrope', sans-serif; font-size: 14px; }
.reason-card ul { display: flex; flex-direction: column; gap: 6px; margin: 10px 0 0; padding-left: 16px; color: var(--muted); font-size: 10px; line-height: 1.5; }
.decision-card { display: flex; align-items: center; justify-content: space-between; gap: 24px; margin-top: 18px; padding: 25px; border: 1px solid #9bc9c2; border-radius: 20px; background: #edf7f4; }
.decision-card h2 { margin: 0; font-family: 'Manrope', sans-serif; font-size: 16px; }
.decision-card p { margin: 5px 0 0; color: var(--muted); font-size: 9px; }
.decision-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; min-width: 330px; }
.decision-actions button, .dialog-actions button { min-height: 42px; padding: 9px 13px; border-radius: 11px; font-size: 9px; font-weight: 700; }
.decision-actions button:first-child, .dialog-actions button:first-child { border: 0; color: white; background: var(--green); box-shadow: 0 5px 13px rgba(40,125,120,.18); }
.decision-actions button:last-child, .dialog-actions button:last-child { border: 1px solid #a9cfca; color: var(--green); background: white; }

/* -------------------------------------------------------------------------- */
/* No-preference-match exception                                              */
/* -------------------------------------------------------------------------- */
.lowest-card { margin-top: 18px; border: 2px solid #9abebb; }
.exception-explanation { margin: 17px 0 0; padding: 13px; border-radius: 12px; color: var(--muted); background: #f4f8f7; font-size: 10px; line-height: 1.6; }
.choice-card > span { color: #ad6729; background: #fff0df; }
.choice-card p { margin: 6px 0 0; color: var(--muted); font-size: 10px; line-height: 1.55; }
.alternative-feedback { position: fixed; left: 50%; bottom: 24px; z-index: 40; margin: 0; padding: 10px 16px; border-radius: 999px; transform: translateX(-50%); color: white; background: #223c39; box-shadow: 0 8px 24px rgba(24,58,56,.2); font-size: 10px; font-weight: 700; white-space: nowrap; }

/* -------------------------------------------------------------------------- */
/* Route choice confirmation                                                  */
/* -------------------------------------------------------------------------- */
.confirmation-overlay { position: fixed; inset: 0; z-index: 30; display: grid; place-items: center; padding: 20px; background: rgba(23,58,56,.35); }
.confirmation-dialog { width: min(100%,490px); padding: 30px; border-radius: 24px; background: white; box-shadow: 0 24px 60px rgba(23,58,56,.22); }
.confirmation-dialog h2 { margin: 16px 0 0; font-family: 'Manrope', sans-serif; font-size: 21px; }
.confirmation-dialog p { margin: 8px 0 0; color: var(--muted); font-size: 11px; line-height: 1.55; }
.dialog-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 20px; }

/* Preserve the same readable single-column order on small screens. */
@media (max-width: 680px) {
  .alternative-flow { width: min(100% - 28px,820px); padding: 38px 0 60px; }
  .alternative-switcher button { font-size: 9px; }
  .section-heading-row > span { display: none; }
  .comparison-card { padding: 19px; }
  .card-heading { display: block; }
  .sensory-badge { margin-top: 11px; }
  .metric-grid, .route-benefits { grid-template-columns: 1fr; }
  .route-benefits li { display: flex; align-items: center; gap: 7px; }
  .route-benefits li span { display: inline; margin: 0; }
  .decision-card { align-items: stretch; flex-direction: column; }
  .decision-actions { min-width: 0; grid-template-columns: 1fr; }
  .dialog-actions { grid-template-columns: 1fr; }
  .alternative-feedback { width: calc(100% - 32px); text-align: center; white-space: normal; }
}
</style>
