import { formatTime } from '../lib/format'
import type { Checkpoint, RoutePlan } from '../types'
import { RiskBadge } from './RiskBadge'

interface Props {
  route: RoutePlan
  onFocus: (checkpoint: Checkpoint) => void
}

export function CheckpointTable({ route, onFocus }: Props) {
  return (
    <section className="checkpoints">
      <h3>
        Route {route.id} checkpoints <span className="muted">({route.checkpoints.length})</span>
      </h3>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Mile</th>
              <th>ETA</th>
              <th>Wind</th>
              <th>Rain</th>
              <th>Snow</th>
              <th>Risk</th>
            </tr>
          </thead>
          <tbody>
            {route.checkpoints.map((checkpoint) => (
              <tr
                key={checkpoint.mile}
                onClick={() => onFocus(checkpoint)}
                title={checkpoint.reason}
              >
                <td>{Math.round(checkpoint.mile)}</td>
                <td>{formatTime(checkpoint.eta)}</td>
                <td>{Math.round(checkpoint.wind_mph)} mph</td>
                <td>{checkpoint.rain_in.toFixed(2)}"</td>
                <td>{checkpoint.snow_in.toFixed(2)}"</td>
                <td>
                  <RiskBadge risk={checkpoint.risk} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
