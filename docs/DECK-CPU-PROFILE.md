# Profile the vblank 2236 CPU spike on Linux

Reuse the clean `--trace-calls` PREPARE for the combined boot/menu and
autosave session. The Linux game-thread sampler is opt-in. Trace builds
retain symbols for offline resolution. The regular release executable
stays stripped.

Run the same USA boot route, starting the 1 kHz CPU sampler at vblank
2235 and stopping at the entry to vblank 2236. Keep the same controls and
renderer settings as the capture being compared. Use a separate pass from
the full guest call trace if the tracing itself changes the spike.

```sh
ROR_STALLTRACE=1 ROR_PROF="$PWD/vblank-2236.samples" \
    ROR_PROF_FROM=2235 ROR_PROF_TO=2236 \
    "$GAME" --iso "$USA_ISO" > vblank-2236.log 2>&1
python3 recomp/tools/prof.py "$GAME" vblank-2236.samples > vblank-2236-functions.txt
```

The `[profile]` line confirms the saved boundaries and sample count.
Compare it with `[stall-detail] vblank 2236` to ensure the same CPU spike
occurred. A repeatable concentration of samples in the same named host or
generated EE function identifies the code to inspect. A report dominated
by addresses outside the executable requires symbolization of the shared
libraries. Return the function summary and matching log lines. Keep the
prepared executable and raw game-derived files local.
