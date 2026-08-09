import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { useJourneyStore } from './journey'

describe('journey store', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('creates the documented route request payload', () => {
    const store = useJourneyStore()
    store.setOriginPlace({ name: 'Origin', latitude: -37.81, longitude: 144.96 })
    expect(store.routeRequest.origin.name).toBe('Origin')
    expect(store.routeRequest.preferredCrowdLevel).toBe('low')
  })
})
