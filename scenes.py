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

"""场景绘制：天空、太阳、地面条带、海面、小船。"""
import math

from biomes import EMPTY, LAND_BOTTOM, MAT_RGB
from engine import clamp, lerp
from world import (DAY_SECONDS, horizon_of, hour_of, light_at, sea_top_of,
                   sky_at, sun_pos)


def _mix(a, b, k):
    return (lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k))


def _clamp3(rgb):
    return (int(clamp(rgb[0], 0, 255)),
            int(clamp(rgb[1], 0, 255)),
            int(clamp(rgb[2], 0, 255)))


def _scale(rgb, level, tint=(1.0, 1.0, 1.0)):
    return _clamp3((rgb[0] * level * tint[0],
                    rgb[1] * level * tint[1],
                    rgb[2] * level * tint[2]))


def mat_color(mat, light, tint, haze):
    base = MAT_RGB[mat]
    if base is None:
        return None
    return _clamp3(_mix(_scale(base, light, tint), haze, 0.16))


# ---- sky -----------------------------------------------------------------

def draw_sky(c, zen, hor, hz):
    for y in range(hz + 1):
        k = (y / float(hz)) ** 1.5
        c.fill_row(y, None, _clamp3(_mix(zen, hor, k)))


def draw_stars(c, w, light):
    alpha = clamp((0.42 - light) / 0.30, 0.0, 1.0)
    if alpha <= 0.02:
        return
    for s in w.stars:
        tw = 0.55 + 0.45 * math.sin(w.t * s.speed + s.phase)
        m = s.mag * tw * alpha
        if m < 0.08:
            continue
        if m > 0.62:
            ch, col = "*", (255, 255, 255)
        elif m > 0.38:
            ch, col = "+", (196, 208, 235)
        else:
            ch, col = "\u00b7", (140, 156, 190)
        c.put(s.x, int(s.y), ch, col)


def draw_clouds(c, w, light, hor, hz):
    if light < 0.05:
        return
    base = _mix((236, 240, 246), hor, 0.30)
    col = _scale(base, 0.12 + 0.88 * light)
    for cl in w.clouds:
        for y in range(cl.y, cl.y + cl.h):
            for x in range(int(cl.x), int(cl.x) + cl.w):
                if 0 <= x < c.w and 0 <= y <= hz:
                    c.put(x, y, "\u2588", col)


def draw_sun(c, w, t_day, light, tint, day_len=DAY_SECONDS):
    x, y, is_sun, up = sun_pos(t_day, c.w, c.h, day_len)
    if not up:
        return
    hz = horizon_of(c.h)
    cx, cy = int(x), int(y)
    if is_sun:
        warm = clamp(1.0 - light * 1.15, 0.0, 1.0)
        core = _mix((255, 249, 205), (255, 158, 78), warm)
        halo = _scale(core, 0.42)
        for dy in range(-1, 4):
            for dx in range(-1, 7):
                if 0 <= cx + dx < c.w and 0 <= cy + dy <= hz:
                    if dx in (-1, 6) or dy in (-1, 3):
                        c.put(cx + dx, cy + dy, "\u00b7", halo)
        for dy in range(3):
            for dx in range(6):
                if 0 <= cx + dx < c.w and 0 <= cy + dy <= hz:
                    c.put(cx + dx, cy + dy, "\u2588", _clamp3(core))
    else:
        core = (216, 226, 244)
        halo = _scale(core, 0.35)
        for dx in range(-1, 5):
            for dy in range(-1, 3):
                if 0 <= cx + dx < c.w and 0 <= cy + dy <= hz:
                    if dx in (-1, 4) or dy in (-1, 2):
                        c.put(cx + dx, cy + dy, "\u00b7", halo)
        for dy in range(2):
            for dx in range(4):
                if 0 <= cx + dx < c.w and 0 <= cy + dy <= hz:
                    c.put(cx + dx, cy + dy, "\u2588", core)


# ---- land ----------------------------------------------------------------

def draw_land(c, w, strip, light, tint, haze, hz):
    # The terrain strip has a fixed height (LAND_BOTTOM + 1 rows) and cannot
    # be stretched, so it is aligned to the horizon instead: the strip's last
    # row lands on the horizon row, and any extra height becomes sky above
    # the land rather than a vertically scaled mountain. Indexing col[y]
    # directly, as the previous version did, ran past the end of the column
    # as soon as the horizon moved down.
    offset = hz - LAND_BOTTOM
    for x in range(c.w):
        col = strip.column(w.scroll + x)
        n = len(col)
        for y in range(max(0, offset), hz + 1):
            src = y - offset
            if src < 0 or src >= n:
                continue
            mat = col[src]
            if mat == EMPTY:
                continue
            c.put(x, y, "\u2588", mat_color(mat, light, tint, haze))


# ---- sea -----------------------------------------------------------------

def draw_sea(c, w, light, tint, hor, sun_x, sun_up):
    # water keeps its own colour: the sunset tint only half applies to it
    tint = tuple(1.0 + (t - 1.0) * 0.45 for t in tint)
    sea_top = sea_top_of(c.h)
    span = max(1, c.h - sea_top)
    for y in range(sea_top, c.h):
        depth = (y - sea_top) / float(span)
        base = _mix(hor, (30, 74, 132), 0.62 + 0.28 * depth)
        c.fill_row(y, None, _scale(base, 0.80 * light + 0.07, tint))

    # ripple lines: horizontal dashes that slide past, like a calm swell
    hi = _scale(_mix(hor, (206, 232, 252), 0.55), 0.26 + 0.74 * light, tint)
    for i, y in enumerate(range(sea_top + 1, c.h, 2)):
        period = 11 + i * 4
        shift = int(w.scroll * (1.0 + 0.35 * i)) % period
        for x in range(c.w):
            if (x + shift) % period < 2 + (i % 2):
                c.put(x, y, "\u2500", hi)

    if sun_up:
        cx = int(sun_x) + 2
        spark = _mix((255, 246, 200), hor, 0.30)
        for y in range(sea_top, c.h):
            depth = (y - sea_top) / float(span)
            width = 1.0 + depth * 3.2
            for dx in range(-int(width), int(width) + 1):
                x = cx + dx + int(round(math.sin(y * 1.7 + w.t * 1.4) * 1.2))
                if 0 <= x < c.w and (x + y * 3 + int(w.t * 6)) % 3 == 0:
                    c.put(x, y, "\u00b7", _scale(spark, 0.55 + 0.45 * light, tint))


# ---- boat ----------------------------------------------------------------

# a plain rectangular hull, with only the lowest row stepped in by two
HULL = (
    "\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588",
    "\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588\u2588",
    "  \u2588\u2588\u2588\u2588\u2588\u2588  ",
)


def draw_boat(c, w, light, tint):
    # Fore-and-aft sway stays a slow sine; the rise and fall is driven by
    # World.heave, which eases toward irregular targets.
    bx = 34 + int(round(math.sin(w.bob * 0.55) * 1.8))
    # The boat rides the top of the water: the previous version pinned it to
    # row 17, which happened to sit two rows below the old sea top of 15.
    # A hardcoded row would place the hull in the sky once the horizon moved,
    # so it is positioned relative to the water line instead.
    by = sea_top_of(c.h) + 2 + int(round(w.heave * 1.1))
    bx = max(0, min(c.w - len(HULL[0]), bx))
    by = max(sea_top_of(c.h), min(c.h - len(HULL), by))
    lit = 0.34 + 0.72 * light
    rim = _scale((178, 134, 86), lit, tint)
    hull = _scale((128, 94, 58), lit, tint)
    dark = _scale((84, 60, 36), lit, tint)

    for dy, line in enumerate(HULL):
        col = rim if dy == 0 else (hull if dy == 1 else dark)
        for dx, ch in enumerate(line):
            if ch != " ":
                c.put(bx + dx, by + dy, ch, col)

    foam = _scale((228, 242, 255), 0.30 + 0.65 * light, tint)
    for i in range(1, 8):
        x = bx - i
        if x < 0:
            break
        a = 1.0 - i / 8.0
        c.put(x, by + 2, "\u00b7", _scale(foam, a))
        if i % 2 == 0:
            c.put(x, by + 3, "\u00b7", _scale(foam, a * 0.55))


# ---- frame ---------------------------------------------------------------

def render_frame(c, w, strip, t_day, day_len=DAY_SECONDS):
    hour = hour_of(t_day, day_len)
    zen, hor = sky_at(hour)
    light, tint = light_at(hour)
    haze = _mix(hor, (255, 255, 255), 0.15)
    hz = horizon_of(c.h)

    c.clear()
    draw_sky(c, zen, hor, hz)
    draw_stars(c, w, light)
    draw_clouds(c, w, light, hor, hz)

    sun_x, _sun_y, _is_sun, sun_up = sun_pos(t_day, c.w, c.h, day_len)
    draw_sun(c, w, t_day, light, tint, day_len)
    draw_land(c, w, strip, light, tint, haze, hz)
    draw_sea(c, w, light, tint, hor, sun_x, sun_up)
    draw_boat(c, w, light, tint)
