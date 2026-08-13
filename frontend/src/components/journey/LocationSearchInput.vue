<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { searchLocations } from '../../services/locationService'

const props = defineProps({
  modelValue: { type: String, default: '' },
  label: { type: String, required: true },
  placeholder: { type: String, required: true },
  marker: { type: String, default: 'start' },
})
const emit = defineEmits(['update:modelValue', 'select'])

const suggestions = ref([])
const searching = ref(false)
const open = ref(false)
const searchError = ref('')
let searchTimer
let searchSequence = 0
let selectingSuggestion = false

// Debounce search requests so typing does not generate one request per keypress.
watch(() => props.modelValue, (value) => {
  window.clearTimeout(searchTimer)
  // Selecting a suggestion updates the visible text too. That update is not a
  // new search and must not reopen the dropdown or replace the chosen place.
  if (selectingSuggestion) {
    selectingSuggestion = false
    return
  }
  const sequence = ++searchSequence
  if (value.trim().length < 2) { suggestions.value = []; open.value = false; return }
  searchTimer = window.setTimeout(async () => {
    searching.value = true
    searchError.value = ''
    try {
      const results = await searchLocations(value)
      if (sequence !== searchSequence) return
      suggestions.value = results
      open.value = true
      if (!results.length) searchError.value = 'No matching Melbourne CBD locations found.'
    } catch {
      suggestions.value = []
      open.value = false
      searchError.value = 'Location suggestions are temporarily unavailable.'
    } finally {
      searching.value = false
    }
  }, 180)
})

function updateText(value) {
  emit('update:modelValue', value)
  // Coordinates from an earlier suggestion no longer describe edited text.
  emit('select', null)
}

function selectPlace(place) {
  window.clearTimeout(searchTimer)
  searchSequence += 1
  selectingSuggestion = true
  suggestions.value = []
  searchError.value = ''
  searching.value = false
  open.value = false
  emit('update:modelValue', place.name)
  emit('select', place)
}

onBeforeUnmount(() => window.clearTimeout(searchTimer))
</script>

<template>
  <div class="location-search">
    <label class="location-field">
      <span class="location-marker" :class="`${marker}-marker`" aria-hidden="true"></span>
      <span class="field-content">
        <span class="field-label">{{ label }}</span>
        <input
          :value="modelValue"
          autocomplete="off"
          :placeholder="placeholder"
          role="combobox"
          :aria-expanded="open && suggestions.length > 0"
          @focus="open = true"
          @input="updateText($event.target.value)"
          @keydown.esc="open = false"
        />
      </span>
      <span v-if="searching" class="searching" aria-label="Searching">…</span>
    </label>
    <ul v-if="open && suggestions.length" class="suggestions" role="listbox">
      <li v-for="place in suggestions" :key="place.id">
        <button
          type="button"
          @pointerdown.prevent="selectPlace(place)"
          @keydown.enter.prevent="selectPlace(place)"
          @keydown.space.prevent="selectPlace(place)"
        ><strong>{{ place.name }}</strong><small>{{ place.address }}</small></button>
      </li>
    </ul>
    <p v-if="searchError" class="search-error" role="status">{{ searchError }}</p>
  </div>
</template>

<style scoped>
.location-search { position: relative; }
.searching { color: var(--green); font-weight: 700; }
.suggestions { position: absolute; z-index: 20; top: calc(100% + 6px); left: 0; right: 0; margin: 0; padding: 6px; border: 1px solid var(--line); border-radius: 14px; background: white; box-shadow: 0 14px 30px rgba(35,67,63,.14); list-style: none; }
.suggestions button { width: 100%; padding: 10px 12px; border: 0; border-radius: 9px; background: transparent; text-align: left; }
.suggestions button:hover, .suggestions button:focus-visible { background: #edf7f4; }
.suggestions strong, .suggestions small { display: block; }
.suggestions strong { color: var(--ink); font-size: 12px; }
.suggestions small { margin-top: 3px; color: var(--muted); font-size: 9px; }
.search-error { margin: 6px 4px 0; color: #a34f38; font-size: 9px; }
</style>
