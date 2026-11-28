from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from forecast import collection_priority, forecast_fill
from telemetry import COLLECTORS

CAPACITY = 100

INITIAL_LEVELS = (65, 15, 15)

STEP_MINUTES = 10

END_MINUTE = 120

ROUND_MINUTES = (30, 60, 90)

START = datetime(2026, 11, 27, 9, 40, tzinfo=timezone.utc)

STEADY = ((10, (7, 4, 3)),)

POST_RECESS = STEADY + ((20, (7, 22, 3)),)

PEAK = POST_RECESS + ((70, (7, 4, 3)),)

SLOWDOWN = POST_RECESS + ((40, (7, 2, 3)),)

SCENARIOS = (
    ("Steady rate", STEADY),
    ("Post-recess peak", PEAK),
    ("Slowdown after the peak", SLOWDOWN),
)

MATERIAL_NAMES = {"papel": "Paper", "plastico": "Plastic", "metal": "Metal"}

History = dict[str, list[tuple[datetime, int]]]
Disposal = tuple[int, tuple[int, int, int]]

@dataclass(frozen=True)
class Result:
    overflow: int
    collections: tuple[str, ...]

def disposal_sequence(phases: tuple[Disposal, ...]) -> tuple[Disposal, ...]:
    return tuple(
        (minute, next(volumes for start, volumes in reversed(phases) if start <= minute))
        for minute in range(STEP_MINUTES, END_MINUTE + 1, STEP_MINUTES)
    )

def fullest(history: History) -> str:
    return max(COLLECTORS, key=lambda collector: history[collector][-1][1])

def soonest_full(history: History) -> str:
    return min(
        COLLECTORS,
        key=lambda collector: collection_priority(forecast_fill(history[collector])),
    )

def simulate(
    disposals: tuple[Disposal, ...], choose_collector: Callable[[History], str]
) -> Result:
    levels = dict(zip(COLLECTORS, INITIAL_LEVELS, strict=True))
    history = {collector: [(START, level)] for collector, level in levels.items()}
    overflow = 0
    collections = []

    for minute, volumes in disposals:
        measured_at = START + timedelta(minutes=minute)
        for collector, volume in zip(COLLECTORS, volumes, strict=True):
            incoming_level = levels[collector] + volume
            overflow += max(0, incoming_level - CAPACITY)
            levels[collector] = min(CAPACITY, incoming_level)
            history[collector].append((measured_at, levels[collector]))

        if minute in ROUND_MINUTES:
            chosen = choose_collector(history)
            collections.append(chosen)
            levels[chosen] = 0
            history[chosen] = [(measured_at, 0)]

    return Result(overflow, tuple(collections))

def main():
    print("Capacity: 100 simulated units per bin. Readings every 10 minutes.")
    print("Initial units: Paper 65, Plastic 15, Metal 15. Simulation ends at minute 120.")
    print("Rounds at minutes 30, 60 and 90, after recording that interval's disposals.")
    print("Final tie-break order: Paper, Plastic, Metal.")
    for scenario, phases in SCENARIOS:
        disposals = disposal_sequence(phases)
        print(f"\n### {scenario}\n")
        print("| Strategy | Overflow (units) | Rounds served | Collection order |")
        print("| --- | ---: | ---: | --- |")
        for label, choose in (("Current fill level", fullest), ("Forecast time", soonest_full)):
            result = simulate(disposals, choose)
            order = " → ".join(MATERIAL_NAMES[collector] for collector in result.collections)
            print(f"| {label} | {result.overflow} | {len(result.collections)} | {order} |")

if __name__ == "__main__":
    main()
