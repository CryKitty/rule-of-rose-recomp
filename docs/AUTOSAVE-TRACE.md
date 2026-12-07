# Trace the USA save and area-entry routines

Use a local copy of the USA disc (SLUS-21448) and a disposable copy of its
memory card. The trace build observes calls and I/O. It performs no automatic
saves. Keep the disc, extracted ELF, generated code, and memory-card files
local.

## Capture the save and transition paths

Build the release kit with `release/make-kit.sh` using the dependencies in
`release/fetch.sh`. From the repository root, with `USA_ISO`, `RELEASE_DIR`
and `USA_MC0` pointing to your disc, kit output and existing card on Linux.
Set `USA_MC0` to the `mc0` directory itself, where the USA game keeps
`BASLUS-21448` as a direct child.

```sh
trace_dir=$(mktemp -d)
test -d "$USA_MC0/BASLUS-21448" || { echo 'Choose the mc0 directory itself.' >&2; exit 1; }
mkdir "$trace_dir/mc0"
cp -a -- "$USA_MC0/." "$trace_dir/mc0/"
"$RELEASE_DIR/ror-build" --iso "$USA_ISO" --out "$trace_dir/game" --trace-calls
ROR_MC_DIR="$trace_dir/mc0" ROR_TRACE_IO=1 \
    "$trace_dir/game/ror-game" --iso "$USA_ISO" 2>"$trace_dir/usa.log"
python3 recomp/tools/autosave_trace.py "$trace_dir/usa.log" >"$trace_dir/windows.log"
```

Use a fresh output directory so this runs a clean PREPARE. `--trace-calls`
is also available on Windows and when checking the trace build's stamp.
This build adds overhead and should be kept separate from performance runs.
For an untraced baseline, omit the option and the trace environment variables.

Capture two manual saves in distinct slots at a save point and a visit to
the save UI that you cancel. Record when each action started and the save
slot used. For area entry, capture crossings in both directions, a repeat
visit and a stretch of movement within one area, including movement that
causes streaming. Note when the player regains control, plus any cutscene
or loading screen between the crossing and that point. Include the
`disc=SLUS-21448` header and the surrounding `[mc]` and `[fileio]` lines
when sharing logs.

Each successful FILEIO open and each executed MCSERV write has a snapshot
of up to 64 recent calls from the issuing EE context. The ring retains
the last 4096 calls across all contexts. It records call sites, targets,
virtual ticks, SP and the first four argument registers. It gives recent
call history. Infer callers using the call-site disassembly and verify them
against callers and return paths. If the relevant call is older than the
ring, use the existing `ROR_TRACE=1000000 ROR_TRACE_FROM=N ROR_TRACE_TO=M`
in a focused replay to log a wider window. The `[autosave-call]` sequence
counts calls from boot, as does the full call trace when both are enabled.
Use `--event '.+'` to include successful FILEIO opens outside SEQ_ENG.

## Validate candidates

Use the manual saves to work back from MCSERV write through libmc and into
the game code. Compare them to the cancelled interaction. Recover arguments,
the required game state, thread and the completion path before trying a call.
Use the transition and within-area runs to identify a scene-load caller, an
area key and a separate gameplay-control signal. A SEQ_ENG open on its own
can also be streaming, and should never arm a save.

Extract the ELF locally and point all three analysis tools at it:

```sh
GAME=ntsc ROR_ISO="$USA_ISO" recomp/tools/gamefiles.sh elf
export ROR_ELF="$PWD/build/ntsc/SLUS_214.48"
python3 recomp/disasm.py "$candidate" 64
python3 recomp/xref.py "$area_string"
python3 recomp/tools/ee_calls.py "$candidate"
```

Set `ROR_TRACE_WATCH` to a comma-separated list of up to eight aligned
hexadecimal function entries and rerun the trace build. `[autosave-watch]`
records actual generated function entries, including direct and indirect
arrivals, along with RA, SP and arguments. Verify repeat visits, streaming,
load completion, input lockout and save-point cancellation using those
markers. Earlier I/O snapshots alone cannot establish player control.

Record confirmed addresses in the appropriate `recomp/games.py` entry.
The implementation can dispatch at those constant entries in `TRACE_FN`,
with the state machine and guest invocation in `support.c`. The latch
must consume a confirmed area entry once, on the correct EE context after
control returns. Use the verified caller's ABI and completion behavior.
Back up the full saves directory before calling into any path that can
write, skip the autosave if the backup fails, and reserve a distinct slot
only after confirming the game's format and listing behavior. If the save
routine requires the save-point UI state, validate the save-point
interaction instead of invoking it cold. Until the captures establish these
contracts, keep the trace hooks observational.
