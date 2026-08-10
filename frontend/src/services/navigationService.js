import { mockAlternativeRoutes, mockNavigationSession } from '../mocks/navigation'
import { cloneData } from '../utils/cloneData'
import { apiRequest, useMockApi } from './apiClient'

function displayLevel(level) {
  return `${level.charAt(0).toUpperCase()}${level.slice(1)}`
}

function formatDistance(metres) {
  return metres >= 1000 ? `${(metres / 1000).toFixed(1)} km` : `${metres} m`
}

function toNavigationSession(session) {
  return {
    ...session,
    remainingDistance: formatDistance(session.remainingDistanceMetres),
    sensoryLoad: displayLevel(session.sensoryLoad),
    crowdLevel: displayLevel(session.crowdLevel),
  }
}

function toAlternativeRoute(route) {
  return {
    id: route.id,
    name: route.name,
    remainingMinutes: route.durationMinutes,
    remainingDistance: formatDistance(route.distanceMetres),
    sensoryLoad: displayLevel(route.sensoryLoad),
    crowdLevel: displayLevel(route.crowdExposure),
    summary: route.summary,
  }
}

function toAlternativeRouteData(result) {
  const current = toAlternativeRoute(result.current)
  const alternative = toAlternativeRoute(result.alternative)
  const lowestExposure = toAlternativeRoute(result.lowestExposure)
  return {
    current,
    alternative: {
      ...alternative,
      additionalMinutes: Math.max(0, alternative.remainingMinutes - current.remainingMinutes),
    },
    lowestExposure,
    reason: result.reason,
  }
}

export async function startNavigation(journeyId, routeId) {
  if (!useMockApi) {
    const result = await apiRequest('/navigation/start', {
      method: 'POST',
      body: JSON.stringify({ journeyId, routeId }),
    })
    return toNavigationSession(result)
  }
  return Promise.resolve({
    id: 'mock-navigation-session',
    selectedRouteId: routeId,
    ...cloneData(mockNavigationSession),
  })
}

export async function getAlternativeRoutes(sessionId) {
  if (!useMockApi) return toAlternativeRouteData(await apiRequest(`/navigation/${sessionId}/alternative-route`))
  return Promise.resolve(cloneData(mockAlternativeRoutes))
}

export async function refreshNavigationConditions(sessionId) {
  if (!useMockApi) {
    const session = await apiRequest(`/navigation/${sessionId}`)
    const conditions = await apiRequest(`/routes/${session.selectedRouteId}/conditions`)
    const refreshed = {
      ...session,
      sensoryLoad: conditions.sensoryLoad,
      crowdLevel: conditions.crowdLevel,
      updatedAt: conditions.updatedAt,
    }
    return { ...toNavigationSession(refreshed), updatedAtLabel: 'Updated just now' }
  }
  return Promise.resolve({ updatedAtLabel: 'Updated just now' })
}

export async function updateNavigationLocation(sessionId, location) {
  if (!useMockApi) {
    const result = await apiRequest(`/navigation/${sessionId}/location`, {
      method: 'POST',
      body: JSON.stringify(location),
    })
    return toNavigationSession(result)
  }
  return Promise.resolve(null)
}

export async function acceptAlternativeRoute(sessionId, routeId) {
  if (!useMockApi) {
    const result = await apiRequest(`/navigation/${sessionId}/accept-alternative`, {
      method: 'POST',
      body: JSON.stringify({ routeId }),
    })
    return toNavigationSession(result)
  }
  return Promise.resolve(null)
}

export async function keepCurrentRoute(sessionId) {
  if (!useMockApi) await apiRequest(`/navigation/${sessionId}/keep-current`, { method: 'POST' })
}

export async function simulateCrowdAlert(sessionId) {
  if (!useMockApi) {
    const result = await apiRequest(`/navigation/${sessionId}/simulate-crowd`, { method: 'POST' })
    return toNavigationSession(result)
  }
  return null
}

export async function endNavigation(sessionId) {
  if (!useMockApi) return apiRequest(`/navigation/${sessionId}/end`, { method: 'POST' })
  return Promise.resolve(null)
}
