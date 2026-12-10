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

"""Tiny ANSI canvas renderer + math helpers for the terminal animation."""
import os
import sys
import math

# ---------------------------------------------------------------- console


def setup_console():
    """Enable ANSI escape handling on Windows and force UTF-8 output."""
    if os.name == "nt":
        try:
            import ctypes

            k = ctypes.windll.kernel32
            h = k.GetStdHandle(-11)
            mode = ctypes.c_uint32()
            k.GetConsoleMode(h, ctypes.byref(mode))
            # ENABLE_VIRTUAL_TERMINAL_PROCESSING
            k.SetConsoleMode(h, mode.value | 0x0004)
        except Exception:
            pass
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME = "\033[H"
CLEAR = "\033[2J"


def fg(n):
    return "\033[38;5;%dm" % n


# ---------------------------------------------------------------- math


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    if b == a:
        return 0.0 if x < a else 1.0
    t = clamp((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out(t):
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def ease_in(t):
    t = clamp(t, 0.0, 1.0)
    return t ** 3


def approach(cur, target, rate, dt):
    """Exponential approach, frame-rate independent."""
    if dt <= 0:
        return cur
    k = 1.0 - math.exp(-rate * dt)
    return cur + (target - cur) * k


# ---------------------------------------------------------------- noise


def _hash2(i, j, seed=0):
    n = (i * 374761393 + j * 668265263 + seed * 1442695040) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vnoise(x, y, seed=0):
    """Smooth 2D value noise in [0, 1]."""
    xi = math.floor(x)
    yi = math.floor(y)
    xf = x - xi
    yf = y - yi
    u = xf * xf * (3 - 2 * xf)
    v = yf * yf * (3 - 2 * yf)
    a = _hash2(int(xi), int(yi), seed)
    b = _hash2(int(xi) + 1, int(yi), seed)
    c = _hash2(int(xi), int(yi) + 1, seed)
    d = _hash2(int(xi) + 1, int(yi) + 1, seed)
    return lerp(lerp(a, b, u), lerp(c, d, u), v)


# ---------------------------------------------------------------- colour


_CUBE = (0, 95, 135, 175, 215, 255)


def idx_to_rgb(i):
    if 16 <= i <= 231:
        i -= 16
        return _CUBE[i // 36], _CUBE[(i % 36) // 6], _CUBE[i % 6]
    if 232 <= i <= 255:
        v = 8 + (i - 232) * 10
        return v, v, v
    # basic 16 colours: rough approximation, good enough for dimming
    return 128, 128, 128


def _quant(v):
    best, bd = 0, 999
    for k, lv in enumerate(_CUBE):
        d = abs(lv - v)
        if d < bd:
            bd, best = d, k
    return best


def rgb_to_idx(r, g, b):
    return 16 + _quant(r) * 36 + _quant(g) * 6 + _quant(b)


def grey(v):
    """Nearest index on the 232-255 greyscale ramp — never picks up a hue."""
    v = max(8, min(238, int(v)))
    return 232 + int(round((v - 8) / 10.0))


def mix_idx(a, b, t):
    """Blend two palette indices in RGB space (index lerp jumps around the cube)."""
    if t <= 0.0:
        return int(a)
    if t >= 1.0:
        return int(b)
    ar, ag, ab = idx_to_rgb(int(a))
    br, bg, bb = idx_to_rgb(int(b))
    return rgb_to_idx(int(lerp(ar, br, t)), int(lerp(ag, bg, t)), int(lerp(ab, bb, t)))


_dim_cache = {}


def dim(idx, factor):
    """Scale a 256-colour index toward black by `factor` (0..1)."""
    if idx is None:
        return None
    idx = int(idx)
    if factor >= 0.995:
        return idx
    key = (idx, int(factor * 24))
    hit = _dim_cache.get(key)
    if hit is not None:
        return hit
    r, g, b = idx_to_rgb(idx)
    f = key[1] / 24.0
    out = rgb_to_idx(int(r * f), int(g * f), int(b * f))
    _dim_cache[key] = out
    return out


# ---------------------------------------------------------------- canvas


class Canvas:
    """Cells carry a glyph plus optional 24-bit foreground / background.

    Truecolor avoids the 256-colour cube's nasty habit of snapping a muted
    dusk purple to magenta, which matters a lot for a day/night cycle.
    """

    def __init__(self, w=80, h=24):
        self.w = w
        self.h = h
        self.ch = [[" "] * w for _ in range(h)]
        self.fg = [[None] * w for _ in range(h)]
        self.bg = [[None] * w for _ in range(h)]

    def clear(self):
        for y in range(self.h):
            row, col, back = self.ch[y], self.fg[y], self.bg[y]
            for x in range(self.w):
                row[x] = " "
                col[x] = None
                back[x] = None

    def put(self, x, y, ch, color=None, back=None):
        xi = int(x)
        yi = int(y)
        if 0 <= xi < self.w and 0 <= yi < self.h:
            self.ch[yi][xi] = ch
            if color is not None:
                self.fg[yi][xi] = color
            if back is not None:
                self.bg[yi][xi] = back

    def fill_row(self, y, color=None, back=None):
        if not (0 <= y < self.h):
            return
        for x in range(self.w):
            self.ch[y][x] = " "
            self.fg[y][x] = color
            self.bg[y][x] = back

    def text(self, x, y, s, color=None, spacing=0):
        cx = int(x)
        for ch in s:
            self.put(cx, y, ch, color)
            cx += 1 + spacing
        return cx

    def dim_all(self, factor):
        if factor >= 0.995:
            return
        for y in range(self.h):
            col, back = self.fg[y], self.bg[y]
            for x in range(self.w):
                if col[x] is not None:
                    c = col[x]
                    col[x] = (int(c[0] * factor), int(c[1] * factor), int(c[2] * factor))
                if back[x] is not None:
                    b = back[x]
                    back[x] = (int(b[0] * factor), int(b[1] * factor), int(b[2] * factor))

    def frame(self):
        parts = []
        for y in range(self.h):
            parts.append("\033[%d;1H" % (y + 1))
            cf = cb = None
            row_ch, row_fg, row_bg = self.ch[y], self.fg[y], self.bg[y]
            for x in range(self.w):
                ch = row_ch[x]
                f = row_fg[x]
                b = row_bg[x]
                if ch == " " and b is None and f == cf:
                    parts.append(" ")
                    continue
                if b != cb:
                    parts.append("\033[48;2;%d;%d;%dm" % b if b is not None else "\033[49m")
                    cb = b
                if f != cf:
                    parts.append("\033[38;2;%d;%d;%dm" % f if f is not None else "\033[39m")
                    cf = f
                parts.append(ch)
        return "".join(parts)
