import { BREAKPOINTS, RISK_COLORS, RISK_LABELS, RISK_LEVELS, type HeatMetric } from '../lib/risk'

const UNITS = { wind: 'mph', rain: 'in/hr', snow: 'in/hr' }

export function Legend({ metric }: { metric: HeatMetric }) {
  const gradient = `linear-gradient(to right, ${RISK_LEVELS.map((level) => RISK_COLORS[level]).join(', ')})`
  return (
    <div className="legend">
      <div className="legend-title">Risk level</div>
      <ul>
        {RISK_LEVELS.map((level) => (
          <li key={level}>
            <i style={{ backgroundColor: RISK_COLORS[level] }} />
            {RISK_LABELS[level]}
          </li>
        ))}
      </ul>
      {metric !== 'risk' && (
        <div className="legend-scale">
          <div className="legend-title">
            Heatmap: {metric} ({UNITS[metric]})
          </div>
          <div className="legend-gradient" style={{ background: gradient }} />
          <div className="legend-ticks">
            {BREAKPOINTS[metric].map((value) => (
              <span key={value}>{value}</span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
