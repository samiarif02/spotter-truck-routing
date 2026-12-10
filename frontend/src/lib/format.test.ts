import { describe, expect, it } from 'vitest'
import {
  formatDuration,
  formatMiles,
  formatPounds,
  nextFullHour,
  toLocalInputValue,
} from './format'

describe('formatDuration', () => {
  it('shows hours and minutes', () => {
    expect(formatDuration(5 * 3600 + 36 * 60)).toBe('5 h 36 min')
  })

  it('drops zero parts', () => {
    expect(formatDuration(45 * 60)).toBe('45 min')
    expect(formatDuration(2 * 3600)).toBe('2 h')
  })

  it('rounds to the nearest minute', () => {
    expect(formatDuration(3599)).toBe('1 h')
  })
})

describe('formatMiles and formatPounds', () => {
  it('rounds and groups thousands', () => {
    expect(formatMiles(1234.6)).toBe('1,235 mi')
    expect(formatPounds(35000)).toBe('35,000 lb')
  })
})

describe('datetime input helpers', () => {
  it('formats a local date for datetime-local inputs', () => {
    expect(toLocalInputValue(new Date(2026, 0, 5, 7, 3))).toBe('2026-01-05T07:03')
  })

  it('rounds up to the next full hour', () => {
    const next = nextFullHour(new Date(2026, 0, 5, 23, 20))
    expect(toLocalInputValue(next)).toBe('2026-01-06T00:00')
  })
})
