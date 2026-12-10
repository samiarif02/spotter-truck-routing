import { describe, expect, it } from 'vitest'
import type { Checkpoint } from '../types'
import { cumulativeMiles, haversineMiles, mileAtTime, pointAtMile } from './geometry'

function checkpoint(mile: number, eta: string): Checkpoint {
  return { mile, eta, lat: 0, lon: 0, wind_mph: 0, rain_in: 0, snow_in: 0, risk: 'low', reason: '' }
}

const checkpoints = [
  checkpoint(0, '2026-01-05T08:00:00Z'),
  checkpoint(50, '2026-01-05T09:00:00Z'),
  checkpoint(80, '2026-01-05T10:00:00Z'),
]

describe('mileAtTime', () => {
  it('interpolates between checkpoint ETAs', () => {
    expect(mileAtTime(checkpoints, Date.parse('2026-01-05T08:30:00Z'))).toBe(25)
    expect(mileAtTime(checkpoints, Date.parse('2026-01-05T09:30:00Z'))).toBe(65)
  })

  it('stays at the ends outside the trip', () => {
    expect(mileAtTime(checkpoints, Date.parse('2026-01-05T07:00:00Z'))).toBe(0)
    expect(mileAtTime(checkpoints, Date.parse('2026-01-05T12:00:00Z'))).toBe(80)
  })
})

describe('pointAtMile', () => {
  const path: [number, number][] = [
    [40, -100],
    [41, -100],
    [42, -100],
  ]
  const totals = cumulativeMiles(path)

  it('measures the path', () => {
    expect(totals[2]).toBeCloseTo(2 * haversineMiles([40, -100], [41, -100]))
  })

  it('finds the point a share of the way along the route', () => {
    const [lat, lon] = pointAtMile(path, totals, 75, 100)
    expect(lat).toBeCloseTo(41.5)
    expect(lon).toBe(-100)
  })

  it('clamps to the start', () => {
    expect(pointAtMile(path, totals, 0, 100)).toEqual([40, -100])
  })
})
