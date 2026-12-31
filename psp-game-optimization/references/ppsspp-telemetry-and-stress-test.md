# PPSSPP Telemetry & Multi-District Stress Testing

How to run automated, reproducible gameplay stress tests and capture live memory/streaming counters in **portable PPSSPP** across both `64 MiB` (`MEMSIZE=1`) and `32 MiB` (`PSPModel=0`) fallback modes.

---

## 1. Launching Portable PPSSPP Cleanly

- Always resolve ISO paths to **absolute paths** (`Path(iso).resolve()`) before launching `PPSSPPWindows64.exe` with `cwd=PPSSPP_DIR` — bare filenames silently fail to boot and leave PPSSPP on its main menu (`clk=00:00`).
- Launch with `--disable-config-bool=IgnoreBadMemAccess` so any null-pointer dereference or Use-After-Free immediately halts the CPU and surfaces via `cpu.status().stepping` instead of silently continuing.
- For `32 MiB` fallback testing, force `PSPModel=0` (PSP-1000) in the test config/flags and assert the game's boot probe records `hmFlag == 0` and `StreamHeap < 16 MiB`.

---

## 2. Critical Lesson: Non-Halting MIPS Counter Trampolines (Not WebSocket Breakpoints!)

> [!CAUTION]
> **Do NOT use halting WebSocket `cpu.breakpoint.*` during active multi-minute gameplay loops.** Over TCP, rapid breakpoint hits race WebSocket `ws.call` request tickets and time out or deadlock the emulator.

Instead, inject **6-instruction non-halting MIPS counter trampolines** directly into verified unused user RAM (e.g., `0x08803E00..0x08803F7F` before the `0x08804000` EBOOT load base) and patch the target call/branch site with a jump to the trampoline:

```text
# Example counter trampoline template (adjust registers so zero live regs are clobbered)
addiu $sp, $sp, -16
sw    $at, 0($sp)
sw    $t0, 4($sp)
lui   $at, 0x0880
lw    $t0, COUNTER_OFF($at)
addiu $t0, $t0, 1
sw    $t0, COUNTER_OFF($at)
lw    $t0, 4($sp)
lw    $at, 0($sp)
addiu $sp, $sp, 16
<original displaced instruction>
j     RESUME_VA
nop
```

*Benefits:* `0` TCP round-trips per hit, `100%` real-time speed, zero deadlocks, exact hardware-accurate counts read back once per test leg via normal memory reads.

Key counters to hook:
- **Ring-buffer overflow:** Branch where `AddToLoadedVehiclesList()` (or equivalent) returns `0` (must be **`0`**).
- **Emergency visible-entity delete:** Function called by `MakeSpaceFor` / `DeleteRwObjectsBehindCamera` on live vehicles and peds (must be **`0`** in `64 MiB` mode).
- **Normal distance/offscreen cull:** Baseline reference counter (proves active traffic cycling is working normally).
- **Pending request high-water mark:** Max `numPendingRequests` observed during fast travel.

---

## 3. Verifying True Entity Pools (Avoid the `CPedPool` / `CVehiclePool` Mix-Up!)

When scripting gameplay actions (like entering nearby cars or checking traffic density):
- Double-check pool pointer offsets and struct strides in disassembly (e.g., in GTA:VCS `ULES-00502`, `CPedPool` is `*(gp - 15976)` stride `0x0D10` where slot `0` is the player, while `CVehiclePool` is `*(gp - 15972)` stride `0x0820`).
- Confirm player-in-vehicle state directly via entity fields (`CPed::m_pVehicle` + state enum) rather than guessing from coordinates.
- Remember analog stick Y-axis polarity in PPSSPP input injection (`y=1.0` forward sprint on foot).

---

## 4. Multi-District Stress Matrix & Pass Criteria

Run at `100%` real-time speed across 4 diverse lighting/streaming conditions (`~34–40 s` per leg):
1. **Daytime base / dense static area** (`12:00`, clear).
2. **Mainland sunset traffic** (`19:30`, clear, high vehicle spawn density).
3. **Bridge crossing at dusk** (`20:30`, light weather — hardest island-streaming transition).
4. **Night rainstorm** (`22:30`, heavy rain — worst-case GE fillrate, wet reflections, coronas).

Minimum automated assertions before shipping any build:

| Metric | `64 MiB` (`MEMSIZE=1`) | `32 MiB` Fallback (`PSPModel=0`) |
|---|---|---|
| `crashed` | `False` | `False` |
| `overflow_ring_buffer` | `0` | `0` |
| `emergency_veh_del` | `0` | `0` (report tight `2×` builds honestly) |
| `emergency_ped_del` | `0` | — |
| `StreamHeap` total | `>= 30 MiB` (`~34.85 MiB` typical) | `< 16 MiB` (`~4.75 MiB` typical) |
| `StreamHeap` `minFree` | `>= 10 MiB` (`20–29 MiB` healthy) | `> 0` (stable without UAF) |
| `desired_veh` cap | Upgraded cap with `>= 5` reserve slots | Conservative DTZ fallback cap |
| `max_loaded_veh` | `< ring_buffer_capacity` (e.g., `<= 19`) | `< ring_buffer_capacity` |
| Live distance & traffic | Player actively moves across world + pool active | Player actively moves across world |

Capture a `480×272` proof screenshot at the end of each leg and inspect visually when graphics patches are also present. Write a JSON summary report per run for regression tracking.
