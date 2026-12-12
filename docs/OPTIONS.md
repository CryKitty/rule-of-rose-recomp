# Command-line options

The launcher sets all of this for you. These are the switches of the game executable itself (`ror-game` / `ror-game.exe`).

```
ror-game --iso PATH [--scale 1..4 | --res WxH] [--wide 16:9] [picture options]
```

| Switch | Effect |
|---|---|
| `--scale N` | window size 640N x 480N, N = 1..4 (default 2); with `--wide` the window is 480N high and as wide as the wide picture (16:9, N = 2: 1707x960) |
| `--res WxH` | window client area of exactly WxH pixels, e.g. `--res 1920x1080` (320x240 to 7680x4320); overrides `--scale`; the picture is fitted inside per `--aspect`; a size larger than the screen is reduced |
| `--fullscreen` | borderless fullscreen on the monitor the window is on; Alt+Enter or F11 toggles while running, Esc quits |
| `--aspect 4:3\|stretch` | keep the picture's shape with black bars (default; the shape is 4:3, or the `--wide` one while a 3D scene is shown) or fill the window |
| `--wide off\|16:9\|21:9\|32:9\|W:H\|R` | widescreen (default `off`): 3D scenes are rendered with a wider field of view (same height, more to the sides) and shown at that shape; captions, text and other 2D drawn over 3D keep their proportions in the middle; movies, menus and everything else that is not 3D stay 4:3 with bars at the sides. `W:H` or a ratio `R` from 1.0 to 3.6 (e.g. `2.37`); `4:3` means off. Works with both renderers. Also `ROR_WIDE=value` |
| `--film-grain 0..100` | strength of the game's own film grain (a noise pattern it draws over every 3D picture): `100` (default) as the game draws it, `0` off. Both renderers. The grain is much more noticeable with `--renderer gpu` at a high `--internal`, where each grain speck stays sharp |
| `--texture-filter auto\|original\|smooth` | GPU renderer only. `original` samples textures as the PS2 does (four texels, however far away the surface is), which makes distant ground and foliage crawl when the camera moves. `smooth` filters distant textures from smaller copies of them (mip levels, up to four samples along the stretched direction); textures seen up close, sprites, text and menus are drawn exactly as before. `auto` (default) is `smooth` from `--internal 2` on a discrete graphics card and `original` otherwise (it costs up to a fifth of the frame time on integrated graphics) |
| `--filter nearest\|bilinear\|fsr\|fsr3\|dlss` | how the PS2 picture is scaled; `fsr` (default) is AMD FidelityFX Super Resolution 1.0 (EASU + RCAS) on the CPU; `fsr3` is AMD FSR 3.1 temporal upscaling: Windows with `--renderer gpu` only, and only when `amd_fidelityfx_loader_vk.dll` and `amd_fidelityfx_upscaler_vk.dll` (AMD FidelityFX SDK 2.4.0, signed builds) are beside the game executable. It reconstructs detail over several frames from a low internal resolution and is meant for `--internal 1` or `2`; at 4 and above plain `fsr` is the better choice. Movies, menus and other 2D screens are scaled with FSR 1.0 as before. Anywhere it cannot run (software renderer, Linux, DLLs missing) it is exactly `fsr`, with one log line. `dlss` is NVIDIA DLSS Super Resolution in the same place: Windows, `--renderer gpu`, a GeForce RTX card, and four files from NVIDIA that you supply yourself (see "DLSS" below). DLSS scales by a factor of 1 to 2, or exactly 3; the rest of the way to the window size is FSR 1.0. It is meant for `--internal 2` to `4`. Where it cannot run it is `fsr3` if AMD's DLLs are there, else `fsr`, with one log line |
| `--sharpness 0..100` | FSR sharpening strength (default 60; 0 turns the sharpening pass off) |
| `--brightness -100..100` | default 0 |
| `--contrast -100..100` | default 0 |
| `--gamma 50..200` | 100 = unchanged; above 100 brightens the midtones (useful: the game is very dark) |
| `--saturation 0..200` | 100 = unchanged |
| `--bloom 0..100` | soft glow around bright areas (default 0) |
| `--renderer software\|gpu` | `software` is the CPU renderer (the default when started without the launcher). `gpu` draws with Vulkan 1.3 at a multiple of the PS2 resolution; if no suitable Vulkan device is found the software renderer is used |
| `--internal 1..8` | GPU renderer only: internal resolution as a multiple of 512x448 (default 4 = 2048x1792) |
| `--vsync 0\|1` | GPU renderer only: tear-free presentation (default 1) |
| `--pad auto\|off\|xinput\|playstation` | gamepad: `auto` (default) uses the gamepads it finds, `off` ignores gamepads; `xinput` / `playstation` restrict it to XInput pads or to PlayStation pads (Linux: to non-Sony / Sony devices) |
| `--pad-deadzone 0..90` | part of the stick travel around the centre that is ignored, in percent (default 24); the rest of the travel is the full analog range |
| `--frameskip auto\|off` | what happens when the machine is too slow for the chosen settings. `auto` (default): the game keeps its speed and its sound, and whole pictures are left out instead (at most two in a row, so at least a third of them is shown); the log says so once. `off`: every picture is drawn and the game slows down. Only in a window at normal speed; never with `--fps` or `fsr3` |
| `--fps 0\|display\|25..1000` | GPU renderer only: frame interpolation. `0` (default) shows the game's own pictures, 25 per second on the European disc and 30 on the USA disc; `display` presents in-between pictures at the monitor's refresh rate; a number presents at most that many per second. Adds one game frame (40 ms, 33 ms on the USA disc) plus 20-60 ms of picture delay. The 3D scene is moved between two game frames, everything else is shown as the game drew it, and after a camera cut the real frames are shown without in-betweens |
| `--run-speed 1.0..3.0` | cheat: Jennifer's running speed, rested and tired, as a multiple of the original (default 1.0 = unchanged). Written into the game's data every vblank, as the PCSX2 "Jennifer runs faster" patches do (`1.33` is theirs). The launcher's Cheats panel sets it as a percentage. Also `ROR_RUN_SPEED=value` |
| `--load-turbo 0\|1` | cheat: `1` runs the game as fast as the machine allows while it reads a lot from the disc (a loading pause), showing one picture in four, then returns to normal speed. Not while a movie plays, never more than 30 s in one go, and never with `--fps` or `fsr3` / `dlss`. Music may skip during a load. The log has a `[turbo] on` / `[turbo] off` line for each. Default `0`. Also `ROR_LOAD_TURBO=value` |
| `--fix-text on\|off` | European disc, Spanish language: show in Spanish the texts the disc left in English, German or Italian (the question at the rubbish bins where items are kept, a few descriptions and story lines, two gossip scenes). Each text is replaced in place, the same size, and only where the disc holds exactly the expected original; the log says how many were replaced. The other languages are not touched. The launcher's Cheats panel has it as "Fix untranslated Spanish texts". The texts are in `recomp/tools/textfix_es.py`, which writes `recomp/rt/textfix_es.h` from a disc image. Default `off`. Also `ROR_FIX_TEXT=on` |
| `--interp auto\|inputs\|pairs` | how `--fps` (and the motion vectors of `fsr3` / `dlss`) find where a piece of geometry was in the previous frame. `inputs` follows the game's own geometry program: a mesh part that the game sends again in the next frame, with the same structure, gives every one of its vertices its exact previous position, however the camera moved and whatever order things were drawn in. `pairs` is the older method: primitives of the two finished draw lists are paired by position in the list, texture coordinates and shared vertices. `auto` (default) is `inputs` wherever the game runs the geometry program this port knows, with `pairs` for what is left over (2D, clipped polygons, parts that are new in a frame) and as the fallback for whole frames it does not recognise. Also `ROR_INTERP=value`. (`--interp` without one of these words is the reference CPU interpreter, a debugging aid) |

With `--renderer gpu`, `--filter nearest` shows every PS2 pixel as an even block: output pixels that fall between two blocks mix them, so that a window size that is not a whole multiple of the picture does not give blocks of unequal width (at whole multiples it is plain nearest). The software renderer's `nearest` is unchanged.

With `--renderer gpu` the same picture options run as shaders: `--filter fsr`
is FSR 1.0 (EASU) when the internal picture is smaller than the window and an
area (box) filter when it is larger, followed by the `--sharpness` pass (RCAS);
brightness, contrast, gamma, saturation and `--bloom` work as on the software
path (close to it, not bit-identical).

## DLSS (`--filter dlss`)

Nothing from NVIDIA is shipped with this project. To use DLSS, put these four files, taken unchanged from NVIDIA's own
releases, beside the game executable (`ror-game.exe`) or in the launcher's folder:

| File | From |
|---|---|
| `sl.interposer.dll`, `sl.common.dll`, `sl.dlss.dll` | NVIDIA Streamline SDK 2.14 or newer (github.com/NVIDIA-RTX/Streamline, release archive, folder `bin/x64`) |
| `nvngx_dlss.dll` | the same archive (`bin/x64`), or NVIDIA's DLSS SDK (github.com/NVIDIA/DLSS, `lib/Windows_x86_64/rel`) |

The game checks that `sl.interposer.dll` carries NVIDIA's signature and is version 2.14 or newer before loading it. It
needs Windows, `--renderer gpu` and a GeForce RTX card. If a file is missing, unsigned or too old, or the card cannot
run DLSS, the log says so in one line and the picture is scaled with `fsr3` (if AMD's DLLs are present) or `fsr`.
Use `--internal 2`, `3` or `4`; at `--internal 1` the result flickers.

A game executable is made from one disc and only starts with that disc
(European, SLES-54218, or USA, SLUS-21448); given the other one it says so and stops.

Without `--iso` the game looks for `Rule of Rose (Europe) (En,Fr,De,Es,It).iso`
(the USA game: `Rule of Rose (USA).iso`) or `RuleOfRose.iso` in the current folder, beside the executable and up to
four folders above it.

| Environment variable | Effect |
|---|---|
| `ROR_ISO=path` | disc image location |
| `ROR_MC_DIR=dir` | memory-card folder (default `saves/mc0` beside the executable; the launcher sets it to its own `saves/mc0` for the European disc and `saves/SLUS-21448/mc0` for the USA disc) |
| `ROR_NO_MC=1` | start with no memory card inserted |
| `ROR_NOAUDIO=1` | no sound |
| `ROR_PERFLOG=1` | performance log: one `[perf]` line per second of play and a `[perf] total` line at exit, with how the game's video ticks (50 per second on the European disc, 59.94 on the USA disc) were spent (game code, VU1, drawing, textures, frame interpolation, waiting for the GPU, sleeping), whether the game fell behind its clock, how evenly pictures were presented and how many frames were interpolated. Costs next to nothing; the fields are explained above `perf_tick` in `recomp/rt/video.c`. `ROR_PERFLOG=2` adds texture cache and GPU submit details |
| `ROR_HW_SYNC=1` | GPU renderer: wait for the graphics card after every frame, as older versions did (for comparison when hunting a problem) |
| `ROR_PAD_DEBUG=1` | Linux: log every input device, the capabilities of each gamepad and every change of its state (see [CONTROLS.md](CONTROLS.md)) |
| `ROR_WIDE=16:9` | same as `--wide` (the command line wins) |
| `ROR_LOAD_TURBO_LOG=1` | log the number of sectors read off the disc in every second of play, also without `--load-turbo` (with it, the seconds that had reads are always logged), to tune the two values below |
| `ROR_LOAD_TURBO_SECTORS=n` | `--load-turbo`: turbo starts when more than n sectors (2 KiB each) were read in the last 25 vblanks (default 256) |
| `ROR_LOAD_TURBO_HOLD=n` | `--load-turbo`: and stops n vblanks after that is no longer so (default 25) |
| `ROR_INTERP=auto\|inputs\|pairs` | same as `--interp` (the command line wins) |
| `ROR_INTERP_KEYS=0..7` | `--interp inputs`: additionally run the game's geometry program again at that many times between two game frames, on worker threads, with interpolated camera and object matrices, and move vertices through those exact positions instead of in a straight line. Default 0: measured over the test walks the straight line is within 0.2 PS2 pixels of the exact position for 99.9 % of the vertices, and the extra work makes presentation slightly less even |

### Disc read-ahead

**Game → Disc read-ahead** defaults to On (`game/cdvd_read_ahead`,
`--cdvd-read-ahead on|off`). A host worker reads ahead of CDVD data
requests into two 8 MiB windows. The game thread copies ready data and
uses the original synchronous read for any missing sectors. This keeps
guest buffer writes and simulated RPC completion in their original order.
Random seeks and the first read in a new extent can still block.

To compare on Deck, keep the route and video settings fixed and run with
`ROR_STALLTRACE=1 ROR_PERFLOG=2` with read-ahead On and Off. Compare the
`[iso-stall] source=cdvd` durations and the ISO-read field in the matching
`[stall-detail]` intervals. With On, `[cdvd-ahead]` reports cached sectors
for large covered requests and aggregate hits and fallbacks every 128
requests. The sequential ranges should show cache hits and fewer or
shorter ISO-heavy stalls. Similar or longer CDVD stalls despite hits
would refute a practical improvement for that route.

### GPU readback batching

**Game → Batch GPU readbacks** defaults to On
(`video/batch_gs_readback`, `--batch-gs-readback on|off`).
The Vulkan renderer groups render-target downloads that serve the same
CPU consumer. It waits before the consumer runs and applies the downloaded
pixels to GS memory in the original target order. Requests with pending
uploads that depend on earlier readbacks separate batches.

Compare the same route and video options with batching Off and On and
`ROR_STALLTRACE=1 ROR_PERFLOG=2`. The `[gs-readback]` lines report target
and wait counts at each GS vblank. At equivalent scenes, waits should
fall while target counts remain similar. Check the `[stall]` submit count,
GPU wait and gap, and `[stall-detail]` outside-video wall time. If waits
remain near one per target in the heavy cluster, the requests are arriving
at separate CPU consumption points and this batching cannot combine them.

With batching On, aligned 32-bit readbacks are packed into GS memory one
page at a time. To isolate the CPU cost in a repeat capture, keep batching
On for both runs and set `ROR_GS_READBACK_SCALAR=1` for the control run.
Compare `pack` time in `[gs-readback]` at matched target and wait counts,
alongside `[stall-detail]` game-thread CPU time. A lower pack time is the
expected improvement. The change targets readback-heavy scenes. It does
not address the early CPU-only spikes around movie and sound setup.

Read-ahead also uses CDVD seek commands as hints. A separate 4 MiB
game-thread cache retains sectors from the latest successful fallback
read for repeated or overlapping requests. The Disc read-ahead switch
controls both paths. Compare `demand-sectors` and `seek-hints` on
`[cdvd-ahead]`, the full-hit and fallback ratio, and the count and
duration of `[iso-stall] source=cdvd` on the same route. First reads
without a useful hint can still block.

### USA splash fast-forward

**Game → Fast-forward USA splash screens** defaults to On
(`game/skip_splash`, `--skip-splash on|off`). On SLUS-21448 it drops the
runtime's pacing sleeps and speaker output during the first 2,099
vblanks of an interactive boot. The window, live input, guest startup,
and sound mixing continue. Keyboard input can end fast-forward early.
Presentation and guest CPU cost still limit speed. The title still
requires the game's normal Start press. Other editions and scripted,
screenshot or headless runs use their usual timing.

Compare power-on to title time with the same Deck settings and option on
and off. Check the `[boot] splash fast-forward ended` line and confirm
that the missing-card prompt still accepts input, the title waits for
Start, and a manual Load Game works. Also check the no-input boot and a
boot where the player presses Start during the logos.