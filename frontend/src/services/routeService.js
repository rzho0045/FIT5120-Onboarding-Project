import { mockRoutes } from '../mocks/routes'
import { cloneData } from '../utils/cloneData'
import { apiRequest, useMockApi } from './apiClient'

function displayLevel(level) {
  return `${level.charAt(0).toUpperCase()}${level.slice(1)}`
}

function formatDistance(metres) {
  return metres >= 1000 ? `${(metres / 1000).toFixed(1)} km` : `${metres} m`
}

export function toRouteCard(route) {
  const crowdLevel = displayLevel(route.crowdExposure)
  return {
    id: route.id,
    name: route.name,
    duration: route.durationMinutes,
    distanceMetres: route.distanceMetres,
    distance: formatDistance(route.distanceMetres),
    sensoryLoad: displayLevel(route.sensoryLoad),
    exposure: `${crowdLevel} crowd exposure`,
    detail: route.summary,
    comparison: route.summary,
    recommended: route.recommended,
    geometry: route.geometry,
    steps: route.steps,
  }
}

// Keep page display fields separate from the contract fields returned by FastAPI.
export async function planRoutes(journeyRequest) {
  if (!useMockApi) {
    const result = await apiRequest('/routes/plan', { method: 'POST', body: JSON.stringify(journeyRequest) })
    return { journeyId: result.journeyId, routes: result.routes.map(toRouteCard) }
  }
  return Promise.resolve({ journeyId: 'mock-journey', routes: cloneData(mockRoutes) })
}

// Simulate a refresh endpoint that will eventually return a server timestamp.
export async function refreshRouteConditions(routeId) {
  if (!useMockApi) {
    const result = await apiRequest(`/routes/${routeId}/conditions`)
    return {
      ...result,
      sensoryLoad: displayLevel(result.sensoryLoad),
      exposure: `${displayLevel(result.crowdLevel)} crowd exposure`,
      updatedAtLabel: 'Updated just now',
    }
  }
  return Promise.resolve({ updatedAtLabel: 'Updated just now' })
}
