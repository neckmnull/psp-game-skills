---
name: psp-game-optimization
description: >-
  Optimize PlayStation Portable (PSP-1000/2000/3000/Go/Street, ARK-4 or PRO-C2 CFW, and PPSSPP)
  games for locked framerate, 64 MiB High-Memory expansion, microSD streaming anti-stutter,
  Allegrex CPU/GE sync efficiency, lossless ISO9660 and zlib/IMG archive rebuilding, and
  contiguous hardware-verified USB deployment without degrading gameplay or save compatibility
  (оптимизация игр PSP, пролаги с карты памяти, 64 МБ RAM, пересборка ISO, ARK-4).
---

# PSP Game Optimization

## 0. Before Anything: Read `LEARNINGS.md`

Read **User preferences** and **Open gaps** in `LEARNINGS.md` first (skim the log only when your task touches the same subsystem). Preferences override defaults below; open gaps mark values that still lack primary proof and must be tagged `(unverified)`.

End-to-end engineering runbook for optimizing real-hardware PSP games (especially **PSP-2000/3000/Go/Street** with `64 MiB RAM` on `ARK-4`/`PRO-C2` and fast microSD storage) while preserving **100% lossless gameplay**, physics fidelity, audio, and save compatibility.

## Non-Negotiable Invariants

1. **Never modify the retail source ISO.** Always keep the original retail dump untouched as a golden reference and read-only diff base.
2. **Preserve save compatibility (`DISC_ID`).** Keep `PARAM.SFO` `DISC_ID` identical to retail so all existing `ms0:/PSP/SAVEDATA/<DISC_ID>*` saves load cleanly. Differentiate builds via ISO filename, `PARAM.SFO` `TITLE`, and custom XMB artwork (`ICON0.PNG` / `PIC1.PNG`).
3. **Zero `SHT_PRXREL` collisions.** Decrypt `~PSP` `EBOOT.BIN` to `ET_PSP_EXEC` (`e_type = 0xFFA0`) and assert `0` modified words intersect any relocation entry (`sh_type = 0x700000A0`).
4. **Mandatory `32 MiB` fallback safety.** Every `64 MiB` memory or pool expansion must auto-detect available User Partition 2 RAM at boot and stay safe on `32 MiB` PSP-1000 or misconfigured CFW (`highmem, off`).
5. **Audit frame-rate coupling before unlocking FPS.** Never blindly patch a `30 FPS` frame pacer (`sltiu 2 -> 1`) if vehicle physics, braking, swimming, animations, or mission timers are coupled to `30 Hz` vblanks — prioritize locked, stutter-free native `30 FPS` over unstable judder.
6. **Hardware-verified USB writes.** Copy uncompressed `.ISO` files contiguously (`SetEndOfFile` pre-allocation) and confirm unbuffered (`FILE_FLAG_NO_BUFFERING`) `SHA-256` read-back before calling deployment done.

## 6-Phase End-to-End Workflow

### Phase 1 — Static ISO, Archive & PRX Audit
- Parse the ISO9660 directory tree, L/M Path Tables, `CD-XA001` system-use tags, and file sizes. Identify optical padding (`SMALLPAD`), `SYSDIR/UPDATE/*`, zeroed stubs, and SHA-256 duplicate files.
- Decrypt `EBOOT.BIN` to `ET_PSP_EXEC` (`4.6 MiB`-class ELF), map segments (`VA <-> PRX offset`), and extract the complete `SHT_PRXREL` relocation table.
- Disassemble key subsystems:
  - Memory managers (`MainMem`, `StreamingHeap`, fixed `4.00 MiB` kernel `VolatileHeap` via `sceKernelVolatileMemLock`).
  - Streaming/I/O threads (`UmdStreamThread`, async `sceIo*` priorities, request queues, loaded-asset ring buffers).
  - Frame pacing & GE sync (`BeginFrame`, `sceGeDrawSync`, `sceDisplayWaitVblankStart`, yield timers).
- Audit sub-archives (`.IMG`, `.DTZ`, `.LVZ`, audio header tables such as `AT3HED*.BIN`) for unaligned chunks (`off % 2048 != 0`), duplicate assets, and in-place decompression headroom.
- See [MIPS PRX & Streaming Patches](./references/mips-prx-and-streaming-patches.md) and [ISO9660 Archives & USB Deploy](./references/iso9660-archives-and-usb-deploy.md).

### Phase 2 — Dual-Mode `32/64 MiB` RAM Expansion & CFW Config
- Probe free Partition 2 RAM once at boot via `sceKernelMaxFreeMemSize() >> 24`:
  - `0` (`< 16 MiB` free) → `32 MiB` fallback mode (stock `MainMem` + conservative asset caps).
  - `>= 2` (`64 MiB` mode) → cap `MainMem` at a comfortable fixed ceiling (e.g., `14.00 MiB`) so the entire remaining `~28–35 MiB` flows into `StreamingHeap` (`~6×–7×` retail cache!).
- Store the flag byte in a verified **unused `.sdata` byte** (`0` xrefs, `0` relocs, `$gp`-relative) — double-check adjacent DevKit simulation bytes are untouched.
- Auto-scale `desiredNumLoaded` caps (e.g., vehicles/models) **only** in `64 MiB` mode while always leaving **25–30% reserve slots** inside any fixed-capacity `loadedList[N]` ring buffer.
- Set **both** `PARAM.SFO` `MEMSIZE = 1` (`uint32` `0x0404`, sorted keys, unlocks `64 MiB` in PPSSPP) **and** `<DISC_ID>, highmem, on` + `overclock, on` + `mscache, on` + `infernocache, off` in the **active** `ARK-4` `SETTINGS.TXT` (watch the non-merging path-priority trap!).
- Full details: [ARK-4 CFW & 64 MiB RAM](./references/ark4-cfw-and-64mb-ram.md).

### Phase 3 — Allegrex CPU, GE Sync & 4-Layer MicroSD Anti-Stutter
Apply only verified, relocation-clean patches targeting real bottlenecks:
1. **Per-frame async conversion pacing:** Cap async model/texture conversions in live gameplay to `1 model/frame` (leaving synchronous loading screens uncapped) to eliminate `60–120 ms` frame spikes when fast microSD delivers bursts of models simultaneously.
2. **Cluster-matched I/O chunks:** Tune `UmdStreamThread` read cap to `128 KiB` (`2 × 64 KiB` FAT32 clusters) — cuts syscall overhead 2× vs `64 KiB` while halving bus-hold / audio-preemption pauses vs `256 KiB`.
3. **Async I/O priority inversion fix:** Ensure `sceIoChangeAsyncPriority` runs at higher priority (lower integer, e.g., `0x1E`) than `threadmain` (e.g., `0x38`) so custom audio tracks & script I/O never starve under CPU load.
4. **Sync, polling & dead-call cleanup:**
   - Remove VBlank `16.67 ms` race stalls in `BeginFrame` when `sceGeDrawSync(1) == 0`.
   - Trim excessive main-loop yield floor (`g_minYieldSec`, e.g., `1.0 ms -> 0.1 ms`) and blocking world-stream polls (`1000 µs -> 200 µs`).
   - Fuse `Seek -> Read` into one loop iteration and skip dead DevKit `sceKernelSetGPO` / discarded timing model syscalls (saves `8–9` syscalls per seek).
   - Trim hardcoded splash sleeps (`MEMCARD` `2.0 s / 1.0 s -> 0.05 s`) for faster cold boot.
5. **Prevent emergency visible-entity despawns:** Keep pending-request queues (`numPendingRequests`) and post-stream pauses at safe bounds so `StreamHeap` never hits `99%` and invokes `MakeSpaceFor -> DeleteRwObjectsBehindCamera`.
- Full patch taxonomy and ring-buffer Use-After-Free postmortem: [MIPS PRX & Streaming Patches](./references/mips-prx-and-streaming-patches.md).

### Phase 4 — Lossless ISO9660 & Archive Rebuilding
- Keep the image as an **uncompressed `.ISO`** — never `.CSO`/`.ZSO` for open-world streaming titles where Allegrex CPU decompression causes hitches during fast traversal.
- Strip dual-layer optical padding, `SYSDIR/UPDATE/*`, zeroed dummy bins, and deduplicate byte-identical files across shared ISO9660 extents.
- Deduplicate repeated sub-archive chunks (e.g., world `DLRW`) into a compact Hot Pool + apply spatial sector ordering (`HBand`) so neighboring blocks sit in adjacent microSD clusters.
- Align **every** streaming sub-chunk to `2048 B` (`0` split reads) and every `.IMG` file to `32 KiB`/`64 KiB` FAT32 cluster boundaries.
- Recompress zlib streams (`.DTZ`, `.LVZ`) with `7z -mx=9 -mfb=258 -mpass=15`, **strictly gated** by an in-place `sceDeflateDecompress` simulator proving `min_gap >= 16 B` so compressed read cursor never overtakes write cursor.
- Use **in-place pre-allocated LBA slot patching** (`EBOOT.BIN`, `PARAM.SFO`, `GAME.DTZ`) for sub-second iteration when testing PRX or cap tweaks without rewriting a 1 GiB ISO.
- Detailed invariants and checklist: [ISO9660 Archives & USB Deploy](./references/iso9660-archives-and-usb-deploy.md).

### Phase 5 — Independent Verification & Multi-District PPSSPP Stress Testing
1. **Static verifier:** Run a standalone read-only verifier checking ISO9660/PVD/VDT/Path Tables/`CD-XA001`/alignments, `0` `SHT_PRXREL` collisions, `PARAM.SFO` key sorting & `MEMSIZE=1`, `GAME.DTZ`/`LVZ` nested streams & `min_gap >= 16 B`, `0` unaligned archive chunks, and audio header table byte-identity. Target: **`0 FAILED`**.
2. **Runtime gameplay stress test (PPSSPP WebSocket):**
   - Test **both** `64 MiB` mode and `32 MiB` fallback (`PSPModel=0`).
   - Do **not** rely on halting WebSocket breakpoints during active gameplay (ticket races hang over TCP). Instead, disable `IgnoreBadMemAccess` to catch crashes via `cpu.status().stepping` and inject **6-instruction non-halting MIPS counter trampolines** in verified unused user RAM to count ring-buffer overflows, emergency entity deletions, and normal evictions.
   - Drive/sprint across multiple districts, lighting/weather transitions, and bridge crossings; assert `crashed == False`, `overflow == 0`, `emergency_veh_del == 0`, `emergency_ped_del == 0`, expected `StreamHeap` size, and healthy free headroom.
- Full harness guide: [PPSSPP Telemetry & Stress Testing](./references/ppsspp-telemetry-and-stress-test.md).

### Phase 6 — Contiguous Hardware-Verified USB Deployment
- Verify free space on the mounted PSP drive and capture a protected-files snapshot (`size + mtime_ns`) covering retail ISOs, user `SAVEDATA`, and existing plugins (e.g., analog stick calibration).
- For already-present ISOs of identical size, run unbuffered `SHA-256` and skip rewriting identical files (cuts single-ISO updates to ~3 min over USB 2.0).
- Pre-allocate changed/new ISOs contiguously via Win32 `CreateFileW` + `SetFilePointerEx` + `SetEndOfFile`, write sequentially, `FlushFileBuffers`, then run full **`FILE_FLAG_NO_BUFFERING`** `16 MiB` `VirtualAlloc`-aligned `SHA-256` read-back (`[MATCH]`).
- Auto-configure the active `ARK-4` `SETTINGS.TXT` (with `.bak` backup once) and verify the protected-files snapshot is unchanged.
- Remind the user to run **`SELECT → Reset VSH`** once on the PSP (so `ARK-4` reloads `SETTINGS.TXT` from RAM cache) and advise using a single-slot microSD adapter formatted `FAT32` with `64 KiB` clusters and WLAN `OFF`.
- Installer spec: [ISO9660 Archives & USB Deploy](./references/iso9660-archives-and-usb-deploy.md).

## File Map (Load on Demand)

| File | Read when |
|---|---|
| `LEARNINGS.md` | **Every task**: user preferences, open gaps (`G-001`–`G-003`), and evidence-backed log (`L-001`–`L-005`) |
| `references/ark4-cfw-and-64mb-ram.md` | `SETTINGS.TXT` priority trap, `infernocache` theft & sleep bug, `PRO-C2` fallback, plugin safety, and `$gp`-relative `32/64 MiB` boot probe |
| `references/mips-prx-and-streaming-patches.md` | `SHT_PRXREL` safety, delay slots, fixed ring-buffer Use-After-Free prevention, anti-stutter pacing, I/O/sync optimizations, and `30 FPS` physics audit |
| `references/iso9660-archives-and-usb-deploy.md` | PSP UMD/ISO9660 invariants, Hot-Pool + `2048 B` alignment, in-place deflate gap simulation, LBA slot patching, and Win32 contiguous unbuffered USB sync |
| `references/ppsspp-telemetry-and-stress-test.md` | WebSocket automation, non-halting MIPS counter trampolines, multi-district test matrix, and `64 MiB` / `32 MiB` assertions |
| `scripts/validate.py` | Zero-dependency integrity checker (`--self-test` tests the checker; `--sync-global` validates and syncs to installed skill roots) |

## Self-Improvement Loop (Run at the End of Every Task)

This skill improves only from verified evidence, never guesses. Before finishing any task, check whether any trigger fired:

| Trigger | Action |
|---|---|
| User corrected a priority, hardware target, or workflow default | Add or refine **User preferences** in `LEARNINGS.md` (`user-preference`) |
| A rule, offset pattern, CFW quirk, or test technique proved wrong or failed at runtime | Patch the narrowest affected `references/*.md` file in place and log `fixed` |
| You had to guess/infer a value missing from the references | Mark it `(unverified)` in output, add/update **Open gaps**, and log `open` |
| An open gap matters to this task and you have source/hardware/PPSSPP proof | Write the verified result into the reference, remove the gap, and log `fixed` with source/test details |
| A new CFW release, driver bug, or tool version surfaced | Update the relevant reference line and log it |

**Evidence levels** (`- Evidence:` must start with one of these):
- `verified-source` — confirmed directly in disassembly, game binaries, or official CFW/SDK source code (include file/URL/VA).
- `verified-test` — measured by static verifier, PPSSPP telemetry, or real PSP hardware (include exact metrics).
- `user-preference` — explicitly stated by the user (changes defaults only, never hardware facts).
- `inferred` — unconfirmed reasoning (only allowed for `open` gaps and `(unverified)` notes; `validate.py` rejects `fixed` + `inferred`).

**How to apply a skill update**
1. Edit the affected reference file (keep existing `(unverified)` / `(conflict)` markers unless proved).
2. Append the next sequential `### L-NNN · YYYY-MM-DD · fixed|open|preference` entry with `- Context:`, `- Problem:`, `- Fix:`, and `- Evidence:` lines to `LEARNINGS.md`.
3. Run `python scripts/validate.py --sync-global` (and `--self-test` if editing the validator) and fix any error.
4. Report in one line: `Skill updated: L-NNN (what changed).`

**Hygiene:** Don't log trivia, merge duplicates, never rename the skill, keep frontmatter `description <= 1024` chars, and never remove a reference warning without `verified-source` or `verified-test` evidence.
