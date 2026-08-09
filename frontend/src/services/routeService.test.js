import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

let planRoutes
let toRouteCard

describe('routeService', () => {
  beforeEach(async () => {
    vi.resetModules()
    vi.stubEnv('VITE_USE_MOCK_API', 'true')
    ;({ planRoutes, toRouteCard } = await import('./routeService'))
  })

  it('maps backend route fields and preserves GeoJSON', () => {
    const geometry = { type: 'LineString', coordinates: [[144.9671, -37.8183], [144.9652, -37.8098]] }
    const route = toRouteCard({
      id: 'calmest', name: 'Calmest Route', durationMinutes: 24, distanceMetres: 1800,
      sensoryLoad: 'low', crowdExposure: 'low', recommended: true,
      summary: 'Quiet streets', geometry, steps: [],
    })
    expect(route.duration).toBe(24)
    expect(route.distance).toBe('1.8 km')
    expect(route.sensoryLoad).toBe('Low')
    expect(route.geometry).toBe(geometry)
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
