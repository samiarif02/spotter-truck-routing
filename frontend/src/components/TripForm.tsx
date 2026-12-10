import { useState } from 'react'
import { nextFullHour, toLocalInputValue } from '../lib/format'
import type { Interval, Place, PlanRequest } from '../types'
import { PlaceInput } from './PlaceInput'

interface Props {
  loading: boolean
  onSubmit: (request: PlanRequest) => void
}

const MAX_LOAD_LB = 80_000

const EXAMPLES: { origin: Place; destination: Place }[] = [
  {
    origin: { label: 'Denver, Colorado, US', lat: 39.7392, lon: -104.9903 },
    destination: { label: 'Salt Lake City, Utah, US', lat: 40.7608, lon: -111.891 },
  },
  {
    origin: { label: 'Chicago, Illinois, US', lat: 41.8781, lon: -87.6298 },
    destination: { label: 'St. Louis, Missouri, US', lat: 38.627, lon: -90.1994 },
  },
]

function cityName(place: Place) {
  return place.label.split(',')[0]
}

export function TripForm({ loading, onSubmit }: Props) {
  const [origin, setOrigin] = useState<Place | null>(null)
  const [destination, setDestination] = useState<Place | null>(null)
  const [departure, setDeparture] = useState(() => toLocalInputValue(nextFullHour()))
  const [load, setLoad] = useState('35000')
  const [interval, setCheckpointInterval] = useState<Interval>(25)
  const [problem, setProblem] = useState('')

  const [limits] = useState(() => {
    const now = new Date()
    return {
      min: toLocalInputValue(now),
      max: toLocalInputValue(new Date(now.getTime() + 7 * 24 * 3600_000)),
    }
  })

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    const loadLb = Number(load)
    if (!origin || !destination) {
      setProblem('Pick the origin and destination from the suggestions.')
    } else if (!Number.isInteger(loadLb) || loadLb < 0 || loadLb > MAX_LOAD_LB) {
      setProblem(
        `Load weight must be a whole number between 0 and ${MAX_LOAD_LB.toLocaleString('en-US')} lb.`,
      )
    } else if (!departure) {
      setProblem('Choose a departure time.')
    } else {
      setProblem('')
      onSubmit({
        origin,
        destination,
        departure: new Date(departure).toISOString(),
        load_weight_lb: loadLb,
        interval_miles: interval,
      })
    }
  }

  return (
    <form className="trip-form" onSubmit={handleSubmit} noValidate>
      <PlaceInput
        label="Origin"
        placeholder="City or address"
        value={origin}
        onChange={setOrigin}
      />
      <PlaceInput
        label="Destination"
        placeholder="City or address"
        value={destination}
        onChange={setDestination}
      />
      <p className="examples">
        Try:{' '}
        {EXAMPLES.map((example, index) => (
          <span key={example.origin.label}>
            {index > 0 && ' · '}
            <button
              type="button"
              className="link-button"
              onClick={() => {
                setOrigin(example.origin)
                setDestination(example.destination)
              }}
            >
              {cityName(example.origin)} to {cityName(example.destination)}
            </button>
          </span>
        ))}
      </p>
      <div className="field">
        <label htmlFor="departure">Departure</label>
        <input
          id="departure"
          type="datetime-local"
          value={departure}
          min={limits.min}
          max={limits.max}
          onChange={(event) => setDeparture(event.target.value)}
        />
      </div>
      <div className="field-row">
        <div className="field">
          <label htmlFor="load">Load weight (lb)</label>
          <input
            id="load"
            type="number"
            inputMode="numeric"
            min={0}
            max={MAX_LOAD_LB}
            step={500}
            value={load}
            onChange={(event) => setLoad(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="interval">Check weather every</label>
          <select
            id="interval"
            value={interval}
            onChange={(event) => setCheckpointInterval(Number(event.target.value) as Interval)}
          >
            <option value={10}>10 miles</option>
            <option value={25}>25 miles</option>
            <option value={50}>50 miles</option>
          </select>
        </div>
      </div>
      {problem && <p className="form-error">{problem}</p>}
      <button type="submit" className="primary" disabled={loading}>
        {loading ? 'Planning routes...' : 'Plan routes'}
      </button>
    </form>
  )
}
