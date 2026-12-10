import type { Checkpoint } from '../types'

const EARTH_RADIUS_MILES = 3958.8

export function haversineMiles(a: [number, number], b: [number, number]): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180
  const dLat = toRad(b[0] - a[0])
  const dLon = toRad(b[1] - a[1])
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(a[0])) * Math.cos(toRad(b[0])) * Math.sin(dLon / 2) ** 2
  return 2 * EARTH_RADIUS_MILES * Math.asin(Math.sqrt(h))
}

export function cumulativeMiles(path: [number, number][]): number[] {
  const totals = [0]
  for (let i = 1; i < path.length; i++) {
    totals.push(totals[i - 1] + haversineMiles(path[i - 1], path[i]))
  }
  return totals
}

/** Route mile the truck has reached at `time`, from the checkpoint ETAs. */
export function mileAtTime(checkpoints: Checkpoint[], time: number): number {
  const first = checkpoints[0]
  const last = checkpoints[checkpoints.length - 1]
  if (time <= Date.parse(first.eta)) return first.mile
  if (time >= Date.parse(last.eta)) return last.mile
  for (let i = 1; i < checkpoints.length; i++) {
    const end = Date.parse(checkpoints[i].eta)
    if (time <= end) {
      const start = Date.parse(checkpoints[i - 1].eta)
      const t = end === start ? 1 : (time - start) / (end - start)
      return checkpoints[i - 1].mile + (checkpoints[i].mile - checkpoints[i - 1].mile) * t
    }
  }
  return last.mile
}

/**
 * Point `mile` miles along the path. `routeMiles` is the routing service's length,
 * which differs slightly from the straight-segment length of the drawn path.
 */
export function pointAtMile(
  path: [number, number][],
  totals: number[],
  mile: number,
  routeMiles: number,
): [number, number] {
  const target = routeMiles > 0 ? (mile / routeMiles) * totals[totals.length - 1] : 0
  let low = 0
  let high = totals.length - 1
  while (low < high) {
    const middle = (low + high) >> 1
    if (totals[middle] < target) low = middle + 1
    else high = middle
  }
  if (low === 0) return path[0]
  const span = totals[low] - totals[low - 1]
  const t = span === 0 ? 0 : (target - totals[low - 1]) / span
  const [lat1, lon1] = path[low - 1]
  const [lat2, lon2] = path[low]
  return [lat1 + (lat2 - lat1) * t, lon1 + (lon2 - lon1) * t]
}
