# Steam Deck settings and software renderer profiling

## Launcher profile

For Steam Deck (RADV VANGOGH) at 1920×1080 fullscreen and 16:9 wide, start
with these settings on SLUS-21448:

| Launcher setting | Starting value |
| --- | --- |
| Renderer | GPU |
| Internal resolution | 1× native |
| Smooth textures | Off via Auto (`--texture-filter auto`) |
| Upscaling | Bilinear for a low-cost baseline |
| Frame rate | Original |

The launcher already chooses GPU, 1× and automatic texture filtering on
integrated graphics. The GPU uses original texture filtering in that
configuration. Smooth filtering can cost up to a fifth of frame time on
integrated graphics. Use Bilinear explicitly for the profiling baseline,
since the launcher can select FSR 1.0 at 1080p. Film grain can stay at its
original strength on the GPU baseline. On the software fallback, compare
with film grain at zero. Partial strength still draws the full-screen
blend sprites.

This is a starting profile for the given hardware and output. The orphanage
gate and transition slowdowns still need scene captures under these settings.

## Isolate software renderer costs

Run clean release PREPARE with SLUS-21448. Set the Deck's display to
1920×1080 at 60 Hz and hold power settings and the route constant. Here
`GAME` points to the prepared executable and `USA_ISO` to the local disc.
The program reports rates per emulated vblank, distinct from the game's
approximately 30 newly drawn pictures per second.

```sh
ROR_PERFLOG=2 ROR_FPSLOG=1 ROR_GS_TIMING=1 \
    "$GAME" --iso "$USA_ISO" --renderer software --fullscreen \
    --res 1920x1080 --wide 16:9 --filter bilinear --vsync 0 \
    --frameskip off --film-grain 100 2>software-baseline.log
```

Repeat the same gameplay segment for each comparison:

1. Compare the baseline with nearest filtering, then with a 1280×720
   output at the same aspect ratio. Use the logged `post-processing` and
   `window update` times to separate CPU picture passes and presentation.
   The software GS draws internally at native resolution. Changing output
   size exercises the picture passes and presentation without changing
   that raster resolution.
2. Compare film grain at 100 and 0 while watching GS time and worker activity.
   The game's film grain is drawn by the GS before the picture goes through
   the CPU upscaler. At zero the grain sprites are skipped. This is an
   explicit image-quality choice.
3. Try default, 2, 4 and 6 GS workers using `ROR_GS_THREADS`. The default
   on eight online logical CPUs is six workers, plus the game thread,
   which helps drain the raster queue at synchronization points. Keep
   `ROR_POST_THREADS` fixed while sweeping GS workers. Then hold the best
   GS configuration steady and try two and four postprocessing threads.
   Compare the `[gs]` sync counters, main-thread drawing and waiting,
   per-worker drawing, and total vblank slip as well as the picture-pass
   times. A lower window-update time alone can miss a GS bottleneck.
4. To measure CPU picture work without window upload, use
   `ROR_POSTBENCH=START --no-window --res 1920x1080`, substituting the
   gameplay start vblank for `START`. Use the same scripted input in both
   runs. A separate `--no-sync` pass is useful for throughput. It uses the
   `ROR_FPSLOG` counters because `ROR_PERFLOG` excludes unpaced ticks.

For a short GS-only comparison, collect `ROR_GSCAP=prefix` and
`ROR_GSCAP_RANGES=start-end` in a separate run, then replay with
`recomp/tools/gsreplay.sh`. On Linux the replay tool's `GSPROF=path` produces
main and worker samples for `recomp/tools/prof.py` against its symbolized
executable. Compare replays with the same input capture, and keep the
capture local because it contains game-derived graphics data. The
standalone `recomp/tools/posttool.sh` and its `bench` command can benchmark
the CPU picture path with a local native-resolution PNG.

## Synthetic measurements

The cloud runner exposes three Xeon Platinum 8573C vCPUs with a two-CPU
quota. Each result below is a mean of 30 pictures after 10 warm-up
pictures. The harness uses Zig 0.13 with the release optimization flags.
The picture-pass test uses the release kit's `post.o` with a generated
512×448 RGB pattern stretched to 1920×1080, default picture adjustments,
and no window. Times are milliseconds per new picture.

| CPU upscaler | 1 post thread | 2 post threads |
| --- | ---: | ---: |
| Nearest | 1.29 | 0.68 |
| Bilinear | 5.83 | 3.13 |
| FSR 1.0 | 75.06 | 40.99 |

The isolated software GS test submits 16 blended, untextured,
full-screen 512×448 sprites for each picture. Timing includes the queue
drain and native display extraction. It excludes upscaling and window
presentation. All worker counts produced the same final framebuffer CRC
(`08a39b6a`).

| `ROR_GS_THREADS` | ms per picture |
| ---: | ---: |
| 0 | 41.38 |
| 1 | 30.14 |
| 2 | 36.44 |
| 4 | 34.08 |
| 6 | 33.16 |

These runs measure two isolated workloads on the cloud runner. They
show the cost of the CPU FSR passes and why worker count should be swept
with the actual workload. The USA scene timings on Zen 2 and a Deck
worker-count recommendation still require the in-game captures above.
