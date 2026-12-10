import { formatTime } from '../lib/format'
import { HEAT_METRICS, type HeatMetric } from '../lib/risk'

interface Props {
  start: string
  maxHour: number
  hour: number
  onHourChange: (hour: number) => void
  playing: boolean
  onTogglePlay: () => void
  metric: HeatMetric
  onMetricChange: (metric: HeatMetric) => void
  truckStatus: string
}

const TICKS = [0, 12, 24, 36, 48]

export function ForecastControls({
  start,
  maxHour,
  hour,
  onHourChange,
  playing,
  onTogglePlay,
  metric,
  onMetricChange,
  truckStatus,
}: Props) {
  const time = new Date(Date.parse(start) + hour * 3600_000)
  return (
    <div className="forecast-controls">
      <div className="forecast-row">
        <button
          type="button"
          className="play-button"
          onClick={onTogglePlay}
          aria-label={playing ? 'Pause forecast' : 'Play forecast'}
        >
          {playing ? 'Pause' : 'Play'}
        </button>
        <div className="forecast-time">
          <strong>{formatTime(time)}</strong>
          <span className="muted">+{hour} h</span>
        </div>
        <div className="segmented" role="radiogroup" aria-label="Heatmap shows">
          {HEAT_METRICS.map((option) => (
            <button
              key={option.value}
              type="button"
              role="radio"
              aria-checked={metric === option.value}
              className={metric === option.value ? 'active' : undefined}
              onClick={() => onMetricChange(option.value)}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>
      <input
        type="range"
        min={0}
        max={maxHour}
        step={1}
        value={hour}
        onChange={(event) => onHourChange(Number(event.target.value))}
        aria-label="Forecast hour"
      />
      <div className="ticks" aria-hidden="true">
        {TICKS.map((tick) => (
          <span key={tick}>{tick} h</span>
        ))}
      </div>
      <div className="truck-status">{truckStatus}</div>
    </div>
  )
}
