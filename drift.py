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

"""Drift — 一只小船漂过海岸线，昼夜 20 分钟一轮。"""
import os
import sys
import time

import biomes
import scenes
from engine import Canvas, CLEAR, HIDE_CURSOR, HOME, SHOW_CURSOR, setup_console
from world import DAY_SECONDS, World

FPS = 30.0
MEDIA = ("media/bgm.mp3", "media/bgm.wav")


def find_media():
    for path in MEDIA:
        if os.path.exists(path):
            return path
    return None


def clear_screen():
    if os.name == "nt":
        os.system("cls")
    else:
        sys.stdout.write(CLEAR)


def start_offset():
    """Begin the day at whatever hour it actually is right now."""
    now = time.localtime()
    hour = now.tm_hour + now.tm_min / 60.0 + now.tm_sec / 3600.0
    return ((hour - 6.0) % 24.0) / 24.0 * DAY_SECONDS


def main():
    setup_console()
    try:
        import keyboard
        has_keys = True
    except Exception:
        has_keys = False

    path = find_media()
    playback = None
    if path:
        try:
            from just_playback import Playback
            playback = Playback()
            playback.load_file(path)
        except Exception as exc:
            print("could not open %s: %s" % (path, exc))
            playback = None

    seed = None
    if "--seed" in sys.argv:
        seed = int(sys.argv[sys.argv.index("--seed") + 1])
    strip = biomes.Strip(seed)

    clear_screen()
    sys.stdout.write(HOME)
    print("Drift - 20 分钟一天，从当前时刻开始")
    print("p 暂停   l 单曲循环   按住 q 退出")
    print("\nworld seed %d   (rerun with --seed %d for this one)" % (strip.seed, strip.seed))
    if playback is None:
        print("\n[无音频] 把 bgm.mp3 放进 media/ 即可")
    time.sleep(2.6)

    loop = True
    if playback is not None:
        playback.loop_at_end(loop)
        playback.play()

    canvas = Canvas(80, 24)
    world = World()

    sys.stdout.write(CLEAR + HIDE_CURSOR)
    sys.stdout.flush()

    offset = start_offset()
    elapsed = 0.0
    paused = False
    last = time.time()
    quit_hold = 0.0
    flag = {}

    try:
        while True:
            now = time.time()
            dt = now - last
            last = now
            if not paused:
                elapsed += dt

            t_day = (offset + elapsed) % DAY_SECONDS
            world.step(elapsed, dt if not paused else 0.0, strip.width)

            if has_keys:
                try:
                    if keyboard.is_pressed("q"):
                        quit_hold += dt
                        if quit_hold >= 0.45:
                            break
                    else:
                        quit_hold = 0.0

                    if keyboard.is_pressed("p") and not flag.get("p"):
                        flag["p"] = True
                        paused = not paused
                        if playback is not None:
                            playback.resume() if playback.paused else playback.pause()
                    elif not keyboard.is_pressed("p"):
                        flag["p"] = False

                    if keyboard.is_pressed("l") and not flag.get("l"):
                        flag["l"] = True
                        loop = not loop
                        if playback is not None:
                            playback.loop_at_end(loop)
                    elif not keyboard.is_pressed("l"):
                        flag["l"] = False
                except Exception:
                    has_keys = False

            scenes.render_frame(canvas, world, strip, t_day)
            sys.stdout.write(canvas.frame())
            sys.stdout.flush()

            rest = (1.0 / FPS) - (time.time() - now)
            if rest > 0:
                time.sleep(rest)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(SHOW_CURSOR + CLEAR + HOME)
        sys.stdout.flush()
        if playback is not None:
            try:
                playback.stop()
            except Exception:
                pass


if __name__ == "__main__":
    main()
