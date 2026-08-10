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
        this.error = error?.message || 'Routes could not be loaded. Please try again.'
      } finally {
        this.loading = false
      }
    },
    selectRoute(routeId) {
      this.selectedRouteId = routeId
    },
    async refreshConditions() {
      // Refresh the selected route, or the recommended first result by default.
      const routeId = this.selectedRouteId || this.items[0]?.id
      if (!routeId) return
      this.error = ''
      try {
        const result = await refreshRouteConditions(routeId)
        this.updatedAtLabel = result.updatedAtLabel
        const route = this.items.find((item) => item.id === routeId)
        if (route && result.sensoryLoad) {
          route.sensoryLoad = result.sensoryLoad
          route.exposure = result.exposure
        }
      } catch (error) {
        this.error = error?.message || 'Route conditions could not be refreshed.'
      }
    },
  },
})
