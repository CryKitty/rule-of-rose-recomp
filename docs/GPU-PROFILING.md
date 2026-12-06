# GPU renderer profiling on Steam Deck

Use a clean release PREPARE with SLUS-21448. Set the display to 1920×1080 at
60 Hz and keep the same power limits, refresh rate, Vulkan device and
camera route across comparisons. Run the prepared executable directly
with an explicit disc path. In the commands below `GAME` is the prepared
`ror-game` and `USA_ISO` is your disc image.

```sh
ROR_PERFLOG=2 ROR_FPSLOG=1 ROR_STALLTRACE=1 \
    "$GAME" --iso "$USA_ISO" --renderer gpu --internal 1 \
    --fullscreen --res 1920x1080 --wide 16:9 --filter bilinear \
    --texture-filter auto --fps 0 --vsync 0 --frameskip off 2>gpu-1x.log
```

Record several seconds of the first outdoor area, the texture-heavy
transition, and the orphanage gate. Include a repeat crossing in the same
process and a fresh process to distinguish cold work from repeat work.
Repeat with `--internal 2` and change only one setting between runs.
Keep pacing enabled for `ROR_PERFLOG`, which excludes `--no-sync` ticks.
Use the log's renderer and display lines to confirm that the GPU path
and intended output were active.

## The orphanage gate

Compare steady movement and a stationary view at the gate against the same
actions in the prior area. Use the reported vblank slip, `vu`, `gs`, `tex`
and `gpu` times, draw/copy/download rates, and blocking submit sites.
A site numbered 10000 or higher refers to `gs_hw.c` with 10000 subtracted.
Resolve the site against the exact source revision used to build the kit.

Two different forms of synchronization are worth distinguishing. A
shader blend or target feedback may record image copies and break batches
while staying on the GPU. A CPU read of dirty GS target data may force a
download and wait. The phase summaries and blocking sites can separate
those patterns from texture churn. Fence wait time also depends on queued
work and submission pacing. If the log points to GPU execution without a
dominant blocking site, collect a RADV GPU trace of the gate and a faster
control area to compare draw, copy and barrier costs. Retain the same
rendering settings for both traces.

Upstream reports that the gate slowdown persists on RTX 3090, and Deck
testing found it persisted across resolution and FSR settings. Those
observations provide a baseline for the comparison. Without a gate capture
or timestamped GPU trace, the cause remains unverified.

## Texture changes during area transitions

Repeat the first run with `ROR_HW_TEXPROFILE=1`. The new log lines count
image creation and retirement by vblank and time the game-thread work:

- **Prepare** covers finding a free slot and emitting queued draws.
- **Allocate** covers Vulkan image, device memory, image view and descriptor
  creation and binding.
- **Upload** covers staging the base RGBA pixels and recording the copy.
- **Mips/layout** covers CPU mip generation when enabled, staging and
  recording those copies, and the final sampling layout transition.
- **Retire** covers deferred destruction in the reap pass. A reap triggered
  by a synchronous flush can also appear within a creation phase.
- **Fence waits within create** are part of the creation phases above. The
  timings measure elapsed time on the game thread.

Keep the profiling run separate from the baseline because extra timing and
logging can affect pacing. Compare the texture rows leading up to each
stall with the texture decode counters in `ROR_PERFLOG=2`. Use an
`original` run to exclude mip construction and a `smooth` run to measure it
separately. Auto uses original on integrated graphics.

The software renderer can use the decoded texture in host memory. The GPU
renderer also creates Vulkan resources on the first use of each decoded
cache entry, stages and uploads RGBA data, and eventually destroys the
retired resources. It can synchronously flush when staging space or
texture slots run out. Those are verified source-level differences. The
relative share of each in the reported one-second dip needs a real run.
