# ARK-4 CFW & 64 MiB High-Memory Guide

Reference for unlocking and stabilizing the extra `32 MiB` RAM on **PSP-2000/3000/Go/Street** (User Partition 2 expanded from `24 MiB` to `51–55 MiB`) under **`ARK-4`** and **`PRO-C2`**.

---

## 1. Why `PARAM.SFO` `MEMSIZE=1` Alone Is Not Enough

`ARK-4` (`core/systemctrl/src/plugin.c`) only honors `PARAM.SFO` `MEMSIZE=1` for homebrew (`apitype == 0x141 / 0x152`). Retail and patched UMD/ISO backups boot with `apitype == 0x120`, where `MEMSIZE` is **ignored**.

Therefore, apply **both**:
1. **`PARAM.SFO` `MEMSIZE = 1`** (`uint32`, format `0x0404`, `len=4/max=4`, **strictly ASCII-sorted keys**): unlocks `64 MiB` RAM automatically inside **PPSSPP** and compatible loaders.
2. **CFW High-Memory Rule**:
   - **`ARK-4`:** `<DISC_ID>, highmem, on` in the **active** `SETTINGS.TXT` (e.g., `ULES00502, highmem, on`).
   - **`PRO-C2`:** `SELECT → Recovery Menu → Advanced → Force High Memory Layout → Enabled`.

---

## 2. The Non-Merging `ARK-4` `SETTINGS.TXT` Path-Priority Trap

Unlike `PLUGINS.TXT`, **`ARK-4` does NOT merge multiple `SETTINGS.TXT` files.** It opens the first matching file from this list and ignores the rest:

1. **`ms0:/PSP/SAVEDATA/ARK_01234/SETTINGS.TXT`**
   - Active whenever the `ARK_01234` folder exists on `ms0:` (or `ef0:` on PSP Go) — standard Live and cIPL installs.
   - **Trap:** If `ARK_01234/` exists, `ms0:/SEPLUGINS/SETTINGS.TXT` is **completely ignored**.
2. **`ms0:/SEPLUGINS/SETTINGS.TXT`**
   - Active only when `ARK_01234/` does **not** exist (e.g., Full Flash Install).
3. **`flash1:/SETTINGS.TXT`**
   - Fallback when neither (1) nor (2) can be opened.

`ARK-4` evaluates lines **top-to-bottom**, so append game-specific overrides at the **very bottom** of the active file to override global `always, ...` rules or built-in defaults.

### Recommended `SETTINGS.TXT` Profile

Keep `infernocache, on` globally if the user plays compressed `.CSO` titles, then explicitly turn it **off** for the optimized uncompressed `.ISO`:

```text
# Global PSP-3008 defaults (ARK-4)
always, usbcharge, on
always, overclock, on
always, mscache, on
always, infernocache, on

# <DISC_ID> — PSP-3008 Optimal Profile (64 MiB, uncompressed ISO)
ULES00502, highmem, on
ULES00502, overclock, on
ULES00502, infernocache, off
ULES00502, mscache, on
```

Always create a one-time `.bak` backup before editing an existing `SETTINGS.TXT`, and **always run `SELECT → Reset VSH`** (or reboot) after disconnecting USB so `ARK-4` reloads `SETTINGS.TXT` into RAM.

---

## 3. Why `infernocache, off` Is Mandatory for Fast MicroSD + `highmem, on`

Auditing `ARK-4` `core/inferno/isocache.c` exposes two severe penalties when `infernocache, on` is combined with `highmem, on` on an uncompressed `.ISO`:

1. **`8 MiB` Partition 2 theft:** `ARK-4` places the `128 × 64 KiB` cache buffer at the top of User Partition 2 (`iso_cache_partition = 2`), shrinking a `~28–35 MiB` `StreamingHeap` down by `8 MiB`.
2. **Artificial cache-hit sleep:** On **every** cache hit, Inferno executes:
   ```c
   sceKernelDelayThread(MAX(512, len / 16));
   ```
   That inserts **`4.1 ms` of forced sleep per `64 KiB` hit** and **`16.4 ms` per `256 KiB` hit** (nearly an entire `30 FPS` frame!), plus `O(128)` LRU aging and `64 KiB` read-amplification on misses.

On a fast `FAT32` `64 KiB`-cluster microSD with an uncompressed `.ISO`, letting the game cache **decompressed** assets in full `~28–35 MiB` `StreamingHeap` with `infernocache, off` and `mscache, on` beats Inferno cache in both speed and RAM headroom. *(Note: re-verify `core/inferno/isocache.c` on post-2026 `ARK-4` nightlies `(unverified)`, and re-measure exact Partition 2 free-byte ceilings on PSP Go `ef0:` internal storage `(unverified)` — `G-001`, `G-003`.)*

---

## 4. Dual-Mode `32/64 MiB` Boot Probe (`$gp`-Relative MIPS Pattern)

Never assume `highmem, on` is active. Probe `sceKernelMaxFreeMemSize()` once during heap init and record `(maxFreeBytes >> 24)` in a verified unused `.sdata` byte:

- In `32 MiB` mode (`highmem, off` or PSP-1000), `maxFreeBytes < 16 MiB` → `flag = 0`.
- In `64 MiB` mode (`highmem, on` or PPSSPP `MEMSIZE=1`), `maxFreeBytes >= 32 MiB` → `flag >= 2`.

```text
# Heap Init (runs once at boot)
jal   sceKernelMaxFreeMemSize     # $v0 = max contiguous free bytes in Partition 2
nop
srl   $a1, $v0, 24                # $a1 = 0 (32 MiB) or >= 2 (64 MiB)
sb    $a1, -UNUSED_SDATA_OFF($gp) # persist for later auto-scalers (0 relocs, $gp-relative)
```

Then cap `MainMem` cleanly when `flag != 0` (e.g., fixed `14.00 MiB` instead of `sceKernelMaxFreeMemSize() - 0x530000`) so the entire remaining `~28–35 MiB` belongs to `StreamingHeap`. Downstream systems read `lbu $a1, -UNUSED_SDATA_OFF($gp)` and use `movn` to upgrade caps (such as `ms_desiredNumVehiclesLoaded`) only when `flag != 0`.

> [!WARNING]
> Before picking an unused `.sdata` byte, verify: `0` code xrefs, `0` `SHT_PRXREL` entries, and inspect adjacent bytes for DevKit flags (for example, in GTA:VCS `ULES-00502`, `-1836($gp)` is `bSimulate32MBOnDevkit` and MUST remain `0`, while `-1835($gp)` is genuinely unused).

---

## 5. Hardware & Plugin Stability Checklist

- **MicroSD adapter:** Single-slot microSD → Memory Stick PRO Duo adapter (dual-slot bridges add latency and FAT corruption risk).
- **Card & format:** `64/128 GB` **A1/A2** microSD formatted **`FAT32` with `64 KiB` clusters** (`GUIFormat` on PC or `64kformat` on PSP).
- **Do NOT install `fatms371_mod`:** Causes hangs/crashes on PSP-3008 with microSD adapters and `ARK-4` (ARK-4 Issue #457). Stock `6.61 fatms.prx` + `mscache, on` is fast and stable.
- **Physical WLAN switch → `OFF`:** Cuts 802.11b interrupts, WPA2 AES overhead, and battery draw.
- **Plugins & `highmem, on`:**
  - Avoid leaving resident user-RAM cheat engines (`CWCheat`, `TempAR`) enabled alongside `highmem, on` unless actively needed — they consume RAM, poll in background threads, and conflict with expanded memory layouts.
  - Lightweight input/calibration plugins (e.g., `macrofire.prx` for worn analog sticks) should be preserved untouched during automated deployments.
- **CPU/Bus clock:** `overclock, on` unlocks stock SDK `222/111 MHz` to **`333/166 MHz`** (`+50%` Allegrex CPU, bus, and GE clock).
