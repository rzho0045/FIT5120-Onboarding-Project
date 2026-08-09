import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

let planRoutes

describe('routeService', () => {
  beforeEach(async () => {
    vi.resetModules()
    vi.stubEnv('VITE_USE_MOCK_API', 'true')
    ;({ planRoutes } = await import('./routeService'))
  })

  afterEach(() => vi.unstubAllEnvs())

  it('returns independent route records in mock mode', async () => {
    const firstResult = await planRoutes({ origin: {}, destination: {} })
    const secondResult = await planRoutes({ origin: {}, destination: {} })
    expect(firstResult.journeyId).toBe('mock-journey')
    expect(firstResult.routes).toHaveLength(3)
    expect(firstResult.routes[0].recommended).toBe(true)
    expect(firstResult.routes).not.toBe(secondResult.routes)
  })
})
