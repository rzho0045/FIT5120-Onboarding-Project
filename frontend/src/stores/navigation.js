import { defineStore } from 'pinia'
import { mockAlternativeRoutes, mockNavigationSession } from '../mocks/navigation'
import { getAlternativeRoutes, refreshNavigationConditions, startNavigation } from '../services/navigationService'
import { cloneData } from '../utils/cloneData'

// Store the active navigation session and alternative-route calculation.
export const useNavigationStore = defineStore('navigation', {
  state: () => ({
    // Seed demo state so direct route visits render before an API call completes.
    session: { id: 'mock-navigation-session', ...cloneData(mockNavigationSession) },
    alternatives: cloneData(mockAlternativeRoutes),
    updatedAtLabel: 'Updated 1 minute ago',
    loading: false,
    error: '',
  }),
  actions: {
    async begin(routeId) {
      this.loading = true
      try {
        this.session = await startNavigation(routeId)
      } finally {
        this.loading = false
      }
    },
    async loadAlternatives() {
      this.alternatives = await getAlternativeRoutes(this.session?.id)
    },
    async refreshConditions() {
      const result = await refreshNavigationConditions(this.session?.id)
      this.updatedAtLabel = result.updatedAtLabel
    },
    simulateHighCrowd() {
      if (!this.session) return
      this.session.crowdLevel = 'High'
      this.session.sensoryLoad = 'High'
    },
  },
})
