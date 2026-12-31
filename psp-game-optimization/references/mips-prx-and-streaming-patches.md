# MIPS PRX & Streaming Patches

Verified binary-patching rules, relocation invariants, streaming bug postmortems, and performance-patch taxonomy derived from PSP `ET_PSP_EXEC` (`e_type = 0xFFA0`) optimization.

---

## 1. Safe PRX Patching Contract

1. **Work from a decrypted `ET_PSP_EXEC` PRX:** Keep the raw decrypted binary (`raw.prx`) read-only as the baseline for diffing every word change.
2. **Parse every `SHT_PRXREL` (`sh_type == 0x700000A0`) section:**
   - Each relocation entry is 8 bytes: `(r_offset: uint32, r_info: uint32)` where `ofs_seg = (r_info >> 8) & 0xFF`.
   - Map `r_offset` to its exact file offset and VA across all loadable segments.
   - **Hard gate:** Assert `0` modified 4-byte words overlap any `SHT_PRXREL` target, AND all `.rel.*` sections remain byte-identical.
3. **Relocation-free code only:** Never patch hardcoded `0x08XXXXXX` jump/load immediates directly unless emitting valid relocations — prefer **PC-relative branches (`beq`/`bne`/`b`)** and **`$gp`-relative data accesses**.
4. **Always inspect branch delay slots:** Remember every MIPS branch (`b`, `beq`, `bne`, `jal`, `jr`) executes the instruction immediately following it! Verify both taken and fall-through paths for register clobbers (especially `$at`, `$v0`, `$a0–$a3`, `$s*`, `$ra`).
5. **Verify `orig_words` before every write:** Guard each patch site with exact expected original word(s) so a patch script never silently corrupts a different region/version (`ULES` vs `ULUS` vs v1.01/v1.02).

---

## 2. Streaming Ring-Buffer & Despawn Postmortem (Must Check Every Game!)

When expanding `StreamHeap` or increasing loaded-model caps in open-world PSP games, **two subtle engine traps** cause crashes and disappearing entities:

### Trap A — Fixed `loadedList[N]` Overflow → Use-After-Free Crash
- Many engines (e.g., RenderWare / Leeds `CStreaming::m_vehiclesLoaded[20]`) store loaded streaming IDs in a fixed-size array `N` and keep requesting random ambient models while `numLoaded <= desired`.
- Setting `desired = N` (e.g., `20` in a `20`-slot array) leaves **0 reserve slots** for mission vehicles, police, or bikes and still triggers request `N + 1`.
- When all `N` slots are pinned (`refCount > 0` or mission flag), `AddToLoadedList()` returns `0` **after** the model buffer was already unpacked in-place and bound into `ModelInfo[id]`. If the error branch resets `loadState` from `LOADED` to `READING`, cleanup (`RemoveModel`) skips `DeleteRwObject()` while freeing the underlying RAM buffer → **deterministic Use-After-Free crash**.
- **Rule:** Always leave **25–30% reserve slots** (e.g., `desired <= 15` for `N = 20`, or `14` with `2×` textures). Use a conservative fallback in `GAME.DTZ`/data files (`12` or `7`) and auto-scale upward via `movn` only when the `64 MiB` boot flag is set.

### Trap B — Queue Inflation → Emergency Visible-Entity Despawns
- Expanding `numPendingRequests` (e.g., `16 → 32`) or shortening post-stream pause cooldowns (e.g., `3 frames → 1 frame`) looks faster in benchmarks, but under `32 MiB` RAM (or heavy `2×` texture loads) it floods `StreamHeap` with pending buffers until free RAM hits `< 1%`.
- That triggers `MakeSpaceFor → DeleteRwObjectsBehindCamera`, which **actively despawns live nearby vehicles and pedestrians**.
- **Rule:** Keep `numPendingRequests` and post-world-stream pause frames conservative (stock bounds) unless telemetry proves `minFree` stays high in **both** `64 MiB` and `32 MiB` modes.

---

## 3. High-Value Lossless Optimization Taxonomy

| Area | Typical Defect | Verified Patch Pattern | Expected Gain |
|---|---|---|---|
| **Async conversion stutter** | Multiple finished models convert on the same gameplay frame (`60–120 ms` hitch on fast microSD) | In `ProcessPending`: set `bConvertedAny = 1` and exit loop after **1 conversion** when `bSyncLoad == 0` (keep loading screens uncapped) | Eliminates burst pop-in frame drops |
| **UMD/SD read chunk size** | `64 KiB` chunk cap designed for optical UMD | Raise aligned chunk cap to **`128 KiB`** (`2 × 64 KiB` FAT32 clusters) — avoid `256 KiB+` which stalls audio preemption; dual-`.AT3` voice+BGM engines `(unverified)` (`G-002`) | `2×` fewer I/O syscalls with smooth AT3 radio |
| **Async I/O priority inversion** | `sceIoChangeAsyncPriority` uses priority `0x40` (lower than `threadmain = 0x38`) | Raise to **`0x1E`** (`30`) so async audio/script reads are never starved | Stops Custom Tracks / Lua I/O stalls |
| **VBlank race stall** | `BeginFrame` executes `sceDisplayWaitVblankStart` if `sceGeDrawSync(1) == 0` right before ISR clears `bufInUse` | Replace blocking branch with `nop` (falls through to short `500 µs` wait) | Saves **`16.67 ms`** random hitches |
| **Main-loop yield floor** | Singleplayer `g_minYieldSec = 1.0 ms` (`0x3A83126F`) vs `0.1 ms` during streaming | Lower to `0.1 ms` (`0x38D1B717`) | Reclaims **`0.9 ms/frame`** on CPU-bound scenes |
| **Blocking poll sleep** | `CWorldStream` sleeps `1000 µs` between completion checks | Lower to `200 µs` | Faster world-sector stall recovery |
| **Dead DevKit syscalls** | Leftover `sceKernelSetGPO` LED calls, discarded FP seek-time models, dead timing syscalls | Branch cleanly past dead calls; fuse `Seek → Read` into one iteration | Saves **`8–9` syscalls per seek** |
| **Boot splash sleeps** | Hardcoded `MEMCARD` / logo `sceKernelDelayThread(2_000_000)` | Trim to `50_000 µs` (`0.05 s`) | Saves **`~1.95 s`** per cold boot |
| **Retail state bugs** | e.g., safehouse garage exit wiping `aCarsInSafeHouse` when `m_eGarageState == 0` | Return early (`jr $ra; nop`) on the redundant wipe call | Fixes disappearing saved cars |

---

## 4. `30 FPS` Physics & Mission-Timer Audit (Before Any FPS Unlock)

Before ever patching a `30 FPS` frame pacer (`sltiu $a0, $a0, 2 -> 1`), verify:
1. Are vehicle acceleration, braking, suspension damping, aircraft/boat drag, or swimming speeds scaled by frame count instead of `dt`?
2. Do scripted mission countdowns, fire/damage ticks, or AI steering assume `30 Hz` vblank cadence?
3. Can real PSP-3008 `166 MHz` GE fillrate actually sustain `60 FPS` across downtown traffic, night rain, and explosions — or will unlocking cause harsh `30 ↔ 60 FPS` frame-pacing judder?

When any answer is "yes", keep the **authentic `30 FPS` lock** and invest headroom into eliminating frame drops, microSD stutters, and visual quality.
