# LEARNINGS: what real use taught psp-game-optimization

Read **User preferences** and **Open gaps** before starting any task (§0 of `SKILL.md`), and append evidence-backed entries at the end of every task (Self-Improvement Loop in `SKILL.md`). Keep the top two sections short; keep the log evidence-gated.

## User preferences (apply unless the current request says otherwise)
- Target hardware: real **PSP-3008** (`64 MiB RAM`, `ARK-4` CFW, fast `FAT32` `64 KiB`-cluster single-slot microSD) verified alongside portable PPSSPP.
- Priority order: locked, hitch-free in-game framerate and streaming responsiveness first; lossless `.ISO` size reduction second (never use `.CSO`/`.ZSO` for heavy open-world streaming titles).
- Non-destructive side-by-side deployment: preserve `PARAM.SFO` `DISC_ID` for savegame compatibility; never overwrite retail ISOs, user `SAVEDATA`, or analog-stick calibration plugins (e.g., `macrofire.prx`).
- Mandatory verification before USB upload: independent static ISO/PRX verifier (`0 FAILED`) plus multi-district PPSSPP gameplay stress tests in both `64 MiB` and `32 MiB` fallback modes.
- Keep skill text in English; communicate with the user in their language with clickable file links.

## Open gaps (no trusted value yet: mark `(unverified)` if used, and close when proved by source/test)
- G-001 Post-2026 `ARK-4` nightly `infernocache` behavior if artificial cache-hit delay (`sceKernelDelayThread(MAX(512, len/16))`) changes in future `core/inferno/isocache.c` revisions (`(unverified)` on future nightlies; verified active in 2026 source).
- G-002 Optimal `UmdStreamThread` / Criware `CPK` read chunk cap (`128 KiB` vs `64 KiB`) in titles streaming two concurrent `.AT3` voice + BGM tracks (`(unverified)` for dual-AT3 engines; `128 KiB` verified optimal on single-AT3 radio + `.IMG` world streaming).
- G-003 Exact User Partition 2 free-byte ceiling on PSP Go internal storage (`ef0:` driver vs `ms0:`) with `highmem, on` and `infernocache, off` (`(unverified)` on `ef0:`; verified `51–55 MiB` P2 / `34.85 MiB` `StreamHeap` on `ms0:` and PPSSPP).

## Log
Entry format: `### L-NNN · YYYY-MM-DD · fixed|open|preference`, followed by `- Context:`, `- Problem:`, `- Fix:`, and `- Evidence:` lines.

### L-001 · 2026-12-31 · fixed
- Context: GTA: Vice City Stories (`ULES-00502` EU v1.02) `ULTRA V2` build running with `ms_desiredNumVehiclesLoaded = 20` inside `GAME.DTZ @ 0x326E4C`.
- Problem: `CStreaming::m_vehiclesLoaded[20]` only holds 20 slots and `StreamVehiclesAndPeds` keeps requesting ambient vehicles while `numLoaded <= desired`. At `desired = 20`, `AddToLoadedVehiclesList` returned `0` after `LoadVehicleModel` had unpacked the `RpClump` in-place; resetting `loadState` from `1` to `3` made `RemoveModel` free `pBuf` without `DeleteRwObject()`, causing a deterministic Use-After-Free crash.
- Fix: Recorded `sceKernelMaxFreeMemSize() >> 24` in unused `.sdata` byte `-1835($gp)` at boot, reverted `GAME.DTZ` fallback to `12` (`7` for `2×` upscale), and auto-scaled `ms_desiredNumVehiclesLoaded` via `movn` to `15` (`14` for `2×` upscale) in `64 MiB` mode so `5–6` reserve slots remain free.
- Evidence: verified-source and verified-test (`ULES-00502` disassembly + `0` reloc collisions + 6/6 PPSSPP runs with `ov20 = 0` and `crashed = False`).

### L-002 · 2026-12-31 · fixed
- Context: Real PSP-3008 (`ARK-4` CFW) running patched builds alongside `Patch L` (`numPendingRequests 16 → 32`) and `Tick_Pause 3 → 1` frame.
- Problem: Because `ARK-4` ignores `PARAM.SFO` `MEMSIZE=1` for ISOs (`apitype == 0x120`) and `ULES00502, highmem, on` was missing from active `SETTINGS.TXT`, the console booted with only `4.75 MiB` `StreamHeap` (instead of `34.85 MiB`). Combined with `desired = 20` and inflated pending queues, `StreamHeap` hit `99%` and constantly invoked `MakeSpaceFor -> DeleteRwObjectsBehindCamera`, despawning nearby vehicles.
- Fix: Reverted `numPendingRequests` (`32 → 16`, `sltiu 33 → 17`) and `Tick_Pause` (`1 → 3` frames), wrote both `PARAM.SFO` `MEMSIZE=1` and `SETTINGS.TXT` `ULES00502, highmem, on` + `infernocache, off`, and updated the `references/ark4-cfw-and-64mb-ram.md` and `references/mips-prx-and-streaming-patches.md` rules.
- Evidence: verified-source and verified-test (`ARK-4` `core/systemctrl/src/plugin.c` audit + PPSSPP 4-district `64 MiB` suite: `StreamHeap = 34.85 MiB`, `20.43–29.28 MiB` free, `emVehDel = 0`, `emPedDel = 0`).

### L-003 · 2026-12-31 · fixed
- Context: Automated USB deployment to a PSP-3008 running a Full Flash `ARK-4` installation (`ms0:/PSP/SAVEDATA/ARK_01234` absent, `ms0:/SEPLUGINS` present without `SETTINGS.TXT`).
- Problem: The installer only updated `SEPLUGINS/SETTINGS.TXT` if it already existed, skipping automatic `highmem, on` activation on Full Flash setups.
- Fix: Updated the `ARK-4` auto-configurator rule to create `ms0:/SEPLUGINS/SETTINGS.TXT` (seeded with safe global defaults) whenever `ARK_01234` is absent and `SEPLUGINS/` exists, while still keeping `.bak` backups for pre-existing files.
- Evidence: verified-test (deployed to live PSP-3008 `E:\SEPLUGINS\SETTINGS.TXT` with `61/61` protected files untouched and `4/4` `FILE_FLAG_NO_BUFFERING` `SHA-256` matches).

### L-004 · 2026-12-31 · fixed
- Context: Multi-minute automated gameplay stress testing on portable PPSSPP v2.0.2 over WebSocket.
- Problem: Halting WebSocket breakpoints (`cpu.breakpoint.*`) raced TCP `ws.call` request tickets under rapid hits during live gameplay, causing timeouts and hangs.
- Fix: Replaced halting breakpoints with `--disable-config-bool=IgnoreBadMemAccess` (catching crashes via `cpu.status().stepping`) plus 6-instruction non-halting MIPS counter trampolines placed in verified unused user RAM (`0x08803E00..0x08803F7F`). Documented in `references/ppsspp-telemetry-and-stress-test.md`.
- Evidence: verified-test (completed full 4-district `64 MiB` and `32 MiB` stress runs at `100%` real-time speed with zero debugger hangs).

### L-005 · 2026-12-31 · fixed
- Context: Automated PPSSPP launcher and entity-pool vehicle-boarding probe in `ppsspp_gameplay_test.py`.
- Problem: Passing a bare ISO filename when `cwd=PPSSPP_DIR` left PPSSPP idle on its menu (`clk=00:00`), and confusing `CPedPool` (`*(gp - 15976)`) with `CVehiclePool` (`*(gp - 15972)`, stride `0x0820`) matched player slot 0 instead of real vehicles.
- Fix: Always resolve ISO paths via `Path(iso).resolve()` and verify pool pointers/strides in disassembly plus direct `CPed::m_pVehicle` (`+0x480`) checks before scripting gameplay actions.
- Evidence: verified-test (reliably booted in `8.2–10.3 s` and drove `460–655 m` across 4 districts per run with `poolVeh = 13–16`).
