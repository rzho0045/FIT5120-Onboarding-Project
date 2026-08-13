<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'

const props = defineProps({
  mode: { type: String, default: 'results' },
  selectedRouteId: { type: String, default: '' },
  routes: { type: Array, default: () => [] },
})

const mapElement = ref(null)
let map
let routeLayer

const fallbackGeometry = {
  calmest: [[-37.8183, 144.9671], [-37.8154, 144.9638], [-37.8127, 144.9629], [-37.8098, 144.9652]],
  balanced: [[-37.8183, 144.9671], [-37.8157, 144.9661], [-37.8130, 144.9658], [-37.8098, 144.9652]],
  fastest: [[-37.8183, 144.9671], [-37.8148, 144.9674], [-37.8120, 144.9668], [-37.8098, 144.9652]],
}

const routeStyles = {
  calmest: { color: '#287d78', weight: 7 },
  balanced: { color: '#6b9893', weight: 5, dashArray: '4 8' },
  fastest: { color: '#d0724e', weight: 5, dashArray: '10 8' },
}

function drawRoutes() {
  if (!map) return
  routeLayer?.remove()
  routeLayer = L.layerGroup().addTo(map)
  const apiGeometry = Object.fromEntries(
    props.routes
      .filter((route) => route.geometry?.coordinates?.length >= 2)
      .map((route) => [
        route.id,
        route.geometry.coordinates.map(([longitude, latitude]) => [latitude, longitude]),
      ]),
  )
  const routeGeometry = Object.keys(apiGeometry).length ? apiGeometry : fallbackGeometry
  const visibleIds = props.mode === 'navigation'
    ? [props.selectedRouteId || Object.keys(routeGeometry)[0]].filter((id) => routeGeometry[id])
    : Object.keys(routeGeometry)

  visibleIds.forEach((id) => {
    const selected = !props.selectedRouteId || props.selectedRouteId === id
    L.polyline(routeGeometry[id], { ...routeStyles[id], opacity: selected ? 1 : 0.42 }).addTo(routeLayer)
  })

  const pointStyle = { radius: 7, color: '#287d78', weight: 3, fillColor: '#fff', fillOpacity: 1 }
  const referenceGeometry = routeGeometry[visibleIds[0]]
  if (!referenceGeometry) return
  L.circleMarker(referenceGeometry[0], pointStyle).bindTooltip('Starting point').addTo(routeLayer)
  L.circleMarker(referenceGeometry.at(-1), { ...pointStyle, fillColor: '#287d78' }).bindTooltip('Destination').addTo(routeLayer)

  if (props.mode === 'navigation') {
    L.circleMarker(referenceGeometry[Math.min(1, referenceGeometry.length - 1)], { radius: 10, color: '#fff', weight: 4, fillColor: '#287d78', fillOpacity: 1 }).bindTooltip('Your location').addTo(routeLayer)
  }

  const bounds = L.latLngBounds(Object.values(routeGeometry).flat())
  if (bounds.isValid()) map.fitBounds(bounds, { padding: [36, 36], animate: false })
}

onMounted(() => {
  // Route views mount and unmount quickly during navigation. Disabling map
  // transition animations prevents Leaflet animation frames from reading a
  // pane that Vue has already removed during a page transition.
  map = L.map(mapElement.value, {
    zoomControl: true,
    zoomAnimation: false,
    fadeAnimation: false,
    markerZoomAnimation: false,
    inertia: false,
  }).setView([-37.8142, 144.9653], 15)
  const tileUrl = import.meta.env.VITE_MAP_TILE_URL || 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
  L.tileLayer(tileUrl, { attribution: '&copy; OpenStreetMap contributors', maxZoom: 19 }).addTo(map)

  // Highlight the known busy Swanston Street area independently of route lines.
  L.rectangle([[-37.8154, 144.9657], [-37.8111, 144.9671]], {
    color: '#d0724e', fillColor: '#f2b596', fillOpacity: 0.28, weight: 2, dashArray: '6 5',
  }).bindTooltip('High-density area').addTo(map)
  drawRoutes()
})

watch(() => [props.selectedRouteId, props.routes], drawRoutes, { deep: true })
onBeforeUnmount(() => {
  if (!map) return
  map.stop()
  routeLayer?.clearLayers()
  map.remove()
  routeLayer = undefined
  map = undefined
})
</script>

<template>
  <section class="sensory-map" :aria-label="mode === 'navigation' ? 'Live navigation map' : 'Route options map'">
    <div ref="mapElement" class="map-canvas"></div>
    <div class="map-key" aria-label="Sensory map legend">
      <span><i class="calm"></i>Low load</span><span><i class="busy"></i>High density</span>
    </div>
  </section>
</template>

<style scoped>
/* The map owns its presentation so every page receives identical controls. */
.sensory-map { position: relative; height: 420px; overflow: hidden; border: 1px solid #cfdfdb; border-radius: 24px; background: #dce9e5; box-shadow: 0 12px 35px rgba(35,67,63,.08); }
.map-canvas { width: 100%; height: 100%; z-index: 0; }
.map-key { position: absolute; z-index: 500; left: 14px; bottom: 14px; display: flex; gap: 12px; padding: 9px 11px; border-radius: 11px; background: rgba(255,255,255,.94); color: #49615e; font-size: 9px; font-weight: 700; box-shadow: 0 4px 15px rgba(35,67,63,.1); }
.map-key span { display: flex; align-items: center; gap: 5px; }
.map-key i { width: 15px; border-top: 4px solid; }
.map-key .calm { border-color: #287d78; }
.map-key .busy { border-color: #d0724e; border-style: dashed; }
@media (max-width: 680px) { .sensory-map { height: 330px; border-radius: 20px; } }
</style>
