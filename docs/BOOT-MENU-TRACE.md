# Boot and title-menu traces

The skip-splash and Load-default requests need two verified guest-code
hooks. The December 6 normal-build log confirms card I/O but has no guest
calls for the boot dispatcher, menu initialization or save validation.
Use SLUS-21448 first. Repeat on SLES-54218 before enabling any hook for it.

## Capture

- [ ] Make a clean `--trace-calls` PREPARE using the Linux release kit and
  your USA image. Make two disposable card roots, one empty and one
  containing a known-good save. Set `ROR_MC_DIR` to each `mc0` directory
  directly. Repeat later with a directory containing only icon/system data
  and with a damaged save to check false positives.
- [ ] Run to the title menu once without input and once using the game's
  normal Start skip. Record the visible boot sequences, Start press,
  title prompt and initial menu focus. Keep the frame counter or the
  frame numbers from a screenshot pass. The known USA scripted landmarks
  are in [NOTES.md](../recomp/NOTES.md). Use a fresh game process for each
  card and route.
- [ ] Capture boot lookups and the title-menu card probes. With `GAME`
  pointing to the trace build and `USA_ISO` and `CARD` set locally:

  ```sh
  ROR_MC_DIR="$CARD" ROR_TRACE_IO=1 "$GAME" --iso "$USA_ISO" >menu.log 2>&1
  python3 recomp/tools/autosave_trace.py menu.log \
      --event '^(\[mc\] (getdir|read)|\[cdvd\] search|\[fileio\] open)' >menu-io.log
  ```

- [ ] Repeat the relevant boot or title interval with a small inclusive
  vblank window to retain the call sites around the decision. The
  vblank window replaces the optional call-number window for that run.
  Choose each interval from the observed landmarks and keep it small
  because it prints every taken guest call in range.

  ```sh
  ROR_MC_DIR="$CARD" ROR_TRACE_IO=1 \
      ROR_TRACE_VBLANK_FROM="$FIRST" ROR_TRACE_VBLANK_TO="$LAST" \
      "$GAME" --iso "$USA_ISO" >menu-calls.log 2>&1
  ```

- [ ] Share the three logs plus visible landmarks, disc serial, card case
  and exact inputs. Keep the ISO, ELF and card contents local.

## Implementation checks

- [ ] Use `recomp/disasm.py`, `recomp/xref.py`, and
  `recomp/tools/ee_calls.py` against the local USA ELF via `ROR_ELF`.
  Confirm the guest boot state that exits the splash/logo sequence and
  enters the menu. Preserve initialization, card errors, and later movies
  including New Game's opening. Movie file opens alone do not prove that
  skipping the file will safely advance the state machine.
- [ ] Trace how the title menu determines valid saves and sets its initial
  selection. Use the game's validity result and set focus once per menu
  entry. Confirm a blank, disabled, wrong-edition or corrupt card leaves
  New Game selected, and that a working save defaults to Load without
  activating it. A host directory or an icon file alone does not establish
  that the game can load a save.
- [ ] Record the verified addresses in `recomp/games.py` and use the
  release source hook route. Add the launcher ini and runtime CLI options
  alongside those hooks. Keep Skip splash off by default. Enable the Load
  default on a disc only once the valid-save check above passes. Keep the
  game's original behavior for unsupported editions and verify clean
  release PREPARE.
