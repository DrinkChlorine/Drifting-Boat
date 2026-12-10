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

"""地形群系：启动时一次性烘焙成一条滚动的材质 id 条带。"""
import math
import random

from engine import vnoise

LAND_BOTTOM = 14        # last row of land; the sea starts on the next row
BIOME_W = 52

# ---- materials -----------------------------------------------------------
EMPTY = 0
GRASS = 1
DIRT = 2
STONE = 3
SAND = 4
SNOW = 5
ICE = 6
WOOD = 7
LEAVES = 8
SPRUCE = 9
CACTUS = 10
CHERRY = 11
TERRA = 12
TERRA2 = 13
SWAMP = 14
WATER = 15
DRY = 16
VINE = 17
COBBLE = 18
PALE = 19
ACACIA = 20

MAT_RGB = {
    EMPTY: None,
    GRASS: (106, 170, 64),
    DIRT: (134, 96, 67),
    STONE: (125, 125, 125),
    SAND: (219, 207, 163),
    SNOW: (238, 246, 252),
    ICE: (158, 200, 235),
    WOOD: (102, 76, 46),
    LEAVES: (62, 138, 58),
    SPRUCE: (44, 92, 60),
    CACTUS: (92, 150, 72),
    CHERRY: (238, 158, 190),
    TERRA: (150, 80, 55),
    TERRA2: (192, 112, 72),
    SWAMP: (82, 112, 72),
    WATER: (58, 104, 158),
    DRY: (152, 160, 82),
    VINE: (88, 132, 78),
    COBBLE: (110, 110, 110),
    PALE: (222, 228, 236),
    ACACIA: (112, 142, 56),
}

# how each material is drawn
MAT_CH = {
    EMPTY: " ", GRASS: "\u2593", DIRT: "\u2593", STONE: "\u2593",
    SAND: "\u2592", SNOW: "\u2593", ICE: "\u2592", WOOD: "\u2588",
    LEAVES: "\u2593", SPRUCE: "\u2593", CACTUS: "\u2588", CHERRY: "\u2593",
    TERRA: "\u2593", TERRA2: "\u2592", SWAMP: "\u2593", WATER: "\u2591",
    DRY: "\u2593", VINE: "\u2502", COBBLE: "\u2592", PALE: "\u2592",
    ACACIA: "\u2593",
}


def _rect(grid, x0, y0, w, h, mat):
    width = len(grid[0])
    for y in range(y0, y0 + h):
        if not (0 <= y <= LAND_BOTTOM):
            continue
        row = grid[y]
        for x in range(x0, x0 + w):
            if 0 <= x < width:
                row[x] = mat


def _ground(grid, rng, top_mat, sub_mat, base=0, amp=0.8, phase=None):
    width = len(grid[0])
    ph = rng.uniform(0, math.tau) if phase is None else phase
    ph2 = rng.uniform(0, math.tau)
    heights = []
    for x in range(width):
        h = base + amp * (math.sin(x * 0.11 + ph) * 0.6 + math.sin(x * 0.31 + ph2) * 0.4)
        heights.append(max(1, min(2, int(round(h)))))
    # keep the two ends level so biome seams are not a step
    heights[0] = heights[-1] = base
    for x, h in enumerate(heights):
        top = LAND_BOTTOM - h
        _rect(grid, x, top, 1, LAND_BOTTOM - top + 1, sub_mat)
        grid[top][x] = top_mat
    return heights


# ---- decorations ---------------------------------------------------------

def _oak(grid, x, top, rng, leaf=LEAVES, trunk_h=None):
    th = trunk_h or rng.randint(2, 3)
    _rect(grid, x, top - th, 1, th, WOOD)
    _rect(grid, x - 2, top - th - 1, 5, 2, leaf)
    _rect(grid, x - 2, top - th - 1, 1, 1, EMPTY)
    _rect(grid, x + 2, top - th - 1, 1, 1, EMPTY)


def _spruce(grid, x, top, rng):
    th = rng.randint(2, 3)
    _rect(grid, x, top - th, 1, th, WOOD)
    for i, half in enumerate((2, 1, 0)):
        _rect(grid, x - half, top - th - 1 - i, half * 2 + 1, 1, SPRUCE)


def _acacia(grid, x, top, rng):
    """Short trunk that leans one way, flat crown pushed out over that side."""
    th = rng.randint(1, 2)
    _rect(grid, x, top - th, 1, th, WOOD)
    side = rng.choice((-1, 1))                        # this tree leans left or right
    lean = top - th - 1
    _rect(grid, x + side, lean, 1, 1, WOOD)
    tip = lean - 1
    _rect(grid, x + side * 2, tip, 1, 1, WOOD)
    cy = tip - 1
    if side < 0:
        _rect(grid, x - 6, cy, 7, 1, ACACIA)          # broad umbrella, off to the left
        _rect(grid, x - 5, cy - 1, 5, 1, ACACIA)
    else:
        _rect(grid, x, cy, 7, 1, ACACIA)              # ... or off to the right
        _rect(grid, x + 1, cy - 1, 5, 1, ACACIA)


def _cactus(grid, x, top, rng):
    h = rng.randint(2, 4)
    _rect(grid, x, top - h, 1, h, CACTUS)


def _ice_spike(grid, x, top, rng):
    h = rng.randint(2, 4)
    for i in range(h):
        half = max(0, (h - i - 1) // 3)
        _rect(grid, x - half, top - i - 1, half * 2 + 1, 1, ICE)


def _vine(grid, x, top, rng):
    # hangs above the surface; it must never overwrite the grass row
    h = rng.randint(2, 5)
    _rect(grid, x, top - 1 - h, 1, h, VINE)


def _hang(grid, x, y0, y1, surface):
    """A vine hanging straight down; it stops at the surface, never over water."""
    width = len(grid[0])
    if not (0 <= x < width):
        return
    y1 = min(y1, surface - 1)
    for y in range(max(0, y0), min(len(grid), y1 + 1)):
        if grid[y][x] == WATER:
            break
        grid[y][x] = VINE


def _deadbush(grid, x, top, rng):
    _rect(grid, x, top - 1, 1, 1, WOOD)


# ---- biome table ---------------------------------------------------------
SPECS = {
    "ocean":     dict(empty=True),
    "coast":     dict(top=SAND, sub=SAND, decor=None),
    "plains":    dict(top=GRASS, sub=DIRT, decor=_oak, gap=(8, 14)),
    "forest":    dict(top=GRASS, sub=DIRT, decor=_oak, gap=(4, 7)),
    "taiga":     dict(top=SNOW, sub=PALE, decor=_spruce, gap=(5, 9)),
    "snowy":     dict(top=SNOW, sub=PALE, decor=_ice_spike, gap=(7, 13)),
    "desert":    dict(top=SAND, sub=SAND, decor=_cactus, gap=(6, 12)),
    "savanna":   dict(top=DRY, sub=DIRT, decor=_acacia, gap=(9, 15)),
    "jungle":    dict(top=GRASS, sub=DIRT, decor="jungle", gap=(3, 6)),
    "swamp":     dict(top=SWAMP, sub=DIRT, decor="swamp", gap=(7, 12), water=True),
    "badlands":  dict(top=TERRA2, sub=TERRA, decor=_deadbush, gap=(11, 17)),
    "cherry":    dict(top=GRASS, sub=DIRT, decor="cherry", gap=(6, 10)),
}


def _jungle(g, x, top, rng):
    th = 4
    _oak(g, x, top, rng, trunk_h=th)
    for dx in (-2, 2):
        if rng.random() < 0.7:
            _hang(g, x + dx, top - th + 1, top - th + rng.randint(1, 3), top)


def _swamp_tree(g, x, top, rng):
    th = rng.randint(2, 3)
    _oak(g, x, top, rng, trunk_h=th)
    for dx in (-2, 2):
        if rng.random() < 0.7:
            _hang(g, x + dx, top - th + 1, top - th + rng.randint(1, 3), top)


def _cherry(g, x, top, rng):
    _oak(g, x, top, rng, leaf=CHERRY)


DECOR = {"jungle": _jungle, "cherry": _cherry, "swamp": _swamp_tree}

# 每种装饰往左右最远伸几列：留够边距，树冠才不会被段边界切掉
DECOR_MARGIN = {
    _oak: 4, _spruce: 4, _ice_spike: 3, _cactus: 2, _deadbush: 2,
    _acacia: 8, _jungle: 4, _swamp_tree: 4, _cherry: 4,
}


# ---- 地形高度 -------------------------------------------------------------
# 高度样条：大陆性决定基准高度
# offset, erosion drives how jagged the surface is, weirdness biases peaks.

CONT_OFFSET = (
    (-1.000, -1.50),   # deep ocean floor
    (-0.455, -0.19),   # ocean
    (-0.190, -0.11),   # coast, at sea level
    (-0.110, 0.03),    # near inland
    (0.030, 0.30),     # inland
    (0.300, 1.00),     # far inland
)

ERO_FACTOR = (
    (-1.000, 1.00),    # no erosion: mountains
    (-0.780, 0.85),
    (-0.375, 0.55),
    (-0.050, 0.30),
    (0.450, 0.12),
    (1.000, 0.05),     # heavily eroded: flat
)

WEIRD_BIAS = (
    (-1.000, -0.55),
    (-0.300, -0.18),
    (0.000, 0.00),
    (0.300, 0.18),
    (1.000, 0.55),
)


def _spline(points, x):
    if x <= points[0][0]:
        return points[0][1]
    prev = points[0]
    for point in points[1:]:
        if x <= point[0]:
            span = point[0] - prev[0]
            k = 0.0 if span <= 0 else (x - prev[0]) / span
            return prev[1] + (point[1] - prev[1]) * k
        prev = point
    return points[-1][1]


def _fbm(x, seed, octaves=3):
    """1D fractal value noise in -1..1."""
    total = 0.0
    amp = 1.0
    freq = 1.0
    norm = 0.0
    for o in range(octaves):
        total += vnoise(x * freq, seed * 3.7 + o * 11.0, seed + o) * amp
        norm += amp
        amp *= 0.5
        freq *= 2.0
    return max(-1.0, min(1.0, (total / norm) * 2.0 - 1.0) * 1.95)


def sample_params(wx, seed=0):
    s0 = seed % 97
    # 加一点向上偏置：原始噪声约 40% 是海，参考值更接近 30%
    cont = max(-1.0, min(1.0, _fbm(wx * 0.0170, 1 + s0) + 0.12))
    return dict(
        continentalness=cont,
        erosion=_fbm(wx * 0.0072, 2 + s0),
        temperature=_fbm(wx * 0.0100, 3 + s0),
        humidity=_fbm(wx * 0.0115, 4 + s0),
        weirdness=_fbm(wx * 0.0155, 5 + s0),
    )


MAX_H = 6


def terrain_height(p, x, seed):
    """Rows of land above the waterline. Negative means below sea level."""
    off = _spline(CONT_OFFSET, p["continentalness"])
    rough = _spline(ERO_FACTOR, p["erosion"])
    bias = _spline(WEIRD_BIAS, p["weirdness"])
    n = vnoise(x * 0.042, seed * 0.013, seed % 89) * 2.0 - 1.0
    h = off * 3.6 + bias * 1.1 + n * rough * 2.2
    return int(round(h))


def classify(p):
    """陆地/海洋按大陆性断点划分。"""
    cont = p["continentalness"]
    temp = p["temperature"]
    hum = p["humidity"]
    ero = p["erosion"]
    weird = p["weirdness"]

    if cont < -0.19:
        return "ocean"
    if cont < -0.11:
        return "coast"

    # low erosion + temperate + damp is where cherry groves turn up
    if ero < -0.45 and -0.20 < temp < 0.35 and hum > 0.10:
        return "cherry"

    if temp < -0.45:
        return "snowy" if hum < 0.05 else "taiga"
    if temp < -0.15:
        return "taiga" if hum > -0.25 else "snowy"
    if temp < 0.25:
        if hum > 0.42:
            return "swamp"
        if hum > 0.05:
            return "forest"
        return "plains"
    if temp < 0.55:
        if hum < -0.25:
            return "savanna"
        if hum > 0.30:
            return "jungle"
        return "forest"
    if hum < -0.35:
        return "badlands" if weird > 0.0 else "desert"
    if hum > 0.35:
        return "jungle"
    return "savanna"


def _make(name, spec, seed, heights):
    rng = random.Random(seed)
    grid = [[EMPTY] * BIOME_W for _ in range(LAND_BOTTOM + 1)]
    if spec.get("empty"):
        return grid

    tops = []
    for x in range(BIOME_W):
        h = max(0, min(MAX_H, heights[x]))
        top = max(0, LAND_BOTTOM - h)
        tops.append(top)
        _rect(grid, x, top, 1, LAND_BOTTOM - top + 1, spec["sub"])
        grid[top][x] = spec["top"]

    if spec.get("water"):
        for x in range(BIOME_W):
            if rng.random() < 0.45:
                _rect(grid, x, tops[x], 1, 1, WATER)

    decor = spec.get("decor")
    if decor:
        if isinstance(decor, str):
            decor = DECOR[decor]
        gmin, gmax = spec.get("gap", (4, 8))
        margin = DECOR_MARGIN.get(decor, 3)
        x = rng.randint(margin, margin + 3)
        while x <= BIOME_W - 1 - margin:
            decor(grid, x, tops[x], rng)
            x += rng.randint(gmin, gmax)
    return grid


SEGMENTS = 20


class Strip:
    """The biomes laid end to end, chosen from the noise parameters.

    A random seed is drawn on every launch; pass one in to get the same world.
    """

    def __init__(self, seed=None):
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.build()

    def build(self):
        rng = random.Random(self.seed)
        width = SEGMENTS * BIOME_W

        params = [sample_params(c, self.seed) for c in range(width)]
        heights = [terrain_height(params[c], c, self.seed) for c in range(width)]

        names = [classify(params[i * BIOME_W]) for i in range(SEGMENTS)]

        is_land = [names[c // BIOME_W] != "ocean" for c in range(width)]

        # a shore has to rise out of the water instead of standing in it
        RAMP = 8
        for seg in range(SEGMENTS):
            if names[seg] == "ocean":
                continue
            left_ocean = names[seg - 1] == "ocean" if seg > 0 else names[-1] == "ocean"
            right_ocean = (names[seg + 1] == "ocean" if seg + 1 < SEGMENTS
                           else names[0] == "ocean")
            base_c = seg * BIOME_W
            if left_ocean:
                for k in range(RAMP):
                    c = base_c + k
                    heights[c] = min(heights[c], int(heights[c] * k / RAMP))
            if right_ocean:
                for k in range(RAMP):
                    c = base_c + BIOME_W - 1 - k
                    heights[c] = min(heights[c], int(heights[c] * k / RAMP))

        # limit the slope to one row per column, but only between two land
        # columns: an ocean neighbour is never drawn, so levelling against it
        # would just push the coast back up into a wall
        for _ in range(3):
            for c in range(1, width):
                if not (is_land[c] and is_land[c - 1]):
                    continue
                if heights[c] > heights[c - 1] + 1:
                    heights[c] = heights[c - 1] + 1
                elif heights[c] < heights[c - 1] - 1:
                    heights[c] = heights[c - 1] - 1
            for c in range(width - 2, -1, -1):
                if not (is_land[c] and is_land[c + 1]):
                    continue
                if heights[c] > heights[c + 1] + 1:
                    heights[c] = heights[c + 1] + 1
                elif heights[c] < heights[c + 1] - 1:
                    heights[c] = heights[c + 1] - 1

        cols = []
        self.plan = []
        for seg in range(SEGMENTS):
            name = names[seg]
            self.plan.append((name, params[seg * BIOME_W]))
            chunk = heights[seg * BIOME_W:(seg + 1) * BIOME_W]
            grid = _make(name, SPECS[name], rng.randrange(1 << 30), chunk)
            for x in range(BIOME_W):
                cols.append([grid[y][x] for y in range(LAND_BOTTOM + 1)])
        self.columns = cols
        self.heights = heights
        self.width = len(cols)

    def column(self, wx):
        return self.columns[int(wx) % self.width]
