import { defineStore } from 'pinia'
import { planRoutes, refreshRouteConditions } from '../services/routeService'

// Store planned routes and the user's selection across results and navigation.
export const useRoutesStore = defineStore('routes', {
  state: () => ({
    items: [],
    journeyId: '',
    selectedRouteId: '',
    updatedAtLabel: 'Updated 2 minutes ago',
    loading: false,
    error: '',
  }),
  getters: {
    selectedRoute: (state) => state.items.find((route) => route.id === state.selectedRouteId),
  },
  actions: {
    async loadRoutes(journeyRequest) {
      this.loading = true
      this.error = ''
      try {
        const result = await planRoutes(journeyRequest)
        this.journeyId = result.journeyId
        this.items = result.routes
      } catch (error) {
        this.error = 'Routes could not be loaded. Please try again.'
      } finally {
        this.loading = false
      }
    },
    selectRoute(routeId) {
      this.selectedRouteId = routeId
    },
    async refreshConditions() {
      // Refresh the selected route, or the recommended first result by default.
      const result = await refreshRouteConditions(this.selectedRouteId || this.items[0]?.id)
      this.updatedAtLabel = result.updatedAtLabel
    },
  },
})
