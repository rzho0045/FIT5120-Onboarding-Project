import { mockRoutes } from '../mocks/routes'
import { cloneData } from '../utils/cloneData'
import { apiRequest, useMockApi } from './apiClient'

// Simulate the future route-planning API while preserving an async interface.
export async function planRoutes(journeyRequest) {
  // Keep the request argument visible because the backend will require it later.
  void journeyRequest
  if (!useMockApi) {
    const result = await apiRequest('/routes/plan', { method: 'POST', body: JSON.stringify(journeyRequest) })
    return result.routes
  }
  return Promise.resolve(cloneData(mockRoutes))
}

// Simulate a refresh endpoint that will eventually return a server timestamp.
export async function refreshRouteConditions(routeId) {
  if (!useMockApi) {
    const result = await apiRequest(`/routes/${routeId}/conditions`)
    return { ...result, updatedAtLabel: 'Updated just now' }
  }
  return Promise.resolve({ updatedAtLabel: 'Updated just now' })
}
