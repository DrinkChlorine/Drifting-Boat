# Drift

|             |                         |
| ----------- | ----------------------- |
| **English** | [简体中文](README.zh-CN.md) |

A little boat animation for your terminal. A wooden boat drifts on the water while  
biomes slide past, with a day/night cycle running every 20 minutes.

80×24 characters, 24-bit colour, redrawn in place every frame.

## Screenshot

![Drift](docs/preview.png)

## Run

```
run.bat
```

or

```
python drift.py
```

## Clock

Music loops on its own. The world runs one day every 20 minutes (24000 ticks).

The starting time is whatever time it is on your machine right now.

## Audio (optional)

No music ships with the repo. Drop your own file into `media/` and name it  
`bgm.mp3` or `bgm.wav`.

wav and mp3 play directly; m4a needs converting first:

```
ffmpeg -i in.m4a -ac 2 -ar 44100 -c:a libmp3lame -b:a 128k media/bgm.mp3
```

The visuals aren't synced to the music, so swapping tracks changes nothing.  
It also runs fine with no audio at all, just silent.

## Keys

| key | effect                              |
| --- | ----------------------------------- |
| `p` | pause                               |
| `l` | single-track repeat (on by default) |
| `q` | quit                                |

These only respond while the window has focus. A background window receives  
nothing.

## Terrain

A random seed is drawn on every launch. It gets printed at startup; feed it back  
if you want the same coastline again:

```
python drift.py --seed 1002
```

Each 52-column segment samples five noises at its own world position:  
continentalness picks ocean/coast/inland, temperature picks frozen through hot,  
humidity picks dry or wet, erosion picks flat ground or hills, and weirdness picks  
the variant (badlands over desert, say).

Heights work like this:

- Continentalness sets the base offset. -1.5 for deep ocean, -0.11 at the coast,  
  0.03 near inland, 1.0 far inland. Breakpoints are -0.455 / -0.19 / -0.11 / 0.03 / 0.30
- Erosion sets a roughness factor. No erosion gives 1.0 (mountains), heavy erosion  
  gives 0.05 (plains). That factor multiplies the height noise
- Weirdness adds a bias, pushing a stretch toward peaks or valleys

Ocean width isn't capped, so ten segments of open water in a row can happen.  
Continentalness carries a +0.12 upward bias to compensate; the reference sits  
around 30% water.

Height is quantised to 24 character rows, so this is the shape of the terrain,  
not a block-for-block copy.

## Files

| file               | role                                                        |
| ------------------ | ----------------------------------------------------------- |
| `drift.py`         | entry point, main loop, playback, keys                      |
| `engine.py`        | canvas, 24-bit fg/bg colour, easing, value noise            |
| `world.py`         | day clock, sky and light keyframes, sun/moon arc, sea state |
| `biomes.py`        | materials, trees and cacti, noise classifier, strip baking  |
| `scenes.py`        | sky gradient, sun, shoreline, ripples, boat and wake        |
| `requirements.txt` | just_playback (audio only)                                  |

## Misc

Terminal needs to be UTF-8, at least 81 columns, truecolor. Windows Terminal or  
the modern console will do.

## License

GPL-3.0. See [LICENSE](LICENSE).

Copyright (C) 2026 DrinkChlorine
