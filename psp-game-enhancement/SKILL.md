---
name: psp-game-enhancement
description: >-
  Enhance and remaster PlayStation Portable (PSP-1000/2000/3000/Go/Street and PPSSPP) game
  graphics while maintaining locked native framerate — covering 2 MiB eDRAM display and
  anti-aliasing modes (crisp 480x272 1:1 vs clean 512x320->480x272 RGBA8888 hardware SSAA
  without Trails/CMBlur ghosting), PSP GE mipmap/trilinear tuning (TEXLEVEL, TEXSLOPE, TFLT),
  16x8 swizzled CLUT4/CLUT8 in-place texture remastering, 2x texture super-resolution within
  StreamHeap/VolatileHeap limits, timecycle/lighting/corona upgrades, and custom XMB covers
  (улучшение графики PSP, сглаживание SSAA, апскейл 2x текстур, освещение, обложки XMB).
---

# PSP Game Enhancement

## 0. Before Anything: Read `LEARNINGS.md`

Read **User preferences** and **Open gaps** in `LEARNINGS.md` first (skim the log only when your task touches the same graphics subsystem). Preferences override defaults below; open gaps mark values that still lack primary proof and must be tagged `(unverified)`.

Practical graphics-remastering runbook for **real PSP hardware** (especially PSP-3000 `64 MiB RAM`, `333/166 MHz` GE) and PPSSPP — improving edge anti-aliasing, texture clarity, lighting atmosphere, and XMB presentation **without breaking locked native `30 FPS`, physics, or save compatibility**.

> Pair with **`psp-game-optimization`** first whenever a game needs `64 MiB` `StreamingHeap` expansion, microSD anti-stutter pacing, `ARK-4` `SETTINGS.TXT` tuning, or hardware-verified USB deployment.

## Core PSP Graphics Hardware Realities

1. **`2.00 MiB` (`0x200000` B) internal `eDRAM`** at `166 MHz` GE (`10.6 GB/s` peak bandwidth): holds front/back display buffers, render target, `16-bit` depth buffer, and any offscreen scratch/env-map targets.
2. **No hardware triangle MSAA:** `GE_CMD_AAE (0x1B)` only affects 1D line primitives — never use it expecting polygon smoothing. Full-scene polygon anti-aliasing on real PSP hardware comes from **`512×320 → 480×272` `32-bit RGBA8888` supersampling (`SSAA`)**.
3. **`8 KiB` GE texture cache:** Increasing texture dimensions inside fixed-slot world archives hurts cache hit rate or overflows memory. Always classify textures by target RAM heap before choosing `1×` in-place vs `2×` super-resolution.
4. **Fixed `4.00 MiB` kernel `VolatileHeap` vs expandable `64 MiB` `StreamingHeap`:** World geometry/texture chunks backed by `sceKernelVolatileMemLock` (`eDRAM` sleep/resume) must stay at retail byte sizes unless proven otherwise; dynamic entity/vehicle/character archives in `StreamingHeap` can safely host `2×` `CLUT8` upgrades on `64 MiB` consoles.

## Visual Architecture Decision Matrix

| Edition Goal | Display / AA Mode | Texture Tier | GE Mipmap Bias (`0xC8`) | Lighting Tier |
|---|---|---|---|---|
| **Lossless Baseline** | Stock `512×320` + Trails | Stock `1×` | Stock `0.0` (`0xC8000002`) | Stock |
| **Crisp + Extra GPU Headroom** | Native `480×272` 1:1 Direct (`−20.3%` px, HUD `1.0f`) | **T1** (`0` texel edits) or **T2** (`1×` in-place CLUT4/8 remaster) | **`-0.75` LOD** (`0xC8F40002`) + `TEXSLOPE × 480/512` | **L1** (conservative PSP+) or **L2** (rich PS2 sunset/neon) |
| **Clean Beauty + `2×` Upscale** | **`Clean 512×320 → 480×272` `SSAA`** (skip Trails temporal smear, keep `g_bTrails = 1`) | **T3**: `2× CLUT8` in `StreamingHeap` + **T2** in fixed world `VolatileHeap` | **`-0.25` LOD** (`0xC8FC0002`) anti-shimmer + stock `TEXSLOPE` | **L2** (PS2 sunset/neon + night brightness & coronas) |

## 6-Phase Remastering Workflow

### Phase 1 — `eDRAM`, Render Loop & Heap Audit
- Disassemble display/framebuffer setup (`func_08860C08` / `func_08A06D70`-class routines) and map every buffer inside `2 MiB eDRAM`.
- Inspect post-process blit routines (e.g., `BuildBlitTrailsDL`, `BlitStrip`, `RenderMotionBlur`) to separate temporal feedback blur from color-grading flags and gameplay damage/explosion screen flashes.
- Scan PRX for GE sampler commands (`0xC6 TFLT`, `0xC8 TEXLEVEL`, `0xD0 TEXSLOPE`) and verify `0` `SHT_PRXREL` collisions.
- Measure peak chunk sizes in every texture archive against its heap slot limit (`VolatileHeap` vs `StreamingHeap`).
- See [GE Display, SSAA & PostFX](./references/ge-display-ssaa-and-postfx.md).

### Phase 2 — Display Mode & Hardware Anti-Aliasing Setup
- **Option A — Native `480×272` 1:1 Direct Double-Buffered (`T1`/`T2`):** Select the engine's built-in `480×272` branch (keep `512`-px GE stride), bypass the downscale blit (`g_bNeedsDownscaleBlit = 0`), confirm dynamic HUD scaling computes `1.0f × 1.0f`, and scale global `TEXSLOPE` by `480/512` (`0.6f → 0.5625f`). Best when prioritizing razor-sharp pixels and `+20.3%` GPU margin.
- **Option B — `Clean 512×320 → 480×272` Hardware `SSAA` (`T3_SSAA`):** Keep the `512×320` 32-bit `RGBA8888` render target (`+25.5%` subpixel density; `1.176×` vertical AA smooths rooflines, roads, wires, horizons) and its cache-striped `32`-px bilinear resolve (`BlitStrip`), while branching cleanly **past only the multi-frame Trails feedback smear** so `g_bTrails == 1` sunset color grading and explosion/damage overlays stay 100% intact.
- **Do NOT** enable `GE_CMD_AAE (0x1B)` or disable `CCamera::RenderMotionBlur` blindly (leaving it preserves hit/wasted/explosion flashes).

### Phase 3 — GE Sampler & Mipmap Calibration
- Verify the engine uses **Hardware Trilinear Filtering** (`GE_CMD_TFLT = 0xC6000107`, `GU_LINEAR_MIPMAP_LINEAR`).
- Tune only SLOPE-mode `GE_CMD_TEXLEVEL` (`0xC8`, signed `4.4` fixed-point bias in bits `[23:16]`):
  - **`1×` textures on `480×272`:** `-0.75 LOD` (`0xC8F40002`) sharpens asphalt, signs, walls, and vehicle mips ~`1.68×` without distracting shimmer.
  - **`2×` upscaled textures on `512×320 SSAA`:** **`-0.25 LOD` (`0xC8FC0002`)** prevents sub-pixel Nyquist sparkling (`2×` already shifts density by `-1.0` octave; `-0.75` pushes it to `~3.36` texels/px!).
- **Critical trap:** **Never** modify `GE_CMD_TEXFUNC (0xC9)` (e.g., `0xC9010100`) mistaking it for `TEXSLOPE` (`0xD0`).
- Full register reference: [GE Sampling & Swizzled Textures](./references/ge-sampling-and-swizzled-textures.md).

### Phase 4 — Lossless `16×8` Swizzle Codec & Two-Tier Texture Enhancement
- Implement exact PSP GE `16×8` block `unswizzle_psp()` / `swizzle_psp()` (handling linear narrow mips when `stride == 16` or `h < 8`) and assert **100% byte-identical round-trip** across retail archives before making any pixel edits.
- Strictly **exclude** fonts (`bigtext`, `gametext`, `fancytext`, glyph atlases), UI/radar blips, shadows, coronas, rain, smoke, sparks, blood, glow/flare, and particle masks.
- **Tier 1 (`T2` In-Place `1×` CLUT4/8 Remaster):** Identical byte size, dimensions, mip count, bit depth, and swizzle flag → **`0%` extra GE cache misses and `0%` FPS penalty**. Ideal for fixed-slot `VolatileHeap` world archives.
- **Tier 2 (`T3` `2×` `CLUT8` Super-Resolution):** For `StreamingHeap` archives (e.g., `GTA3PSP.IMG`: hero, peds, vehicles, weapons, props): upgrade eligible `CLUT4 → CLUT8` (`16 → 256` RGBA8888 colors), double dimensions up to `512×512`, rebuild all swizzled mip levels (`16 B`-aligned pixels & CLUT), enforce per-chunk streaming buffer ceiling (`<= 0x70000` B), and update every archive directory/streaming offset table in sync. Adjust `64 MiB` / `32 MiB` vehicle caps so `StreamHeap` keeps comfortable headroom (`>= 20 MiB` free).
- Deep dives: [GE Sampling & Swizzled Textures](./references/ge-sampling-and-swizzled-textures.md) and [2× Upscale & Heap Budgets](./references/2x-upscale-and-heap-budgets.md).

### Phase 5 — Atmosphere, Timecycle & Coronas (Zero Geometry-LOD Inflation)
- Do **not** inflate 3D mesh LOD draw distances on real PSP-3008 — keeping stock geometry LOD protects locked `30 FPS`.
- Instead, deliver higher visual impact at near-zero GPU cost:
  - Push `FogStart` outward (keeps `FarClip` / polygon count bounded while removing muddy foreground haze).
  - Restore vibrant sunset/dusk/neon sky and directional light grading (`L1` conservative PSP+ or `L2` PS2-inspired).
  - Fix washed-out night `SpriteBrightness`, speed up corona fade-in, and gently raise wet-road reflection alpha.
- Guide: [Lighting, Coronas & XMB Branding](./references/lighting-coronas-and-xmb-branding.md).

### Phase 6 — Multi-Edition XMB Packaging & Native `480×272` Visual QA
- Give every edition (`OPT`, `ULTRA_V1`, `ULTRA_V2`, `ULTRA_UPSCALE`) a distinct `ICON0.PNG` (`144×80` 24-bit RGB), `PIC1.PNG` (`480×272` 24-bit RGB), and `PARAM.SFO` `TITLE` inside existing ISO slots while keeping `DISC_ID` identical for shared saves.
- Run the static ISO/archive verifier (`0 FAILED`) and multi-district PPSSPP gameplay stress test (via `psp-game-optimization`).
- Inspect native `1×` `480×272` proof screenshots across day, sunset, dusk bridge, and night rain — checking for blit-strip seams, font/UI cleanliness, edge smoothness, color balance, and absence of Trails ghosting or shimmer.
- Details: [Lighting, Coronas & XMB Branding](./references/lighting-coronas-and-xmb-branding.md).

## File Map (Load on Demand)

| File | Read when |
|---|---|
| `LEARNINGS.md` | **Every task**: user preferences, open gaps (`G-001`–`G-003`), and evidence-backed log (`L-001`–`L-005`) |
| `references/ge-display-ssaa-and-postfx.md` | `2 MiB eDRAM` math, `480×272` 1:1 vs `Clean 512×320 SSAA`, `AAE` line-only warning, and Trails smear bypass |
| `references/ge-sampling-and-swizzled-textures.md` | `16×8` swizzle/unswizzle codec, GE register map (`0xC2..0xD0`, `0xC9` trap), perceptual CLUT remastering, and skip taxonomy |
| `references/2x-upscale-and-heap-budgets.md` | `StreamingHeap` vs `VolatileHeap`, compact `xet\0` `CLUT8` chunk rebuilds, Nyquist shimmer math, and entity-cap budgeting |
| `references/lighting-coronas-and-xmb-branding.md` | Timecycle/fog/corona tuning, multi-edition `ICON0`/`PIC1`/`PARAM.SFO` packaging, and `480×272` visual QA checklist |
| `scripts/validate.py` | Zero-dependency integrity checker (`--self-test` tests the checker; `--sync-global` validates and syncs to installed skill roots) |

## Self-Improvement Loop (Run at the End of Every Task)

This skill improves only from verified evidence, never guesses. Before finishing any task, check whether any trigger fired:

| Trigger | Action |
|---|---|
| User corrected a visual taste, AA preference, or edition convention | Add or refine **User preferences** in `LEARNINGS.md` (`user-preference`) |
| A GE register, swizzle rule, mip bias, or visual patch caused artifacts or failed QA | Patch the narrowest affected `references/*.md` file in place and log `fixed` |
| You had to guess/infer a parameter missing from the references | Mark it `(unverified)` in output, add/update **Open gaps**, and log `open` |
| An open gap matters to this task and you have disassembly/hardware/PPSSPP proof | Write the verified result into the reference, remove the gap, and log `fixed` with source/test details |
| A new engine rendering pattern or XMB quirk surfaced | Document it in the relevant reference file and log it |

**Evidence levels** (`- Evidence:` must start with one of these):
- `verified-source` — confirmed directly in disassembly, game binaries, or PSP GE hardware docs (include file/URL/VA).
- `verified-test` — measured by static verifier, PPSSPP gameplay/screenshot inspection, or real PSP hardware.
- `user-preference` — explicitly stated by the user (changes defaults only, never hardware facts).
- `inferred` — unconfirmed reasoning (only allowed for `open` gaps and `(unverified)` notes; `validate.py` rejects `fixed` + `inferred`).

**How to apply a skill update**
1. Edit the affected reference file (keep existing `(unverified)` / `(conflict)` markers unless proved).
2. Append the next sequential `### L-NNN · YYYY-MM-DD · fixed|open|preference` entry with `- Context:`, `- Problem:`, `- Fix:`, and `- Evidence:` lines to `LEARNINGS.md`.
3. Run `python scripts/validate.py --sync-global` (and `--self-test` if editing the validator) and fix any error.
4. Report in one line: `Skill updated: L-NNN (what changed).`

**Hygiene:** Don't log trivia, merge duplicates, never rename the skill, keep frontmatter `description <= 1024` chars, and never remove a reference warning without `verified-source` or `verified-test` evidence.
