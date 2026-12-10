export type RiskKey = 'low' | 'moderate' | 'high' | 'severe' | 'no_travel'

export type Interval = 10 | 25 | 50

export interface Place {
  label: string
  lat: number
  lon: number
}

export interface PlanRequest {
  origin: Place
  destination: Place
  departure: string
  load_weight_lb: number
  interval_miles: Interval
}

export interface Checkpoint {
  mile: number
  lat: number
  lon: number
  eta: string
  wind_mph: number
  rain_in: number
  snow_in: number
  risk: RiskKey
  reason: string
}

export interface RoutePlan {
  id: string
  summary: string
  distance_miles: number
  duration_seconds: number
  arrival: string
  average_risk: number
  worst_risk: RiskKey
  risk_miles: Record<RiskKey, number>
  geometry: [number, number][]
  checkpoints: Checkpoint[]
}

export interface CorridorCell {
  lat: number
  lon: number
  /** Risk level index per hour, 0 = Low ... 4 = No Travel. */
  risk: number[]
  wind: number[]
  rain: number[]
  snow: number[]
}

export interface Corridor {
  start: string
  hours: number
  lat_step: number
  lon_step: number
  cells: CorridorCell[]
}

export interface TripPlan {
  departure: string
  load_weight_lb: number
  interval_miles: Interval
  recommended_route_id: string
  recommendation_reasons: string[]
  warnings: string[]
  routes: RoutePlan[]
  corridor: Corridor
}
