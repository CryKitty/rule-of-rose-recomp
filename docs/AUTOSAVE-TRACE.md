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

## December 7 USA trace findings

The captured kit `4ae10899` has 12 I/O windows plus the disc header.
The 11 FILEIO windows cover boot configuration, IOP modules, SYSTEM.INI
and LOADING.BIN. The later card open near vblank 2630 lies outside those
windows. The kit predates the card-read and directory markers staged in
PR #8.

The single write window (calls 285968440–285968503) captures the
12 KiB write associated with the successful
`dt0000010100 → dt0010010110 → dt0000010110` rename cycle.

| Call | Observed boundary |
| --- | --- |
| `00189fcc → 0024daf8` | `a0=0`, `a1=01387d80`, `a2=3000`, consistent with fd, buffer, length |
| `0024dc20 → 00261370` | `a1=6`, matching MCSERV write |
| `0026149c → 00260770` | `a0=8000000a`, matching the SIF RPC CALL command |
| `00132cc0 → 0012d18c → 001a5cc4` | Earlier game-side chain with pointer-valued arguments. Its roles and entry preconditions are unverified. |

`0024daf8` is an actionable search anchor for the low-level write only.
The descriptor was opened and the temporary filename selected before
this window. The missing contract is the caller that produces the save
buffer and chooses the slot before the first rename, including what it
reads from the save UI and what marks completion. Capture from confirmation
through the final rename on two distinct target slots, then disassemble
the common callers against the local USA ELF. To arm the coordinator also
identify an area transition and gameplay-control hook. No SEQ_ENG open
was captured here.

For default Load, the missing decision is the consumer of the game's
validated-save result that initializes the title menu cursor. Compare
the menu initialization on a loadable card and an empty or invalid card,
without entering Load Game until the initial selection is recorded.
The directory/read RPCs provide call anchors but do not themselves
validate the save or establish when the cursor initializes.

With `ROR_TRACE_IO=1`, this kit also records MCSERV open, rename, getdir
and read windows. Use `autosave_trace.py LOG --event '^\[mc\] '` to retain
them all. The default filter still selects writes and SEQ_ENG opens.
