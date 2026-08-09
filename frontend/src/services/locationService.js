import { mockLocations } from '../mocks/locations'
import { cloneData } from '../utils/cloneData'
import { apiRequest, useMockApi } from './apiClient'

// Search locally in mock mode and use the backend proxy in production mode.
export async function searchLocations(query) {
  if (!query.trim()) return []
  if (!useMockApi) return apiRequest(`/places/search?query=${encodeURIComponent(query)}`)
  const normalised = query.toLowerCase()
  return cloneData(mockLocations.filter((place) => `${place.name} ${place.address}`.toLowerCase().includes(normalised)))
}

export async function reverseGeocode(latitude, longitude) {
  if (!useMockApi) return apiRequest(`/places/reverse-geocode?lat=${latitude}&lng=${longitude}`)
  return { id: 'current-location', name: 'Current Location', address: `${latitude.toFixed(5)}, ${longitude.toFixed(5)}`, latitude, longitude, withinSupportedArea: true }
}
