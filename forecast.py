from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from math import fsum
from typing import Literal

RECENT_READINGS = 3

@dataclass(frozen=True)
class FillForecast:
    level: float | None
    rate: float | None
    minutes_to_full: float | None
    status: Literal["full", "forecast", "insufficient", "stable", "decreasing"]

def forecast_fill(
    readings: Iterable[tuple[datetime, float]],
    *,
    cycle_started_at: datetime | None = None,
) -> FillForecast:
    """Estimate fill rate in percentage points per minute from the current cycle."""
    recent = sorted(
        ((timestamp, float(level)) for timestamp, level in readings
         if cycle_started_at is None or timestamp >= cycle_started_at),
        key=lambda reading: reading[0],
    )[-RECENT_READINGS:]

    if not recent:
        return FillForecast(None, None, None, "insufficient")

    current_level = recent[-1][1]
    elapsed = [(timestamp - recent[0][0]).total_seconds() / 60
               for timestamp, _ in recent]
    mean_time = fsum(elapsed) / len(recent)
    mean_level = fsum(level for _, level in recent) / len(recent)
    variance = fsum((minute - mean_time) ** 2 for minute in elapsed)
    rate = None

    if variance:
        covariance = fsum(
            (minute - mean_time) * (level - mean_level)
            for minute, (_, level) in zip(elapsed, recent, strict=True)
        )
        rate = covariance / variance

    if current_level >= 100:
        return FillForecast(current_level, rate, 0.0, "full")

    if rate is None:
        return FillForecast(current_level, None, None, "insufficient")

    if rate == 0:
        return FillForecast(current_level, rate, None, "stable")

    if rate < 0:
        return FillForecast(current_level, rate, None, "decreasing")

    return FillForecast(current_level, rate, (100 - current_level) / rate, "forecast")

def collection_priority(forecast: FillForecast) -> tuple[int, float, float]:
    """Sort full bins first, then by forecast time, then by current fill level."""
    if forecast.level is None:
        return (3, 0.0, 0.0)

    if forecast.status == "full":
        return (0, 0.0, -forecast.level)

    if forecast.minutes_to_full is not None:
        return (1, forecast.minutes_to_full, -forecast.level)

    return (2, 0.0, -forecast.level)
