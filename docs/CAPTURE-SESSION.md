# Steam Deck capture session

## Set up and PREPARE

- [ ] Emma controls two SSH shells as the Deck desktop user. The player controls the game on the Deck. Use Desktop Mode with the display set to 1920×1080 at 60 Hz. Keep the same refresh rate, power limit, and GPU clock settings for both performance captures.
- [ ] Use a Linux release kit built from merged `main` with `release/make-kit.sh` and its pinned dependencies. Use the same revision of this checkout for the log tools.
- [ ] In the game launch shell, run Bash from the checkout and enter absolute Deck paths. Use the player's SLUS-21448 image and the existing USA save-card directory. Close the launcher and any running game before copying the card.

  ```bash
  read -erp 'Linux release kit directory (contains ror-build): ' RELEASE_DIR
  read -erp 'SLUS-21448 ISO: ' USA_ISO
  read -erp 'Existing USA memory card directory (saves/SLUS-21448/mc0): ' USA_MC0
  CAP=$(mktemp -d "$HOME/ror-capture.XXXXXX")
  # The source card must contain the game's USA save directory directly.
  test -d "$USA_MC0/BASLUS-21448" || { echo 'Choose the mc0 directory itself.' >&2; exit 1; }
  mkdir "$CAP/logs" "$CAP/mc0"
  cp -a -- "$USA_MC0/." "$CAP/mc0/"
  test -d "$CAP/mc0/BASLUS-21448" || exit 1
  printf 'Capture directory: %s\n' "$CAP"
  ```

- [ ] Set `ROR_MC_DIR` to the copied `mc0` directory itself. The game looks for `BASLUS-21448` directly inside that directory.
- [ ] Attach the launch shell to the Deck's existing X11 or XWayland display. Use the local display values from Desktop Mode. If the user service manager has no `DISPLAY`, read `DISPLAY` and, if set, `XAUTHORITY` from a Konsole in that desktop session and export those values in SSH. Confirm that the game window opens on the Deck.

  ```bash
  while IFS='=' read -r key value; do
      case "$key" in
          DISPLAY|XAUTHORITY|XDG_RUNTIME_DIR) export "$key=$value" ;;
      esac
  done < <(systemctl --user show-environment)
  : "${DISPLAY:?Set DISPLAY for the Deck desktop session}"
  for var in ${!ROR_@}; do unset "$var"; done
  export ROR_MC_DIR="$CAP/mc0"
  ```

- [ ] Prepare two fresh outputs with the bundled builder. Run the prepared games directly using the launcher-equivalent flags below. The normal build keeps the trace instrumentation out of the performance runs.

  ```bash
  "$RELEASE_DIR/ror-build" --iso "$USA_ISO" --out "$CAP/trace" --trace-calls \
      >"$CAP/logs/prepare-trace.log" 2>&1
  "$RELEASE_DIR/ror-build" --check --iso "$USA_ISO" --out "$CAP/trace" --trace-calls
  "$RELEASE_DIR/ror-build" --iso "$USA_ISO" --out "$CAP/normal" \
      >"$CAP/logs/prepare-normal.log" 2>&1
  "$RELEASE_DIR/ror-build" --check --iso "$USA_ISO" --out "$CAP/normal"
  ```

- [ ] Require `up to date` for both checks. Record the kit source commit, kit hash, SteamOS version, display mode, and power settings in `logs/session.txt`.

  ```bash
  {
      git rev-parse HEAD
      cat "$RELEASE_DIR/buildkit/KITHASH"
      cat /etc/os-release
  } >"$CAP/logs/session.txt"
  ```

- [ ] In the second SSH shell, set `CAP` to the printed path. Mark the phases below as the player calls them out. Each marker records UTC, the log name, and the number of lines written at that moment.

  ```bash
  read -erp 'Capture directory: ' CAP
  mark() {
      local capture=$1
      shift
      printf '%s %s after line %s %s\n' "$(date -u +%FT%TZ)" "$capture" \
          "$(wc -l <"$CAP/logs/$capture.log")" "$*" >>"$CAP/logs/events.txt"
  }
  ```

## 1. Bucket Knight manual save and area-entry trace

- [ ] Launch from the game shell. Record from boot to exit.

  ```bash
  ROR_TRACE_IO=1 "$CAP/trace/ror-game" --iso "$USA_ISO" \
      --renderer gpu --internal 1 --fullscreen --res 1920x1080 --wide 16:9 \
      --filter bilinear --texture-filter auto --fps 0 --vsync 0 --frameskip off \
      >"$CAP/logs/01-save.log" 2>&1
  ```

- [ ] Load a save near a Bucket Knight. Mark `mark 01-save within-area-start` and move for 20 seconds without crossing an area boundary.
- [ ] Open the Bucket Knight save UI and cancel once. Mark `mark 01-save save-ui-open` and `mark 01-save save-ui-cancel`.
- [ ] Reopen it and save to a disposable slot. Mark `mark 01-save confirm-slot-N` at confirmation and `mark 01-save save-complete` after the UI reports success. Repeat in a second slot if available. Wait 10 seconds after the last save.
- [ ] In the same trace run, cross a nearby area boundary. Mark `mark 01-save crossing-AREA-A-to-AREA-B` at the crossing and `mark 01-save control-returned` when movement responds. Walk for 10 seconds after regaining control. Repeat in reverse, then revisit the destination if the route permits. Record cutscenes, loading screens, and any crossing that cannot be repeated.
- [ ] Exit with Esc after all save activity completes. Check `01-save.log` for `disc=SLUS-21448`, `[mc] write`, and `[autosave-call` lines. Create the filtered copy and keep the full log.

  ```bash
  python3 recomp/tools/autosave_trace.py "$CAP/logs/01-save.log" \
      >"$CAP/logs/01-save-windows.log"
  ```

## 2. Bus stop → Strange Hill texture dip

- [ ] Launch the normal build. Keep pacing on and leave film grain at its original strength.

  ```bash
  ROR_HW_TEXPROFILE=1 ROR_PERFLOG=2 ROR_FPSLOG=1 ROR_STALLTRACE=1 \
      "$CAP/normal/ror-game" --iso "$USA_ISO" \
      --renderer gpu --internal 1 --fullscreen --res 1920x1080 --wide 16:9 \
      --filter bilinear --texture-filter auto --fps 0 --vsync 0 --frameskip off \
      >"$CAP/logs/02-transition.log" 2>&1
  ```

- [ ] Load the nearest available save before the bus stop crossing. Mark `mark 02-transition bus-stop-baseline` and record 15 seconds of normal movement in the bus stop area.
- [ ] Mark `mark 02-transition crossing-to-Strange-Hill` as the player crosses. Mark the visible dip if observed and mark `mark 02-transition control-returned` when movement responds again. Keep moving in Strange Hill for 20 seconds.
- [ ] If the crossing is repeatable, return and repeat once in the same process. Mark the second crossing as a repeat. Keep both intervals in the same log.
- [ ] Exit with Esc. Check `02-transition.log` for `[gpu-texture]`, `[perf]`, RADV VANGOGH or the Deck GPU's reported name, and 1× with original texture filtering.

## 3. Orphanage gate stationary and moving

- [ ] Launch the normal build with the same video settings.

  ```bash
  ROR_STALLTRACE=1 ROR_PERFLOG=2 ROR_FPSLOG=1 \
      "$CAP/normal/ror-game" --iso "$USA_ISO" \
      --renderer gpu --internal 1 --fullscreen --res 1920x1080 --wide 16:9 \
      --filter bilinear --texture-filter auto --fps 0 --vsync 0 --frameskip off \
      >"$CAP/logs/03-gate.log" 2>&1
  ```

- [ ] In the preceding outdoor area, mark `mark 03-gate control-stationary` and stand still for 20 seconds. Mark `mark 03-gate control-moving` and walk for 20 seconds.
- [ ] Enter the third outdoor area and face the orphanage gate. Once control returns, mark `mark 03-gate gate-stationary` and stand still for 20 seconds with the gate in view. Mark `mark 03-gate gate-moving` and record 30 seconds walking near the gate, including an approach and a turn. Mark where the slowdown starts or clears.
- [ ] Exit with Esc. Check `03-gate.log` for `[perf]` and any `[stall]` lines with their submit sites. If no stall line triggers, keep the log and note that fact. Record the actual output size and GPU reported by both runs.

## Hand back

- [ ] Note in `session.txt` which checkpoints, slots, crossings, repeats, and symptoms were observed, plus any deviations from the profile. Include the line markers from `events.txt`.
- [ ] Package the logs only. Include the full capture logs, the filtered save log, both PREPARE console logs, `session.txt`, and `events.txt`. Review the archive for local paths or other details you want to redact before sharing.

  ```bash
  tar -C "$CAP" -czf "$CAP/deck-capture-logs.tar.gz" logs
  tar -tzf "$CAP/deck-capture-logs.tar.gz"
  ```

- [ ] Copy the archive off the Deck over SSH and attach it to the existing Codex thread. Keep the ISO, ELF, generated code, and memory-card copy on the Deck.

  ```bash
  # On Emma's machine, enter the same SSH destination and the absolute Deck CAP path.
  read -erp 'Deck SSH destination (user@host): ' DECK
  read -erp 'Capture directory on Deck: ' REMOTE_CAP
  scp "$DECK:$REMOTE_CAP/deck-capture-logs.tar.gz" .
  ```
