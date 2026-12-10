import L from 'leaflet'
import { memo, useEffect, useMemo } from 'react'
import {
  CircleMarker,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  Tooltip,
  useMap,
} from 'react-leaflet'
import { formatMiles, formatTime } from '../lib/format'
import { cumulativeMiles, pointAtMile } from '../lib/geometry'
import { RISK_COLORS, type HeatMetric } from '../lib/risk'
import type { Checkpoint, RoutePlan, TripPlan } from '../types'
import { CorridorLayer } from './CorridorLayer'
import { RiskBadge } from './RiskBadge'

interface Props {
  plan: TripPlan | null
  selectedRouteId: string | null
  onSelectRoute: (id: string) => void
  hour: number
  metric: HeatMetric
  truckMile: number | null
  focus: Checkpoint | null
}

const US_CENTER: [number, number] = [39.5, -98.35]

const truckIcon = L.divIcon({
  className: 'truck-marker',
  html: '<span></span>',
  iconSize: [20, 20],
})

export function TripMap({
  plan,
  selectedRouteId,
  onSelectRoute,
  hour,
  metric,
  truckMile,
  focus,
}: Props) {
  const selected = plan?.routes.find((route) => route.id === selectedRouteId) ?? null
  return (
    <MapContainer center={US_CENTER} zoom={4} preferCanvas className="map">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {plan && (
        <>
          <FitToRoutes routes={plan.routes} />
          <CorridorLayer corridor={plan.corridor} hour={hour} metric={metric} />
          <RouteLines
            routes={plan.routes}
            selectedId={selectedRouteId}
            recommendedId={plan.recommended_route_id}
            onSelect={onSelectRoute}
          />
          <CheckpointMarkers routes={plan.routes} selectedId={selectedRouteId} />
        </>
      )}
      {selected && truckMile !== null && <TruckMarker route={selected} mile={truckMile} />}
      <FlyToCheckpoint checkpoint={focus} />
    </MapContainer>
  )
}

function FitToRoutes({ routes }: { routes: RoutePlan[] }) {
  const map = useMap()
  useEffect(() => {
    const bounds = L.latLngBounds(routes.flatMap((route) => route.geometry))
    // Leave room at the bottom for the forecast controls that sit over the map.
    map.fitBounds(bounds, { paddingTopLeft: [40, 40], paddingBottomRight: [40, 180] })
  }, [map, routes])
  return null
}

function FlyToCheckpoint({ checkpoint }: { checkpoint: Checkpoint | null }) {
  const map = useMap()
  useEffect(() => {
    if (checkpoint) map.flyTo([checkpoint.lat, checkpoint.lon], Math.max(map.getZoom(), 9))
  }, [map, checkpoint])
  return null
}

function selectedLast(routes: RoutePlan[], selectedId: string | null) {
  return [...routes].sort((a, b) => Number(a.id === selectedId) - Number(b.id === selectedId))
}

interface RouteLinesProps {
  routes: RoutePlan[]
  selectedId: string | null
  recommendedId: string
  onSelect: (id: string) => void
}

const RouteLines = memo(function RouteLines({
  routes,
  selectedId,
  recommendedId,
  onSelect,
}: RouteLinesProps) {
  return selectedLast(routes, selectedId).map((route) => {
    const selected = route.id === selectedId
    const label = `Route ${route.id}${route.id === recommendedId ? ' (recommended)' : ''}`
    return (
      <Polyline
        key={`${route.id}-${selected}`}
        positions={route.geometry}
        pathOptions={{
          color: selected ? '#1d4ed8' : '#64748b',
          weight: selected ? 6 : 4,
          opacity: selected ? 0.95 : 0.6,
        }}
        eventHandlers={{
          click: (event) => {
            L.DomEvent.stopPropagation(event)
            onSelect(route.id)
          },
        }}
      >
        <Tooltip sticky>
          {label} · {formatMiles(route.distance_miles)}
        </Tooltip>
      </Polyline>
    )
  })
})

const CheckpointMarkers = memo(function CheckpointMarkers({
  routes,
  selectedId,
}: {
  routes: RoutePlan[]
  selectedId: string | null
}) {
  return selectedLast(routes, selectedId).flatMap((route) => {
    const selected = route.id === selectedId
    return route.checkpoints.map((checkpoint) => (
      <CircleMarker
        key={`${route.id}-${checkpoint.mile}-${selected}`}
        center={[checkpoint.lat, checkpoint.lon]}
        radius={selected ? 6 : 3}
        pathOptions={{
          color: '#ffffff',
          weight: selected ? 2 : 1,
          fillColor: RISK_COLORS[checkpoint.risk],
          fillOpacity: selected ? 1 : 0.7,
        }}
        eventHandlers={{ click: (event) => L.DomEvent.stopPropagation(event) }}
      >
        <Popup>
          <CheckpointPopup routeId={route.id} checkpoint={checkpoint} />
        </Popup>
      </CircleMarker>
    ))
  })
})

function CheckpointPopup({ routeId, checkpoint }: { routeId: string; checkpoint: Checkpoint }) {
  return (
    <div className="checkpoint-popup">
      <div className="popup-title">
        <strong>
          Route {routeId} · mile {Math.round(checkpoint.mile)}
        </strong>
        <RiskBadge risk={checkpoint.risk} />
      </div>
      <div>ETA {formatTime(checkpoint.eta)}</div>
      <div>
        Wind {checkpoint.wind_mph.toFixed(1)} mph · Rain {checkpoint.rain_in.toFixed(2)} in/hr ·
        Snow {checkpoint.snow_in.toFixed(2)} in/hr
      </div>
      <div className="muted">{checkpoint.reason}</div>
    </div>
  )
}

function TruckMarker({ route, mile }: { route: RoutePlan; mile: number }) {
  const totals = useMemo(() => cumulativeMiles(route.geometry), [route])
  const position = pointAtMile(route.geometry, totals, mile, route.distance_miles)
  return <Marker position={position} icon={truckIcon} interactive={false} zIndexOffset={1000} />
}
