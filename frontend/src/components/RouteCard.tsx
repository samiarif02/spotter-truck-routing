import { formatDuration, formatMiles, formatTime } from '../lib/format'
import { RISK_COLORS, RISK_LABELS, RISK_LEVELS } from '../lib/risk'
import type { RoutePlan } from '../types'
import { RiskBadge } from './RiskBadge'

interface Props {
  route: RoutePlan
  recommended: boolean
  selected: boolean
  onSelect: (id: string) => void
}

export function RouteCard({ route, recommended, selected, onSelect }: Props) {
  const classes = ['route-card', selected && 'selected', recommended && 'recommended']
  return (
    <button
      type="button"
      className={classes.filter(Boolean).join(' ')}
      onClick={() => onSelect(route.id)}
      aria-pressed={selected}
    >
      <div className="route-card-header">
        <strong>Route {route.id}</strong>
        {recommended && <span className="tag">Recommended</span>}
        <span className="route-worst">
          Worst: <RiskBadge risk={route.worst_risk} />
        </span>
      </div>
      {route.summary && <div className="route-summary">via {route.summary}</div>}
      <dl className="route-stats">
        <div>
          <dt>Distance</dt>
          <dd>{formatMiles(route.distance_miles)}</dd>
        </div>
        <div>
          <dt>Drive time</dt>
          <dd>{formatDuration(route.duration_seconds)}</dd>
        </div>
        <div>
          <dt>Arrives</dt>
          <dd>{formatTime(route.arrival)}</dd>
        </div>
        <div>
          <dt>Avg risk</dt>
          <dd>{route.average_risk.toFixed(2)}</dd>
        </div>
      </dl>
      <div className="risk-bar" aria-hidden="true">
        {RISK_LEVELS.map((level) =>
          route.risk_miles[level] > 0 ? (
            <span
              key={level}
              style={{
                flexGrow: route.risk_miles[level],
                backgroundColor: RISK_COLORS[level],
              }}
            />
          ) : null,
        )}
      </div>
      <ul className="risk-miles">
        {RISK_LEVELS.map((level) => (
          <li key={level} className={route.risk_miles[level] > 0 ? undefined : 'zero'}>
            <i style={{ backgroundColor: RISK_COLORS[level] }} />
            {RISK_LABELS[level]} {formatMiles(route.risk_miles[level])}
          </li>
        ))}
      </ul>
    </button>
  )
}
