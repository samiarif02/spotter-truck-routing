import { formatPounds, formatTime } from '../lib/format'
import type { Checkpoint, TripPlan } from '../types'
import { CheckpointTable } from './CheckpointTable'
import { RouteCard } from './RouteCard'

interface Props {
  plan: TripPlan
  selectedRouteId: string
  onSelectRoute: (id: string) => void
  onFocusCheckpoint: (checkpoint: Checkpoint) => void
}

export function ResultsPanel({ plan, selectedRouteId, onSelectRoute, onFocusCheckpoint }: Props) {
  const selected = plan.routes.find((route) => route.id === selectedRouteId) ?? plan.routes[0]
  return (
    <div className="results">
      <section className="recommendation">
        <h2>Take Route {plan.recommended_route_id}</h2>
        <p className="muted">
          Leaving {formatTime(plan.departure)} with {formatPounds(plan.load_weight_lb)}, weather
          checked every {plan.interval_miles} miles.
        </p>
        <ul>
          {plan.recommendation_reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      </section>
      {plan.warnings.length > 0 && (
        <section className="warnings" role="status">
          {plan.warnings.map((warning) => (
            <p key={warning}>{warning}</p>
          ))}
        </section>
      )}
      <div className="route-cards">
        {plan.routes.map((route) => (
          <RouteCard
            key={route.id}
            route={route}
            recommended={route.id === plan.recommended_route_id}
            selected={route.id === selected.id}
            onSelect={onSelectRoute}
          />
        ))}
      </div>
      <CheckpointTable route={selected} onFocus={onFocusCheckpoint} />
    </div>
  )
}
