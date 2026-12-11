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
import unicodedata

import biomes
import scenes
from engine import Canvas, CLEAR, HIDE_CURSOR, HOME, SHOW_CURSOR, setup_console
from world import DAY_REAL, DAY_SECONDS, World

FPS = 30.0
MEDIA = ("media/bgm.mp3", "media/bgm.wav")


def terminal_size():
    """Columns and rows of the attached terminal, minus one cell each way.

    The spare column and row keep the renderer from writing into the last cell,
    which makes some terminals scroll or wrap.
    """
    try:
        size = os.get_terminal_size()
        cols, rows = size.columns, size.lines
    except OSError:
        cols, rows = 81, 26
    return max(40, cols - 1), max(18, rows - 1)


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


def real_progress():
    """Position within the day matching the local wall clock (0 == 06:00)."""
    now = time.localtime()
    hour = now.tm_hour + now.tm_min / 60.0 + now.tm_sec / 3600.0
    return ((hour - 6.0) % 24.0) / 24.0


def start_offset():
    """Begin the day at whatever hour it actually is right now."""
    return real_progress() * DAY_SECONDS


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


def disp_width(text):
    """Terminal columns taken by `text` (CJK and fullwidth count as two)."""
    total = 0
    for ch in text:
        total += 2 if unicodedata.east_asian_width(ch) in "WF" else 1
    return total


def day_label(day_len):
    """Cycle length as a (english, chinese) pair, one language per string.

    Both halves previously carried both languages in a single string, which
    leaked Chinese into the English block. Each string now holds only its own
    language.
    """
    if day_len >= DAY_REAL - 1.0:
        return "24 h", "24 \u5c0f\u65f6"
    minutes = round(day_len / 60.0)
    return "%d min" % minutes, "%d \u5206\u949f" % minutes


def intro_lines(seed, day_len, silent, cols=81):
    """Startup banner: the English block first, then the Chinese block.

    Each entry is (english, chinese); an empty string means that language has
    no text on this row. Lines are checked against `cols` so the banner never
    wraps. The two blocks are emitted separately and separated by one blank
    row, rather than interleaved line by line, so each language reads as a
    continuous passage.
    """
    label = day_label(day_len)[0]
    rows = [
        ("Drift", ""),
        ("", ""),
        ("  A wooden boat drifting along the coast, biomes sliding past.",
         "  \u4e00\u53ea\u6728\u8239\u6d6e\u5728\u6d77\u9762\uff0c\u7fa4\u7cfb\u4ece\u65c1\u8fb9\u7f13\u7f13\u79fb\u8fc7"),
        ("  One day lasts %s, starting from the current time." % label,
         "  \u4e00\u5929 %s\uff0c\u4ece\u5f53\u524d\u65f6\u523b\u5f00\u59cb" % day_label(day_len)[1]),
        ("", ""),
        ("  p  pause      l  loop      t  time scale      q  quit",
         "  p  \u6682\u505c       l  \u5355\u66f2\u5faa\u73af   t  \u5207\u6362\u65f6\u95f4\u500d\u901f   q  \u9000\u51fa"),
        ("  Keys respond only while the window has focus.",
         "  \u4ec5\u5f53\u7a97\u53e3\u4f4d\u4e8e\u524d\u53f0\u65f6\u54cd\u5e94\u6309\u952e"),
        ("", ""),
        ("  seed %d   (--seed %d to replay)" % (seed, seed),
         "  \u4e16\u754c\u79cd\u5b50 %d\uff08\u52a0 --seed %d \u91cd\u8dd1\uff09" % (seed, seed)),
    ]
    if silent:
        rows.append(("  No audio. Drop bgm.mp3 into media/ to play music.",
                     "  \u65e0\u97f3\u9891\u3002\u628a bgm.mp3 \u653e\u8fdb media/ \u5373\u53ef\u64ad\u653e"))

    en_lines = [en for en, _zh in rows if en]
    zh_lines = [zh for _en, zh in rows if zh]
    out = list(en_lines)
    if en_lines and zh_lines:
        out.append("")            # single blank row between the two blocks
    out.extend(zh_lines)
    return out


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
    day_len = DAY_SECONDS

    clear_screen()
    sys.stdout.write(HOME)
    for line in intro_lines(strip.seed, day_len, playback is None):
        print(line)
    time.sleep(3.0)

    if playback is not None:
        playback.loop_at_end(True)
        playback.play()

    width, height = terminal_size()
    canvas = Canvas(width, height)
    # World must receive the real terminal size. The default constructor is
    # 80x24, which would confine star x-coordinates and cloud wrap points to
    # the first 80 columns, leaving the right side of a wide window empty.
    world = World(width, height)

    sys.stdout.write(CLEAR + HIDE_CURSOR)
    sys.stdout.flush()

    progress = start_offset() / DAY_SECONDS      # 0..1 of one full day
    elapsed = 0.0
    last = time.time()
    paused = False
    loop = True
    old_term = enter_key_mode()
    size_checked = 0.0

    try:
        while True:
            now = time.time()
            dt = now - last
            last = now
            if not paused:
                elapsed += dt
                progress = (progress + dt / day_len) % 1.0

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
                elif key == "t":
                    if day_len == DAY_SECONDS:
                        day_len = DAY_REAL
                        progress = real_progress()
                    else:
                        day_len = DAY_SECONDS
            if quitting:
                break

            # A 24-hour day has to track the wall clock, so read it back rather
            # than integrating: no drift, and a clock change is picked up at
            # once. Computed after the keys so a scale change applies this frame.
            if day_len >= DAY_REAL - 1.0:
                progress = real_progress()
            t_day = progress * day_len

            # follow a window resize without restarting
            if now - size_checked > 0.5:
                size_checked = now
                if terminal_size() != (canvas.w, canvas.h):
                    width, height = terminal_size()
                    canvas = Canvas(width, height)
                    # The world must follow the new bounds as well, otherwise
                    # star x-coordinates and cloud wrap points stay at the old
                    # width. Previously only the canvas was rebuilt.
                    world.resize(width, height)
                    sys.stdout.write(CLEAR)

            scenes.render_frame(canvas, world, strip, t_day, day_len)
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
