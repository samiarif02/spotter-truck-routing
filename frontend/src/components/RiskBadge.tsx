import { RISK_COLORS, RISK_LABELS } from '../lib/risk'
import type { RiskKey } from '../types'

export function RiskBadge({ risk }: { risk: RiskKey }) {
  return (
    <span className={`risk-badge risk-${risk}`} style={{ backgroundColor: RISK_COLORS[risk] }}>
      {RISK_LABELS[risk]}
    </span>
  )
}
