from datetime import UTC, timedelta

from django.utils import timezone
from rest_framework import serializers

from .geo import haversine_km, simplify

MAX_DAYS_AHEAD = 7
MAX_LOAD_LB = 80_000
# About 20 m. The full geometry is still used for distances and checkpoints;
# the map only needs enough points to draw the road.
LINE_TOLERANCE_DEG = 0.0002


class PlaceSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    label = serializers.CharField(max_length=200, required=False, allow_blank=True)


class PlanRequestSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure = serializers.DateTimeField()
    load_weight_lb = serializers.IntegerField(min_value=0, max_value=MAX_LOAD_LB)
    interval_miles = serializers.ChoiceField(choices=[10, 25, 50])

    def validate_departure(self, value):
        now = timezone.now()
        if value < now - timedelta(hours=1):
            raise serializers.ValidationError("This time is in the past.")
        if value > now + timedelta(days=MAX_DAYS_AHEAD):
            raise serializers.ValidationError(
                f"Must be within the next {MAX_DAYS_AHEAD} days, "
                "the range of a reliable hourly forecast."
            )
        return value.astimezone(UTC)

    def validate(self, data):
        origin, destination = data["origin"], data["destination"]
        if (
            haversine_km((origin["lat"], origin["lon"]), (destination["lat"], destination["lon"]))
            < 1
        ):
            raise serializers.ValidationError(
                {"destination": "Must be a different place from the origin."}
            )
        return data


def serialize_plan(trip):
    return {
        "departure": trip.departure.isoformat(),
        "load_weight_lb": trip.load_lb,
        "interval_miles": trip.interval_miles,
        "recommended_route_id": trip.recommended.id,
        "recommendation_reasons": trip.reasons,
        "warnings": trip.warnings,
        "routes": [serialize_route(plan) for plan in trip.routes],
        "corridor": serialize_corridor(trip.corridor),
    }


def serialize_route(plan):
    return {
        "id": plan.id,
        "summary": plan.route.summary,
        "distance_miles": round(plan.distance_miles, 1),
        "duration_seconds": round(plan.duration_s),
        "arrival": plan.checkpoints[-1].eta.isoformat(),
        "average_risk": round(plan.average_risk, 2),
        "worst_risk": plan.worst_risk.key,
        "risk_miles": {level.key: round(value, 1) for level, value in plan.risk_miles.items()},
        "geometry": [
            [round(lat, 5), round(lon, 5)]
            for lat, lon in simplify(plan.route.coordinates, LINE_TOLERANCE_DEG)
        ],
        "checkpoints": [
            {
                "mile": round(point.checkpoint.mile, 1),
                "lat": round(point.checkpoint.lat, 5),
                "lon": round(point.checkpoint.lon, 5),
                "eta": point.eta.isoformat(),
                "wind_mph": point.wind_mph,
                "rain_in": point.rain_in,
                "snow_in": point.snow_in,
                "risk": point.risk.key,
                "reason": point.reason,
            }
            for point in plan.checkpoints
        ],
    }


def serialize_corridor(corridor):
    return {
        "start": corridor.start.isoformat(),
        "hours": corridor.hours,
        "lat_step": corridor.lat_step,
        "lon_step": corridor.lon_step,
        "cells": [
            {
                "lat": cell.lat,
                "lon": cell.lon,
                "risk": cell.risk,
                "wind": cell.wind_mph,
                "rain": cell.rain_in,
                "snow": cell.snow_in,
            }
            for cell in corridor.cells
        ],
    }
