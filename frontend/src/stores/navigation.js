import { defineStore } from 'pinia'
import { mockAlternativeRoutes, mockNavigationSession } from '../mocks/navigation'
import {
  acceptAlternativeRoute,
  endNavigation,
  getAlternativeRoutes,
  keepCurrentRoute,
  refreshNavigationConditions,
  simulateCrowdAlert,
  startNavigation,
  updateNavigationLocation,
} from '../services/navigationService'
import { cloneData } from '../utils/cloneData'
import { useMockApi } from '../services/apiClient'

// Store the active navigation session and alternative-route calculation.
export const useNavigationStore = defineStore('navigation', {
  state: () => ({
    session: useMockApi ? { id: 'mock-navigation-session', ...cloneData(mockNavigationSession) } : null,
    alternatives: useMockApi ? cloneData(mockAlternativeRoutes) : null,
    updatedAtLabel: 'Updated 1 minute ago',
    loading: false,
    error: '',
  }),
  actions: {
    async begin(journeyId, routeId) {
      this.loading = true
      this.error = ''
      try {
        this.session = await startNavigation(journeyId, routeId)
      } catch (error) {
        this.error = error?.message || 'Navigation could not be started.'
        throw error
      } finally {
        this.loading = false
      }
    },
    async loadAlternatives() {
      if (!this.session?.id) return
      this.error = ''
      try {
        this.alternatives = await getAlternativeRoutes(this.session.id)
      } catch (error) {
        this.error = error?.message || 'Alternative routes could not be loaded.'
        throw error
      }
    },
    async refreshConditions() {
      if (!this.session?.id) return
      try {
        const result = await refreshNavigationConditions(this.session.id)
        const { updatedAtLabel, ...session } = result
        this.session = session
        this.updatedAtLabel = updatedAtLabel
        this.error = ''
      } catch (error) {
        this.error = error?.message || 'Live conditions could not be refreshed.'
      }
    },
    async updateCurrentLocation(location) {
      if (!this.session?.id) return
      try {
        const updated = await updateNavigationLocation(this.session.id, location)
        if (updated) this.session = updated
        this.updatedAtLabel = 'Updated just now'
        this.error = ''
      } catch (error) {
        this.error = error?.message || 'Your live location could not be updated.'
      }
    },
    async acceptAlternative(routeId) {
      const session = await acceptAlternativeRoute(this.session?.id, routeId)
      if (session) this.session = session
    },
    async keepCurrent() {
      await keepCurrentRoute(this.session?.id)
    },
    async end() {
      if (!this.session?.id) return null
      const result = await endNavigation(this.session.id)
      this.$reset()
      return result
    },
    async simulateHighCrowd() {
      if (!this.session) return
      const updated = await simulateCrowdAlert(this.session.id)
      if (updated) {
        this.session = updated
      } else {
        this.session.crowdLevel = 'High'
        this.session.sensoryLoad = 'High'
      }
    },
  },
})
