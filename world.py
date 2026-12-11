# Drift
# Copyright (C) 2026 DrinkChlorine
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""Day clock, sky palette, sea state and the things that drift past."""
import math
import random

from engine import clamp, lerp

DAY_SECONDS = 1200.0      # 20-minute cycle (fast)
DAY_REAL = 86400.0        # 24-hour cycle (wall clock)

# The sky/sea boundary is expressed as a fraction of the terminal height
# rather than a fixed row. The previous constants HORIZON = 14 and
# SEA_TOP = 15 pinned the sky to 14 rows and the sun's arc to 11 rows
# regardless of the window size, so any resize skewed the composition.
HORIZON_FRAC = 0.58       # horizon line, as a fraction of total height
SKY_TOP_FRAC = 0.06       # headroom at the top so the sun never clips


def horizon_of(h):
    """Row index of the horizon; the land mass rests on this row."""
    return max(4, min(h - 3, int(round(h * HORIZON_FRAC))))


def sea_top_of(h):
    """First row of water, immediately below the horizon."""
    return horizon_of(h) + 1

# (hour, zenith rgb, horizon rgb)
SKY = [
    (0.0, (5, 8, 26), (12, 16, 40)),
    (4.0, (6, 9, 30), (18, 20, 48)),
    (5.0, (14, 14, 42), (60, 45, 72)),
    (6.0, (40, 48, 96), (205, 112, 78)),
    (7.0, (62, 104, 172), (186, 164, 168)),
    (9.0, (72, 132, 212), (152, 192, 226)),
    (12.0, (80, 150, 232), (172, 206, 236)),
    (15.0, (76, 142, 218), (166, 198, 228)),
    (17.0, (66, 112, 182), (214, 152, 112)),
    (18.0, (46, 62, 112), (232, 112, 62)),
    (19.0, (20, 26, 62), (122, 62, 62)),
    (20.0, (8, 10, 34), (32, 26, 56)),
    (22.0, (5, 7, 26), (12, 14, 38)),
    (24.0, (5, 8, 26), (12, 16, 40)),
]

# (hour, brightness, tint)
LIGHT = [
    (0.0, 0.19, (0.62, 0.70, 1.00)),
    (5.0, 0.20, (0.75, 0.72, 0.95)),
    (6.0, 0.55, (1.10, 0.86, 0.78)),
    (7.0, 0.88, (1.02, 0.98, 0.96)),
    (9.0, 1.00, (1.00, 1.00, 1.00)),
    (15.0, 1.00, (1.00, 1.00, 1.00)),
    (17.0, 0.92, (1.06, 0.96, 0.90)),
    (18.0, 0.62, (1.18, 0.82, 0.70)),
    (19.0, 0.36, (0.95, 0.78, 0.86)),
    (20.0, 0.22, (0.72, 0.74, 0.98)),
    (24.0, 0.19, (0.62, 0.70, 1.00)),
]


def _bracket(table, hour):
    """Return (a, b, k) for a wrapped hourly table."""
    hour = hour % 24.0
    prev = table[-1]
    for point in table:
        if hour < point[0]:
            span = point[0] - prev[0]
            k = 0.0 if span <= 0 else (hour - prev[0]) / span
            return prev, point, k
        prev = point
    return table[-2], table[-1], 1.0


def sky_at(hour):
    a, b, k = _bracket(SKY, hour)
    zen = tuple(lerp(a[1][i], b[1][i], k) for i in range(3))
    hor = tuple(lerp(a[2][i], b[2][i], k) for i in range(3))
    return zen, hor


def light_at(hour):
    a, b, k = _bracket(LIGHT, hour)
    level = lerp(a[1], b[1], k)
    tint = tuple(lerp(a[2][i], b[2][i], k) for i in range(3))
    return level, tint


def hour_of(t_day, day_len=DAY_SECONDS):
    """t_day: seconds into the cycle; 0 == 06:00."""
    return (6.0 + (t_day / day_len) * 24.0) % 24.0


def sun_pos(t_day, w, h, day_len=DAY_SECONDS):
    """Square sun by day, square moon by night. Returns (x, y, is_sun, up).

    The arc height is derived from the horizon row, so the body rises from
    the horizon and peaks just below the top edge at any terminal size. The
    previous implementation used a fixed amplitude of 11 rows, which
    flattened the arc against the horizon on taller windows.
    """
    u = (t_day % day_len) / day_len                  # 0 = sunrise
    if u < 0.5:
        p = u * 2.0
        is_sun = True
    else:
        p = (u - 0.5) * 2.0
        is_sun = False
    hz = horizon_of(h)
    arc = max(3.0, (hz - 1.0) - h * SKY_TOP_FRAC)    # vertical room available
    x = lerp(-6.0, w + 6.0, p)
    y = hz - 1.0 - math.sin(math.pi * p) * arc
    up = math.sin(math.pi * p) > -0.05
    return x, y, is_sun, up


class Star:
    __slots__ = ("x", "y", "phase", "mag", "speed")

    def __init__(self, rng, w, horizon):
        # Stars are confined to the sky: the upper bound is the horizon row,
        # not the full height. Using h - 4 placed roughly half of them under
        # the water, where the sea surface then painted over them.
        self.x = rng.uniform(0, w)
        self.y = rng.uniform(0.0, max(1.0, horizon - 1.0))
        self.phase = rng.uniform(0, math.tau)
        self.mag = rng.random() ** 2.0 * 0.9 + 0.1
        self.speed = rng.uniform(0.5, 2.0)


class Cloud:
    __slots__ = ("x", "y", "w", "h", "speed")

    def __init__(self, rng, w, horizon):
        # Vertical placement is proportional to the horizon row. The old
        # fixed range of rows 1..7 ignored the terminal height entirely.
        self.w = rng.randint(5, max(6, w // 14))
        self.h = rng.choice((1, 2))
        self.x = rng.uniform(-self.w, w)
        top = max(1, int(horizon * 0.62))
        self.y = rng.randint(1, max(1, top))
        self.speed = rng.uniform(0.35, 0.9)


class World:
    def __init__(self, w=80, h=24, seed=1190):
        self.w = w
        self.h = h
        self.rng = random.Random(seed)
        self.seed = seed
        self._populate()
        self.scroll = 0.0
        self.t = 0.0
        self.bob = 0.0
        self.heave = 0.0         # -1..1, vertical offset, eased toward a target
        self.heave_target = 0.0
        self.heave_next = 0.0    # time of the next target
        self.scroll_speed = 2.4

    # Counts scale with the drawing area, so a wide window is not left with
    # a sparse scatter of stars.
    def _star_count(self):
        return max(40, int(self.w * self.h * 0.047))

    def _cloud_count(self):
        return max(3, int(round(self.w / 16.0)))

    def _populate(self):
        hz = horizon_of(self.h)
        self.stars = [Star(self.rng, self.w, hz) for _ in range(self._star_count())]
        self.clouds = [Cloud(self.rng, self.w, hz) for _ in range(self._cloud_count())]

    def resize(self, w, h):
        """Repopulate stars and clouds for the new bounds, keeping scroll and
        clock state intact. Returns True when the size actually changed."""
        if (w, h) == (self.w, self.h):
            return False
        self.w, self.h = w, h
        self._populate()
        return True

    def step(self, t, dt, strip_width):
        self.t = t
        self.scroll = (self.scroll + self.scroll_speed * dt) % strip_width
        self.bob += dt

        # The swell is irregular: pick an unpredictable target now and then and
        # ease toward it, rather than tracing a steady sine.
        if self.bob >= self.heave_next and dt > 0.0:
            self.heave_target = self.rng.uniform(-1.0, 1.0)
            self.heave_next = self.bob + self.rng.uniform(1.1, 2.8)
        self.heave += (self.heave_target - self.heave) * min(1.0, dt * 2.4)

        for cl in self.clouds:
            cl.x += cl.speed * dt
            if cl.x > self.w + 2:
                cl.x = -cl.w - self.rng.uniform(0, 10)
                # Re-entry height follows the horizon too, rather than a
                # fixed range of rows.
                top = max(1, int(horizon_of(self.h) * 0.62))
                cl.y = self.rng.randint(1, max(1, top))
