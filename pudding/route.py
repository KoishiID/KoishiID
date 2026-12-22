"""Plan disjoint deliveries; the cart stays under the middle of each three-week window."""

from dataclasses import dataclass
from functools import lru_cache
from math import ceil, pi, sin

from contributions import Day

FLIGHT = 18
INTERVAL = 15
READY = 7
LAND = 142
FRAME_MS = 50


@dataclass(frozen=True)
class Drop:
    column: int
    row: int
    day: Day
    launch: int

    @property
    def arrival(self):
        return self.launch + FLIGHT


@dataclass(frozen=True)
class Pickup:
    center_column: int
    drops: tuple[Drop, ...]

    @property
    def pickup_range(self):
        return range(self.center_column - 1, self.center_column + 2)

    @property
    def x(self):
        return 32 + 8 * self.center_column

    @property
    def last_tick(self):
        return max(drop.arrival for drop in self.drops) + 10


def plan_route(days: list[Day]) -> list[Pickup]:
    """Minimize stops, then overlapping columns, then off-center high-level days."""
    weeks = [[] for _ in range(max(3, ceil(len(days) / 7)))]
    for i, day in enumerate(days):
        if day.count:
            column, row = divmod(i, 7)
            weeks[column].append((row, day))

    @lru_cache(None)
    def best_route(first):
        left = next((i for i in range(first, len(weeks)) if weeks[i]), None)
        if left is None:
            return 0, 0, 0, ()
        choices = []
        for center in range(max(1, left - 1), min(left + 1, len(weeks) - 2) + 1):
            stops, overlap, cost, tail = best_route(center + 2)
            distance = sum(
                day.level**2
                for col in range(left, center + 2)
                if col != center
                for _, day in weeks[col]
            )
            choices.append(
                (
                    1 + stops,
                    overlap + max(0, first - center + 1),
                    cost + distance,
                    (center,) + tail,
                )
            )
        return min(choices)

    pickups = []
    # Edge windows may overlap. Assign each column to its first stop only.
    first = 0
    for center in best_route(0)[3]:
        drops = []
        for column in range(max(first, center - 1), center + 2):
            for wave, (row, day) in enumerate(reversed(weeks[column])):
                drops.append(Drop(column, row, day, READY + wave * INTERVAL))
        pickups.append(
            Pickup(center, tuple(sorted(drops, key=lambda drop: drop.launch)))
        )
        first = center + 2
    return pickups


def timeline(
    pickups: list[Pickup], *, compact: bool = False
) -> list[tuple[int, int, int]]:
    """Return (stop index, tick, cart x); negative ticks are travel frames."""
    frames = []
    previous = -20
    for i, pickup in enumerate(pickups):
        travel = max(7, ceil((pickup.x - previous) / 6))
        for step in range(0, travel, 3 if compact else 1):
            t = step / travel
            eased = t * t * (3 - 2 * t)
            frames.append((i, -1, round(previous + (pickup.x - previous) * eased)))
        if compact:
            # Keep the landing frame so the score changes on impact.
            ticks = {0, pickup.last_tick - 5}
            for drop in pickup.drops:
                ticks.update(
                    (drop.launch, drop.launch + 7, drop.launch + 13, drop.arrival)
                )
            frames.extend((i, tick, pickup.x) for tick in sorted(ticks))
        else:
            frames.extend((i, tick, pickup.x) for tick in range(pickup.last_tick + 1))
        previous = pickup.x
    for x in range(previous, 533, 12 if compact else 4):
        frames.append((len(pickups), -1, x))
    return frames


def position(drop: Drop, pickup: Pickup, age: int) -> tuple[int, int]:
    t = age / FLIGHT
    lane = drop.column - pickup.center_column
    x = pickup.x + lane * (8 * (1 - t) + 6 * t + 26 * sin(pi * t))
    start = 44 + 8 * drop.row
    y = start + (LAND - start) * t * t - 9 * sin(pi * t)
    return round(x), round(y)
