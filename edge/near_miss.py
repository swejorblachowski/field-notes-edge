"""Small tracking rule. Depends on neither OpenCV nor YOLO."""

from dataclasses import dataclass
from math import hypot


@dataclass
class Track:
    id: int
    person: bool
    point: tuple[float, float]
    cell: int


@dataclass
class Pair:
    gap: float
    time: float
    streak: int = 0


class Counter:
    def __init__(self, grid, threshold, cooldown=5.0):
        self.counts = [0] * (grid * grid)
        self.threshold = threshold
        self.cooldown = cooldown
        self.previous = {}
        self.last_flag = {}

    def update(self, tracks, time):
        people = [track for track in tracks if track.person]
        vehicles = [track for track in tracks if not track.person]
        current = {}
        self.last_flag = {key: stamp for key, stamp in self.last_flag.items()
                          if time - stamp < self.cooldown}
        for person in people:
            for vehicle in vehicles:
                key = (person.id, vehicle.id)
                gap = hypot(person.point[0] - vehicle.point[0],
                            person.point[1] - vehicle.point[1])
                last = self.previous.get(key)
                streak = 0
                if last and 0 < time - last.time <= 1 and gap <= self.threshold:
                    if last.streak or gap < last.gap:
                        streak = last.streak + 1
                if streak == 2 and key not in self.last_flag:
                    self.counts[person.cell] += 1
                    self.last_flag[key] = time
                current[key] = Pair(gap, time, streak)
        # A missing pair resets its streak, but not the cooldown.
        self.previous = current
