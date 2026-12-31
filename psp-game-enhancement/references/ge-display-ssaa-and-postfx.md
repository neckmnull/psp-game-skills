# GE Display, SSAA & PostFX Architecture

Hardware-verified guide to the PSP Graphics Engine's `2.00 MiB` (`0x200000` B) `eDRAM`, comparing **Native `480×272` 1:1 Direct** and **`Clean 512×320 → 480×272` Hardware `SSAA`**.

---

## 1. Why PSP Has No Triangle MSAA (Avoid `GE_CMD_AAE 0x1B`)

The PSP's fixed-function Graphics Engine (`166 MHz`) lacks full-scene multi-sample anti-aliasing (`MSAA`) for triangles:
- `GE_CMD_AAE (0x1B)` **only** rasterizes per-pixel coverage alpha on **1D line primitives** (rarely used, zero smoothing on car hoods, roofs, poles, or road polygon silhouettes).
- Leaving `0x1B` untouched and using **EDRAM supersampling (`512×320 → 480×272`)** gives true subpixel coverage smoothing on **every polygon edge in the scene**.

---

## 2. Comparing the Two Display Modes in `2.00 MiB` `eDRAM`

| Property | Native `480×272` 1:1 Direct | `Clean 512×320 → 480×272` Hardware `SSAA` |
|---|---|---|
| **Render target** | `480×272` (`stride 512`, `32-bit RGBA8888`) | `512×320` (`stride 512`, `32-bit RGBA8888`) |
| **Rendered pixels / frame** | `130,560` (**`−20.3%`** vs stock) | `163,840` (`+25.5%` subpixel density; `1.176×` vertical AA) |
| **Downscale resolve** | Bypassed (`g_bNeedsDownscaleBlit = 0`) | 4 cache-striped `32`-px bilinear passes (`BlitStrip`, `< 0.35 ms`) |
| **Edge aliasing** | Raw `1×` (sharper, more stair-stepping) | Smooth subpixel AA on hoods, roofs, wires, road markings |
| **Best pairing** | `T1` / `T2` (`1×` textures, max GPU headroom) | **`T3` (`2×` upscaled textures — prevents shimmer + jagged edges)** |
| **GE `TEXSLOPE` (`0xD0`)** | Scale by `480/512` (e.g., `0.6f → 0.5625f`) | Keep stock `512`-calibrated (`0.6f`) |
| **HUD / radar scaling** | Dynamic `480/480.0 = 1.0f`, `272/272.0 = 1.0f` | Stock `512×320` projection |

> Notice in both modes the hardware pixel **stride remains `512`** (`0x200`) for aligned `eDRAM` bank access (`4 B/px × 512 = 2048 B` per row).

### Reference Patch Pattern (Verified on `ULES-00502` EU v1.02)

- **For Native `480×272` 1:1 Direct:**
  1. Pass `a0 = 0` into the display init selector (`0x089E1BD0: 0x34040001 → 0x34040000`) to pick the engine's built-in `480×272` branch.
  2. Update secondary FB setup dimensions (`0x08A07CA8: 512 → 480`, `0x08A07CAC: 320 → 272`), leaving stride `512` intact.
  3. Confirm the layout initializer computes `g_bNeedsDownscaleBlit = (w != 480) || (h != 272) = 0` and writes HUD `scaleX = scaleY = 1.0f`.
  4. Calibrate `TEXSLOPE` factor `0.6f` (`0x3F19999A`) → `0.5625f` (`0x3F100000`).

- **For `Clean 512×320 → 480×272` Hardware `SSAA`:**
  1. Keep `512×320` FB init and `TEXSLOPE = 0.6f` **untouched**.
  2. Inside the post-process/resolve builder (`BuildBlitTrailsDL`), bypass **only** the multi-frame temporal alpha-blend feedback smear (`0x08A08348: beq $a0, $zero, 0x08A084BC` → `b 0x08A084BC`, `0x1080005C → 0x1000005C`).

---

## 3. Separating Temporal Ghosting from Palette & Screen Flashes

A common mistake when removing "blur/ghosting" is setting `g_bTrails = 0` or stubbing `CCamera::RenderMotionBlur`:

- **Setting `g_bTrails = 0`** switches the **entire timecycle lighting table** to the colder/flatter non-trails palette (losing iconic warm sunset/neon atmosphere).
- **Stubbing `CCamera::RenderMotionBlur`** can kill explosion flashes, damage red tints, pickup flashes, and wasted/busted fades routed through the same overlay state.
- **Correct surgical cut:** Branch directly over **only** the `ALPHA_BLEND` feedback draw (`0xDF000032`) inside `BuildBlitTrailsDL` to the overlay/blit epilogue (`0x08A084BC`). That:
  1. Removes `100%` of motion ghosting / smear ("мыло").
  2. Preserves `g_bTrails == 1` sunset/neon color grading.
  3. Preserves immediate damage/explosion/wasted overlays.
  4. Saves an entire full-screen `32-bit` read+write `ALPHA_BLEND` pass every frame, giving locked `30 FPS` on `333/166 MHz` PSP-3008!

*(Note: on titles whose `2.00 MiB eDRAM` Z-buffer leaves `< 640 KiB` for a `32-bit` offscreen target, `16-bit` `GU_PSM_5650` + hardware dithering `GE_CMD_DTE 0x1A` supersampling trade-offs are `(unverified)` — `G-002`.)*
