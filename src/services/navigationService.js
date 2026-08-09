import { mockAlternativeRoutes, mockNavigationSession } from '../mocks/navigation'
import { cloneData } from '../utils/cloneData'
import { apiRequest, useMockApi } from './apiClient'

// Start a mock session using the same asynchronous boundary as the future API.
export async function startNavigation(routeId) {
  if (!useMockApi) return apiRequest('/navigation/start', { method: 'POST', body: JSON.stringify({ routeId }) })
  return Promise.resolve({
    id: 'mock-navigation-session',
    selectedRouteId: routeId,
    ...cloneData(mockNavigationSession),
  })
}

export async function getAlternativeRoutes(sessionId) {
  if (!useMockApi) return apiRequest(`/navigation/${sessionId}/alternative-route`)
  return Promise.resolve(cloneData(mockAlternativeRoutes))
}

export async function refreshNavigationConditions(sessionId) {
  if (!useMockApi) {
    const result = await apiRequest(`/navigation/${sessionId}`)
    return { ...result, updatedAtLabel: 'Updated just now' }
  }
  return Promise.resolve({ updatedAtLabel: 'Updated just now' })
}
