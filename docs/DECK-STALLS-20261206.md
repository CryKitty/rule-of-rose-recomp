# Steam Deck stall capture, December 6, 2026

The automatic SLUS-21448 log ends around vblank 39,285. It identifies
RADV VANGOGH, Gamescope WSI, 2× internal resolution and Smooth texture
filtering. The capture was reported as 1280×720 with FSR. This is one run
at one set of options, so the player's report that the hitches persist
across settings remains an observation to test.

## Stall groups

Classify all 1,604 `[stall]` lines in this order. Wall time, process CPU
and Vulkan fence waits come from the same logged interval. Process CPU
sums all threads and can overlap a main-thread wait. The residual is a
heuristic for a large accounting gap, and does not measure blocked time.

| Class | Rule | Count |
| --- | --- | ---: |
| Fence-heavy | Recorded fence wait ≥50% of wall time | 1 |
| CPU-heavy | Process CPU ≥70% of wall time | 632 |
| Large residual | Wall minus process CPU minus fence wait ≥50% of wall time | 30 |
| Mixed | Remaining intervals | 941 |

Median stall values were 43.4 ms wall, 31.0 ms process CPU and 7.0 ms fence
wait. There were 206 stalls with a logged 0.0 ms fence wait and 465 with
at least 10 ms. A wait measures how long the host waited on a fence.
The submit count measures calls over the interval. Neither gives GPU
execution time per workload.

| Vblank | Wall ms | Process CPU ms | Fence wait ms | Observation |
| --- | ---: | ---: | ---: | --- |
| 11016 | 248.2 | 18.4 | 3.3 | 226.5 ms residual; no texture created in the interval |
| 13447 | 199.2 | 15.6 | 0.0 | 183.6 ms residual; near an in-game sector-completion message |
| 37409 | 156.9 | 9.7 | 0.0 | 147.2 ms residual; near an audio-stream seek and sector-completion messages |
| 2236 | 116.1 | 101.2 | 0.0 | CPU-heavy |
| 25196 | 110.6 | 109.9 | 0.0 | CPU-heavy |
| 35723 | 101.7 | 100.6 | 0.0 | CPU-heavy |
| 39250 | 102.1 | 41.2 | 60.4 | Largest fence wait, over an interval with 17 submits |

The last 3,600 emulated vblanks produced 299 stalls, 271 CPU-heavy by
the rule above. In the final complete 60-vblank perf window (ending at
39,241), 54 vblanks started behind schedule, with a 56.3 ms longest
interval and zero decoded textures. The earlier windows ending at 39,061,
39,121 and 39,181 also report zero decodes. These counters constrain what
texture churn can explain in the final stretch. The log alone cannot
separate scene cost, changing CPU clocks, background load or time off CPU.

## File activity and texture creation

- The 17 FILEIO opens are boot files or failed ROMVER probes. No named
  SEQ_ENG opens are present. Guest `rxfile` sector-completion messages
  and sound-stream seeks identify some load-adjacent periods, but carry
  no per-read host duration. Their log order brackets candidate stalls
  without showing whether the read itself was slow.
- At 13,447, the long gap sits between guest sector-completion messages
  for 408 and 294. Creation spikes five vblanks later, with 42 textures
  and 26.18 ms summed across creation stages, including 20.25 ms for
  mips/layout. At 37,409, the large residual follows the
  `s100050.str` seek message and precedes a sector-completion message.
  The 37-texture burst comes seven vblanks later.
- Of the 1,604 stall intervals, 487 have a matching vblank with one or
  more GPU texture creations. That overlap does not distinguish cause
  from scene activity. No marker identifies the requested bus-stop
  crossing or the orphanage gate in this capture.
- The save-file rename cycle succeeded. It is logged between stall
  samples 34,263 and 34,910, with no precise vblank or elapsed time for
  the card operations themselves.

## Next capture

Use the same route and settings first, with `ROR_STALLTRACE=1` and
`ROR_PERFLOG=2`. Keep output in a local file. Record the marked route and
whether the terminal slowdown persists after standing still.

- Match `[stall-detail]` to the ending vblank in `[stall]`. Compare
  game-thread CPU against wall time and total process CPU. The disjoint
  wall buckets cover time outside video, diagnostics, audio, window
  handling, other video work and pacing sleep. The late value measures
  overshoot of the planned wake time.
- ISO seek/read time is already inside the wall buckets.
  `[stall-wsi]` reports acquire and queue-present wall time from the
  game thread, including the queue lock on present. It does not sample
  a separate frame-interpolation presenter. Both are elapsed call
  timings and can include descheduling. Fence waits overlap the phase
  buckets as well.
- If the long gap stays outside video with little ISO time or thread
  CPU, use a scheduler trace to separate runnable delay from time asleep.
  For the sustained CPU-heavy stretch, capture clocks and a CPU sample
  profile alongside the vblank logs. Keep the texture profiler enabled
  for a second run if reproducing the upload-intensive transition.
