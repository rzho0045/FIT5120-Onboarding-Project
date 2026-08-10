import { describe, expect, it } from 'vitest'
import { planRoutes } from './routeService'

describe('routeService', () => {
  it('returns independent route records in mock mode', async () => {
    const firstResult = await planRoutes({ origin: {}, destination: {} })
    const secondResult = await planRoutes({ origin: {}, destination: {} })
    expect(firstResult).toHaveLength(3)
    expect(firstResult[0].recommended).toBe(true)
    expect(firstResult).not.toBe(secondResult)
  })
})
