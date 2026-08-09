<script setup>
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'
import AppHeader from '../components/common/AppHeader.vue'
import LocationSearchInput from '../components/journey/LocationSearchInput.vue'
import { crowdOptions, priorityOptions } from '../mocks/journey'
import { useJourneyStore } from '../stores/journey'
import { useRoutesStore } from '../stores/routes'
import { reverseGeocode } from '../services/locationService'
import { useMockApi } from '../services/apiClient'

// -----------------------------------------------------------------------------
// Form state
// -----------------------------------------------------------------------------
// Pinia keeps journey inputs available after this view is unmounted.
const journeyStore = useJourneyStore()
const routesStore = useRoutesStore()
const { startingPoint, destination, crowdLevel, routePriority } = storeToRefs(journeyStore)
const locationStatus = ref('')
const formStatus = ref('')
const isLocating = ref(false)
const router = useRouter()

// Update the supporting explanation whenever the user changes route priority.
const priorityHint = computed(() => {
  const hints = {
    'lowest-sensory-load': 'Routes will prioritise calmer streets over shorter travel time.',
    balanced: 'Routes will balance travel time with crowd exposure.',
    'shortest-time': 'Routes will prioritise travel time while still showing sensory conditions.',
  }

  return hints[routePriority.value]
})

// -----------------------------------------------------------------------------
// User actions
// -----------------------------------------------------------------------------
// Ask the browser for the user's position. This first-page implementation only
// confirms access; a future API will convert coordinates into a place name.
function useCurrentLocation() {
  formStatus.value = ''

  if (!navigator.geolocation) {
    locationStatus.value = 'Location services are not supported by this browser.'
    return
  }

  isLocating.value = true
  locationStatus.value = 'Finding your current location…'

  navigator.geolocation.getCurrentPosition(
    async (position) => {
      try {
        const place = await reverseGeocode(position.coords.latitude, position.coords.longitude)
        startingPoint.value = place.name
        journeyStore.setOriginPlace(place)
        locationStatus.value = 'Current location selected as your starting point.'
      } catch {
        locationStatus.value = 'Your position was found, but the location service is unavailable.'
      } finally {
        isLocating.value = false
      }
    },
    () => {
      locationStatus.value = 'We could not access your location. Enter a starting point instead.'
      isLocating.value = false
    },
    { enableHighAccuracy: true, timeout: 8000 },
  )
}

// Validate the required journey fields before moving to the approved results view.
async function planRoute() {
  if (!startingPoint.value.trim() || !destination.value.trim()) {
    formStatus.value = 'Enter both a starting point and destination to continue.'
    return
  }

  if (!useMockApi && (!journeyStore.originPlace || !journeyStore.destinationPlace)) {
    formStatus.value = 'Select a location suggestion for both the starting point and destination.'
    return
  }

  if (
    journeyStore.originPlace?.latitude === journeyStore.destinationPlace?.latitude
    && journeyStore.originPlace?.longitude === journeyStore.destinationPlace?.longitude
  ) {
    formStatus.value = 'Choose different starting and destination locations.'
    return
  }

  formStatus.value = ''
  formStatus.value = 'Finding sensory-friendly routes…'

  try {
    await routesStore.loadRoutes(journeyStore.routeRequest)
    if (routesStore.error) {
      formStatus.value = routesStore.error
      return
    }
    await router.push({ name: 'route-results' })
  } catch (error) {
    // Surface unexpected client errors instead of leaving the button unresponsive.
    console.error('Route planning failed:', error)
    formStatus.value = 'Something went wrong while opening route results. Please try again.'
  }
}
</script>

<template>
  <main class="plan-page">
    <!-- Shared header keeps branding consistent across all four routes. -->
    <AppHeader>
      <template #action>
        <span class="header-note">Sensory-aware travel planning</span>
      </template>
    </AppHeader>

    <div id="main-content" class="page-flow">
      <!-- Introduce the product purpose before asking the user for information. -->
      <section class="hero" aria-labelledby="page-title">
        <span class="eyebrow">Sensory-aware travel</span>
        <h1 id="page-title">Plan a journey that feels better to travel.</h1>
        <p>
          Choose where you are going and set your crowd preference. We will help you
          compare calmer walking routes through Melbourne CBD.
        </p>

        <div class="benefit-list" aria-label="Route planning benefits">
          <article>
            <span class="benefit-icon" aria-hidden="true">✓</span>
            <div><strong>Crowd-aware</strong><small>Avoid busy pedestrian areas</small></div>
          </article>
          <article>
            <span class="benefit-icon" aria-hidden="true">⌖</span>
            <div><strong>Local context</strong><small>Designed for Melbourne CBD</small></div>
          </article>
          <article>
            <span class="benefit-icon" aria-hidden="true">↻</span>
            <div><strong>Live updates</strong><small>Respond to changing conditions</small></div>
          </article>
        </div>
      </section>

      <!-- The single-column form guides users through the journey in order. -->
      <form class="journey-form" novalidate @submit.prevent="planRoute">
        <!-- Step 1: collect the route origin and destination. -->
        <section class="form-card" aria-labelledby="journey-heading">
          <div class="section-heading">
            <span class="step-number">1</span>
            <div>
              <h2 id="journey-heading">Your journey</h2>
              <p>Enter your starting point and destination.</p>
            </div>
          </div>

          <div class="location-fields">
            <!-- Shared inputs provide debounced suggestions and selected coordinates. -->
            <LocationSearchInput v-model="startingPoint" label="Starting point" placeholder="Enter a starting point" marker="start" @select="journeyStore.setOriginPlace" />

            <span class="route-connector" aria-hidden="true"></span>

            <LocationSearchInput v-model="destination" label="Destination" placeholder="Enter a destination" marker="end" @select="journeyStore.setDestinationPlace" />
          </div>

          <button class="location-button" type="button" :disabled="isLocating" @click="useCurrentLocation">
            <span aria-hidden="true">⌖</span>
            {{ isLocating ? 'Finding location…' : 'Use Current Location' }}
          </button>
          <p v-if="locationStatus" class="field-status" aria-live="polite">{{ locationStatus }}</p>
        </section>

        <!-- Step 2: collect the crowd tolerance and route-ranking priority. -->
        <section class="form-card" aria-labelledby="preferences-heading">
          <div class="section-heading">
            <span class="step-number">2</span>
            <div>
              <h2 id="preferences-heading">Sensory preferences</h2>
              <p>Tell us what kind of journey feels comfortable.</p>
            </div>
          </div>

          <fieldset>
            <legend>Preferred crowd level</legend>
            <div class="crowd-options">
              <!-- Generate accessible radio controls from the shared option data. -->
              <label v-for="option in crowdOptions" :key="option.value" class="crowd-option" :class="{ selected: crowdLevel === option.value }">
                <input v-model="crowdLevel" type="radio" name="crowd-level" :value="option.value" />
                <span class="radio-indicator" aria-hidden="true"></span>
                <span><strong>{{ option.label }}</strong><small>{{ option.description }}</small></span>
              </label>
            </div>
          </fieldset>

          <label class="select-field" for="route-priority">
            <span>Route priority</span>
            <select id="route-priority" v-model="routePriority">
              <option v-for="option in priorityOptions" :key="option.value" :value="option.value">
                {{ option.label }}
              </option>
            </select>
          </label>
          <p class="priority-hint">{{ priorityHint }}</p>
        </section>

        <!-- Final action area summarises what happens when the form is submitted. -->
        <section class="submit-card" aria-labelledby="ready-heading">
          <div>
            <h2 id="ready-heading">Ready to find your route?</h2>
            <p>We will compare available routes using your selected preferences.</p>
          </div>
          <button class="primary-button" type="submit" :disabled="routesStore.loading">
            <span aria-hidden="true">→</span>
            {{ routesStore.loading ? 'Finding Routes…' : 'Plan Sensory-Friendly Route' }}
          </button>
          <p v-if="formStatus" class="form-status" aria-live="polite">{{ formStatus }}</p>
          <p class="privacy-note"><span aria-hidden="true">◇</span> Your location is only used to plan your journey.</p>
        </section>
      </form>
    </div>
  </main>
</template>
