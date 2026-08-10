import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('../services/routeService', () => ({
  planRoutes: vi.fn(),
  refreshRouteConditions: vi.fn().mockResolvedValue({
    sensoryLoad: 'High',
    exposure: 'High crowd exposure',
    updatedAtLabel: 'Updated just now',
  }),
}))

import { useRoutesStore } from './routes'

describe('routes store', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('applies refreshed backend conditions to the selected route card', async () => {
    const store = useRoutesStore()
    store.items = [{ id: 'calmest', sensoryLoad: 'Low', exposure: 'Low crowd exposure' }]
    store.selectedRouteId = 'calmest'

    await store.refreshConditions()

    expect(store.items[0].sensoryLoad).toBe('High')
    expect(store.items[0].exposure).toBe('High crowd exposure')
    expect(store.updatedAtLabel).toBe('Updated just now')
  })
})
