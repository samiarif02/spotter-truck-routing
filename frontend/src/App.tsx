import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ApiError, planTrip } from './api'
import { ForecastControls } from './components/ForecastControls'
import { Legend } from './components/Legend'
import { ResultsPanel } from './components/ResultsPanel'
import { TripForm } from './components/TripForm'
import { TripMap } from './components/TripMap'
import { formatMiles, formatTime } from './lib/format'
import { mileAtTime } from './lib/geometry'
import type { HeatMetric } from './lib/risk'
import type { Checkpoint, PlanRequest, TripPlan } from './types'

const PLAY_STEP_MS = 700

export default function App() {
  const [plan, setPlan] = useState<TripPlan | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [selectedRouteId, setSelectedRouteId] = useState<string | null>(null)
  const [hour, setHour] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [metric, setMetric] = useState<HeatMetric>('risk')
  const [focus, setFocus] = useState<Checkpoint | null>(null)
  const pending = useRef<AbortController | null>(null)

  const maxHour = plan ? plan.corridor.hours - 1 : 0

  const handleSubmit = useCallback(async (request: PlanRequest) => {
    pending.current?.abort()
    const controller = new AbortController()
    pending.current = controller
    setLoading(true)
    setError('')
    setPlaying(false)
    try {
      const result = await planTrip(request, controller.signal)
      setPlan(result)
      setSelectedRouteId(result.recommended_route_id)
      setHour(0)
      setFocus(null)
    } catch (err) {
      if (controller.signal.aborted) return
      setError(err instanceof ApiError ? err.message : 'Something went wrong. Please try again.')
    } finally {
      if (pending.current === controller) setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!playing) return
    const timer = window.setTimeout(() => {
      const next = Math.min(hour + 1, maxHour)
      setHour(next)
      if (next >= maxHour) setPlaying(false)
    }, PLAY_STEP_MS)
    return () => window.clearTimeout(timer)
  }, [playing, hour, maxHour])

  const selectedRoute = plan?.routes.find((route) => route.id === selectedRouteId) ?? null
  const time = plan ? Date.parse(plan.corridor.start) + hour * 3600_000 : 0
  const truckMile = useMemo(
    () => (selectedRoute ? mileAtTime(selectedRoute.checkpoints, time) : null),
    [selectedRoute, time],
  )

  let truckStatus = ''
  if (plan && selectedRoute && truckMile !== null) {
    if (time < Date.parse(plan.departure)) {
      truckStatus = `Truck leaves at ${formatTime(plan.departure)}`
    } else if (truckMile >= selectedRoute.distance_miles) {
      truckStatus = `Truck has arrived on Route ${selectedRoute.id}`
    } else {
      truckStatus = `Truck on Route ${selectedRoute.id}: ${formatMiles(truckMile)} of ${formatMiles(selectedRoute.distance_miles)}`
    }
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <header className="app-header">
          <h1>Weather-Aware Truck Routing</h1>
          <p className="muted">
            Three route options, scored on the forecast the truck will actually drive into.
          </p>
        </header>
        <TripForm loading={loading} onSubmit={handleSubmit} />
        {error && (
          <div className="error-box" role="alert">
            {error}
          </div>
        )}
        {plan && selectedRouteId && (
          <ResultsPanel
            plan={plan}
            selectedRouteId={selectedRouteId}
            onSelectRoute={setSelectedRouteId}
            onFocusCheckpoint={setFocus}
          />
        )}
      </aside>
      <main className="map-area">
        <TripMap
          plan={plan}
          selectedRouteId={selectedRouteId}
          onSelectRoute={setSelectedRouteId}
          hour={hour}
          metric={metric}
          truckMile={truckMile}
          focus={focus}
        />
        {loading && (
          <div className="map-loading" role="status">
            <span className="spinner" />
            Fetching routes and forecasts...
          </div>
        )}
        {plan && (
          <ForecastControls
            start={plan.corridor.start}
            maxHour={maxHour}
            hour={hour}
            onHourChange={(value) => {
              setPlaying(false)
              setHour(value)
            }}
            playing={playing}
            onTogglePlay={() => {
              if (!playing && hour >= maxHour) setHour(0)
              setPlaying(!playing)
            }}
            metric={metric}
            onMetricChange={setMetric}
            truckStatus={truckStatus}
          />
        )}
        <Legend metric={metric} />
      </main>
    </div>
  )
}
