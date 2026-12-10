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


# ---- keys ----------------------------------------------------------------
# Only this console's own input queue is read, so a window without focus
# never gets a key press: nothing happens while the app is in the background.

def _read_keys_nt():
    import msvcrt
    out = []
    try:
        while msvcrt.kbhit():
            ch = msvcrt.getwch()
            if ch in ("\\x00", "\\xe0") and msvcrt.kbhit():
                msvcrt.getwch()          # arrow keys: eat the scan code
                continue
            out.append(ch.lower())
    except Exception:
        return []
    return out


def _read_keys_posix():
    import select
    out = []
    try:
        if os.tcgetpgrp(0) != os.getpgrp():
            return out
    except Exception:
        pass
    while select.select([sys.stdin], [], [], 0)[0]:
        ch = sys.stdin.read(1)
        if not ch:
            break
        out.append(ch.lower())
    return out


read_keys = _read_keys_nt if os.name == "nt" else _read_keys_posix


def enter_key_mode():
    """cbreak on POSIX so single keys arrive without pressing Enter."""
    if os.name == "nt":
        return None
    try:
        import termios
        import tty
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        tty.setcbreak(fd)
        return old
    except Exception:
        return None


def leave_key_mode(old):
    if old is None:
        return
    import termios
    try:
        termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old)
    except Exception:
        pass


def main():
    setup_console()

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
    print("p 暂停   l 单曲循环   q 退出   （窗口在前台时才响应）")
    print("\n世界种子 %d（重跑时加 --seed %d）" % (strip.seed, strip.seed))
    if playback is None:
        print("\n[无音频] 把 bgm.mp3 放进 media/ 即可")
    time.sleep(2.6)

    if playback is not None:
        playback.loop_at_end(True)
        playback.play()

    canvas = Canvas(80, 24)
    world = World()

    sys.stdout.write(CLEAR + HIDE_CURSOR)
    sys.stdout.flush()

    offset = start_offset()
    elapsed = 0.0
    last = time.time()
    paused = False
    loop = True
    old_term = enter_key_mode()

    try:
        while True:
            now = time.time()
            dt = now - last
            last = now
            if not paused:
                elapsed += dt

            t_day = (offset + elapsed) % DAY_SECONDS
            world.step(elapsed, dt if not paused else 0.0, strip.width)

            quitting = False
            for key in read_keys():
                if key == "q":
                    quitting = True
                    break
                if key == "p":
                    paused = not paused
                    if playback is not None:
                        if paused:
                            playback.pause()
                        else:
                            playback.resume()
                elif key == "l":
                    loop = not loop
                    if playback is not None:
                        playback.loop_at_end(loop)
            if quitting:
                break

            scenes.render_frame(canvas, world, strip, t_day)
            sys.stdout.write(canvas.frame())
            sys.stdout.flush()

            rest = (1.0 / FPS) - (time.time() - now)
            if rest > 0:
                time.sleep(rest)
    except KeyboardInterrupt:
        pass
    finally:
        leave_key_mode(old_term)
        sys.stdout.write(SHOW_CURSOR + CLEAR + HOME)
        sys.stdout.flush()
        if playback is not None:
            try:
                playback.stop()
            except Exception:
                pass


if __name__ == "__main__":
    main()
