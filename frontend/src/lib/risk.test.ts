import { describe, expect, it } from 'vitest'
import type { CorridorCell } from '../types'
import { bandPosition, heatStyle, mixHex, RISK_COLORS } from './risk'

describe('bandPosition', () => {
  const wind = [0, 25, 35, 45, 55]

  it('places values between breakpoints', () => {
    expect(bandPosition(0, wind)).toBe(0)
    expect(bandPosition(30, wind)).toBe(1.5)
    expect(bandPosition(45, wind)).toBe(3)
  })

  it('caps at the last band', () => {
    expect(bandPosition(80, wind)).toBe(4)
  })
})

describe('mixHex', () => {
  it('blends two colours', () => {
    expect(mixHex('#000000', '#ffffff', 0.5)).toBe('#808080')
    expect(mixHex('#2f9e5b', '#d52f2f', 0)).toBe('#2f9e5b')
  })
})

describe('heatStyle', () => {
  const cell: CorridorCell = {
    lat: 40,
    lon: -100,
    risk: [0, 3],
    wind: [5, 50],
    rain: [0, 0],
    snow: [0, 0],
  }

  it('uses the risk colour for the hour', () => {
    expect(heatStyle(cell, 1, 'risk').color).toBe(RISK_COLORS.severe)
  })

  it('gets more opaque as the weather gets worse', () => {
    expect(heatStyle(cell, 1, 'wind').opacity).toBeGreaterThan(heatStyle(cell, 0, 'wind').opacity)
  })
})
