import type { CorridorCell, RiskKey } from '../types'

export const RISK_LEVELS: RiskKey[] = ['low', 'moderate', 'high', 'severe', 'no_travel']

export const RISK_LABELS: Record<RiskKey, string> = {
  low: 'Low',
  moderate: 'Moderate',
  high: 'High',
  severe: 'Severe',
  no_travel: 'No Travel',
}

export const RISK_COLORS: Record<RiskKey, string> = {
  low: '#2f9e5b',
  moderate: '#e0b100',
  high: '#ef7a12',
  severe: '#d52f2f',
  no_travel: '#6d1b7b',
}

export type HeatMetric = 'risk' | 'wind' | 'rain' | 'snow'

export const HEAT_METRICS: { value: HeatMetric; label: string }[] = [
  { value: 'risk', label: 'Risk' },
  { value: 'wind', label: 'Wind' },
  { value: 'rain', label: 'Rain' },
  { value: 'snow', label: 'Snow' },
]

// Only used to colour the raw-weather views. They share the risk table's
// breakpoints so a colour means the same thing whichever view is on.
export const BREAKPOINTS: Record<Exclude<HeatMetric, 'risk'>, number[]> = {
  wind: [0, 25, 35, 45, 55],
  rain: [0, 0.1, 0.25, 0.5, 1],
  snow: [0, 0.5, 1, 2, 3],
}

const RISK_OPACITY = [0.12, 0.4, 0.5, 0.58, 0.65]

export interface HeatStyle {
  color: string
  opacity: number
}

export function heatStyle(cell: CorridorCell, hour: number, metric: HeatMetric): HeatStyle {
  if (metric === 'risk') {
    const level = cell.risk[hour]
    return { color: RISK_COLORS[RISK_LEVELS[level]], opacity: RISK_OPACITY[level] }
  }
  const position = bandPosition(cell[metric][hour], BREAKPOINTS[metric])
  const lower = Math.floor(position)
  const upper = Math.min(lower + 1, RISK_LEVELS.length - 1)
  return {
    color: mixHex(
      RISK_COLORS[RISK_LEVELS[lower]],
      RISK_COLORS[RISK_LEVELS[upper]],
      position - lower,
    ),
    opacity: 0.08 + Math.min(position / 2, 1) * 0.5,
  }
}

/** Where a value sits on the breakpoints: 0 at the first, 1 at the second and so on. */
export function bandPosition(value: number, breakpoints: number[]): number {
  const last = breakpoints.length - 1
  if (value >= breakpoints[last]) return last
  for (let i = 0; i < last; i++) {
    if (value < breakpoints[i + 1]) {
      return i + (value - breakpoints[i]) / (breakpoints[i + 1] - breakpoints[i])
    }
  }
  return last
}

export function mixHex(from: string, to: string, t: number): string {
  const a = parseInt(from.slice(1), 16)
  const b = parseInt(to.slice(1), 16)
  const channel = (shift: number) => {
    const start = (a >> shift) & 255
    const end = (b >> shift) & 255
    return Math.round(start + (end - start) * t)
  }
  const mixed = (channel(16) << 16) | (channel(8) << 8) | channel(0)
  return `#${mixed.toString(16).padStart(6, '0')}`
}
