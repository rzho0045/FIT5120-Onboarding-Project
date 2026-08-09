import { defineStore } from 'pinia'
import { defaultJourney } from '../mocks/journey'

// Store journey inputs because they are displayed again on the results page.
export const useJourneyStore = defineStore('journey', {
  state: () => ({ ...defaultJourney, originPlace: null, destinationPlace: null }),
  getters: {
    // Produce the payload expected by the route-planning service.
    routeRequest: (state) => ({
      origin: state.originPlace || { name: state.startingPoint },
      destination: state.destinationPlace || { name: state.destination },
      preferredCrowdLevel: state.crowdLevel,
      routePriority: state.routePriority,
    }),
  },
  actions: {
    setOriginPlace(place) { this.originPlace = place },
    setDestinationPlace(place) { this.destinationPlace = place },
  },
})
