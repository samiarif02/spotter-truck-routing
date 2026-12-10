import type { Place, PlanRequest, TripPlan } from './types'

const API_URL = import.meta.env.VITE_API_URL ?? ''

const FIELD_LABELS: Record<string, string> = {
  origin: 'Origin',
  destination: 'Destination',
  departure: 'Departure',
  load_weight_lb: 'Load weight',
  interval_miles: 'Checkpoint interval',
}

export class ApiError extends Error {}

export function searchPlaces(query: string, signal?: AbortSignal): Promise<Place[]> {
  return request(`/api/geocode/?q=${encodeURIComponent(query)}`, { signal })
}

export function planTrip(body: PlanRequest, signal?: AbortSignal): Promise<TripPlan> {
  return request('/api/plan/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
}

async function request<T>(path: string, init: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(API_URL + path, init)
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError('Could not reach the server. Check your connection and try again.')
  }
  const body = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(errorMessage(body, response.status))
  return body as T
}

export function errorMessage(body: unknown, status: number): string {
  if (body && typeof body === 'object') {
    if ('detail' in body && typeof body.detail === 'string') return body.detail
    const messages = Object.entries(body).map(
      ([field, value]) => `${FIELD_LABELS[field] ?? field}: ${flatten(value).join(' ')}`,
    )
    if (messages.length > 0) return messages.join('\n')
  }
  return `Request failed (HTTP ${status}).`
}

function flatten(value: unknown): string[] {
  if (typeof value === 'string') return [value]
  if (Array.isArray(value)) return value.flatMap(flatten)
  if (value && typeof value === 'object') return Object.values(value).flatMap(flatten)
  return []
}
