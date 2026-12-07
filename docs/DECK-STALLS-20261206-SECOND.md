# Second Steam Deck stall capture, December 6, 2026

The capture ends around 24.5k vblanks on SLUS-21448 and RADV VANGOGH at
1280×720, 2× internal, FSR and Smooth texture filtering. It uses the
phase timing added after the [first capture](DECK-STALLS-20261206.md).

## Stall time

Join each `[stall]` with its `[stall-detail]` by ending vblank. The
1,411 logged intervals total 56.48 seconds of wall time, including
ordinary work and pacing inside those intervals. These are totals over
the >35 ms samples, not over the whole play session. Apply the following
rules in table order for mutually exclusive counts.

| Class | Rule | Intervals | Wall s | Game-thread CPU s | ISO call s | Fence wait s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ISO-majority | ISO call wall ≥50% of interval | 2 | 0.175 | 0.022 | 0.158 | 0.000 |
| Heavy submit | ≥40 submits | 53 | 4.355 | 3.493 | <0.001 | 0.856 |
| CPU-heavy other | Game-thread CPU ≥70% of interval | 1,011 | 37.670 | 34.148 | 0.047 | 1.974 |
| Mixed/other | Remaining intervals | 345 | 14.278 | 9.326 | 0.046 | 2.317 |
| Total | | 1,411 | 56.478 | 46.989 | 0.251 | 5.147 |

- ISO call time appears in 37 stall intervals and accounts for 0.44%
  of logged stall wall time. At 14,989 it accounts for 108.65 ms of
  121.1 ms, with 15.13 ms game-thread CPU and 0.52 ms combined acquire
  and present. At 14,824 it accounts for 48.88 ms of 54.3 ms. This
  localizes two conspicuous hitches to synchronous ISO calls. The call
  timing can include descheduling, and this run cannot attribute the
  first capture's unexplained time retroactively.
- Game-thread CPU accounts for 83.2% of the logged stall wall time, and
  1,063 samples have both outside-video wall and game-thread CPU at
  least 70% of the interval. This implicates the game-thread workload
  broadly, including EE, IOP and GS work, without identifying a function.
  Vblank 2,236 repeats the CPU-heavy signature across captures (101.2
  ms process CPU in the first and 98.4 ms in the second). The second
  capture adds 98.34 ms game-thread CPU, zero ISO time and zero fence
  wait. An IPU bitstream message precedes the gap, and SPU heap
  allocation and ADPCM open messages follow it. Vblank 3,698 in the
  second capture has 97.81 ms game-thread CPU, zero ISO time and zero
  fence wait, with more nearby sound activity. These are landmarks for
  a symbolized CPU trace. Log adjacency does not assign the cost.
- The 14,989–15,451 range contains 36 stalls, including 31 heavy-submit
  samples. Twenty-nine have exactly 60 submits. At 15,451 the gap is
  89.7 ms, with 68.71 ms game-thread CPU and 21.4 ms fence wait. The
  source-line log attributes 58 blocking submits to 11761, which maps
  to `hw_rt_download()` in the captured revision. Readback is a
  concrete path to profile in this cluster.
- The final complete window at 24,541 reports 4 of 60 vblanks behind,
  21.3 ms peak slip and a 48.8 ms maximum interval. The sustained late
  degradation from the first run did not repeat. Card logs show both
  successful renames around the save update.

## Next capture

- Build and PREPARE the release kit with this change. Keep the same
  route and settings, with `ROR_STALLTRACE=1 ROR_PERFLOG=2
  ROR_HW_TEXPROFILE=1`. Record whether the image is on internal storage
  or microSD, and compare the first traversal after launch with a repeat.
- Match `[iso-stall]` lines to the following vblank interval by log order.
  Each line identifies reads taking at least 8 ms, with guest tick,
  origin, starting sector, requested and returned sector counts, seek
  result, seek wall time, read wall time, and thread CPU. Use the
  existing `[stall-detail]` ISO aggregate when multiple shorter calls
  contribute. Correlate sectors to local ISO extents if a filename is
  needed.
- Choose the mitigation from that evidence. Sequential data requests are
  candidates for bounded worker-side read-ahead into host buffers.
  Directory reads would point toward caching metadata instead. The
  current CDVD and FILEIO paths copy data to guest memory synchronously
  before scheduling their simulated replies. Moving that copy to a
  worker or delaying it until completion would change visibility and
  needs separate validation. This change preserves read and reply timing
  semantics while identifying the requests to target.

## December 7 trace-build follow-up

The next SLUS-21448 session reproduced the early cluster. The
4,200–4,400 vblank range records 697 targets and 697 waits. At vblank
4,249, the 84.2 ms interval records 57.11 ms game-thread CPU, 12.7 ms
fence wait, and zero ISO read time. Batch finish accounts for 37 of the
40 submits in that interval. Across the session there are 67,842 targets
and 67,842 waits. The I/O call rings contain boot and save calls and
offer no observation of the GS page dependencies in this cluster.
A GS replay of the heavy interval remains the way to identify the
consumer and the page ranges that could safely share a wait.

Vblank 2,236 again shows 107.73 ms of game-thread CPU with zero ISO
time and zero recorded fence wait. Steam quit via SIGINT before the
unbounded profiler wrote its samples, so this capture contains no
function-level attribution.
