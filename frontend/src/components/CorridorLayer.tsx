import L from 'leaflet'
import { useEffect, useRef } from 'react'
import { useMap } from 'react-leaflet'
import { formatTime } from '../lib/format'
import { heatStyle, RISK_LABELS, RISK_LEVELS, type HeatMetric } from '../lib/risk'
import type { Corridor, CorridorCell } from '../types'

interface Props {
  corridor: Corridor
  hour: number
  metric: HeatMetric
}

const PANE = 'heat'

/**
 * Draws the forecast grid as one canvas of rectangles. The rectangles are built
 * once per plan; moving the slider only restyles them, so there is no network
 * traffic and no layer churn while sliding.
 */
export function CorridorLayer({ corridor, hour, metric }: Props) {
  const map = useMap()
  const rectangles = useRef<L.Rectangle[]>([])
  const currentHour = useRef(hour)

  useEffect(() => {
    currentHour.current = hour
  }, [hour])

  useEffect(() => {
    if (!map.getPane(PANE)) {
      const pane = map.createPane(PANE)
      pane.style.zIndex = '350'
      pane.style.pointerEvents = 'none'
    }
    const renderer = L.canvas({ pane: PANE })
    const halfLat = corridor.lat_step / 2
    const halfLon = corridor.lon_step / 2
    rectangles.current = corridor.cells.map((cell) =>
      L.rectangle(
        [
          [cell.lat - halfLat, cell.lon - halfLon],
          [cell.lat + halfLat, cell.lon + halfLon],
        ],
        { renderer, stroke: false, fillOpacity: 0, interactive: false },
      ),
    )
    const group = L.layerGroup(rectangles.current).addTo(map)

    const cellKey = (lat: number, lon: number) =>
      `${Math.floor(lat / corridor.lat_step)}:${Math.floor(lon / corridor.lon_step)}`
    const cells = new Map(corridor.cells.map((cell) => [cellKey(cell.lat, cell.lon), cell]))
    const showCell = (event: L.LeafletMouseEvent) => {
      const cell = cells.get(cellKey(event.latlng.lat, event.latlng.lng))
      if (!cell) return
      L.popup()
        .setLatLng(event.latlng)
        .setContent(cellPopup(cell, currentHour.current, corridor.start))
        .openOn(map)
    }
    map.on('click', showCell)

    return () => {
      map.off('click', showCell)
      group.remove()
      renderer.remove()
      rectangles.current = []
    }
  }, [corridor, map])

  useEffect(() => {
    corridor.cells.forEach((cell, index) => {
      const { color, opacity } = heatStyle(cell, hour, metric)
      rectangles.current[index]?.setStyle({ fillColor: color, fillOpacity: opacity })
    })
  }, [corridor, hour, metric])

  return null
}

function cellPopup(cell: CorridorCell, hour: number, start: string): string {
  const time = new Date(Date.parse(start) + hour * 3600_000)
  const risk = RISK_LEVELS[cell.risk[hour]]
  return `
    <div class="cell-popup">
      <strong>Forecast for ${formatTime(time)}</strong>
      <div>Wind ${cell.wind[hour].toFixed(1)} mph</div>
      <div>Rain ${cell.rain[hour].toFixed(2)} in/hr</div>
      <div>Snow ${cell.snow[hour].toFixed(2)} in/hr</div>
      <div>Risk for this load: <b>${RISK_LABELS[risk]}</b></div>
    </div>`
}
