# `2×` Texture Super-Resolution & Heap Budgeting

How to safely add true **`2×` `CLUT8` upscaled textures** on real **PSP-2000/3000 (`64 MiB RAM`)** without overflowing fixed `VolatileHeap` slots, breaking pointer relocations, or triggering entity despawns and shimmer.

---

## 1. Classify Every Archive by Target RAM Heap First

Not all texture archives live in expandable user RAM:

| Archive Type | Typical Heap | Real Capacity on PSP-3008 | Allowed Enhancement |
|---|---|---|---|
| **Dynamic entities / characters / vehicles / weapons / props** (e.g., `GTA3PSP.IMG` `xet\0`) | `StreamingHeap` | `~28–35 MiB` (with `highmem, on`) | **`2×` `CLUT4 → CLUT8` super-resolution** (`4×` texels, max `512×512`) |
| **World geometry & tiled road/building chunks** (e.g., `BEACH/MAINLA/MALL.IMG` `DLRW`) | Fixed `VolatileHeap` (`sceKernelVolatileMemLock` + `eDRAM` sleep backup) | **Strictly `4.00 MiB`** (e.g., `4 × 774,000 B` slots already `99%` full!) | **`1×` in-place `T2` remaster ONLY** (`2×` overflows slots to `181–403%`!) |

Never blindly upscale world `.IMG` chunks without checking `VolatileHeap` slot ceilings. *(Safe `2×` ceilings for non-RenderWare engines allocating textures from fixed `MainMem` remain `(unverified)` — `G-001`, audit per game.)*

---

## 2. Rebuilding Compact `2×` `CLUT8` Texture Chunks

When upgrading dynamic texture dictionaries (e.g., RenderWare-Leeds `xet\0`):
1. **Format limits verified by GE binder:**
   - Dimensions `<= 512 × 512` (`log2(w) <= 9`, `log2(h) <= 9`, `TEXBUFWIDTH <= 512`).
   - Upgrade eligible **`CLUT4` (`0x45`, `4 bpp`, `16` colors)** → **`CLUT8` (`0x25`, `8 bpp`, `256` colors)** for smooth gradients on cars, skin, clothing, and decals.
   - Rebuild `1 <= nl <= min(8, min(lw, lh) + 1)` swizzled mip levels.
2. **Exact alignment & relocations:**
   - `16`-byte align pixel data pointer (`dp`) and CLUT block (`dp + sum_mip_bytes`).
   - Emit compact chunk layout with exact internal relocation table (`dsz + 4 * rcnt == sz`, `roff == dsz`, `0` dangling pointers).
   - Cap every rebuilt chunk strictly under the engine's streaming read buffer (`ALIGN_2048(sz) <= 0x70000` = `458,752 B` in VCS).
3. **Sync every directory table:** Update `CStreamingInfo[]` and `CdDirectory[]` sector offsets/counts in lockstep inside `GAME.DTZ` (keeping non-TXD models, collisions, animations, and special peds **byte-for-byte verbatim**).
4. **Content-hash cache:** Deduplicate identical textures across vehicles/characters by raw input hash so upscaling stays fast and consistent.

---

## 3. Nyquist Shimmer Math: Why `2×` Textures Need `SSAA` + `-0.25 LOD`

- Doubling texture resolution (`2×` width & height = `4×` texels) shifts sampling density by **`−1.0` mip octave**.
- Pairing `2×` textures with an aggressive `-0.75 LOD` mip bias (ideal for `1×` textures on `480×272`) pushes effective density to `2^(1.0 + 0.75) ≈ 3.36` texels per screen pixel before blending to the next mip — producing sparkling/sandy Nyquist aliasing in motion!
- **Verified sweet spot for `2×` textures on real PSP-3008:**
  1. **`Clean 512×320 → 480×272` Hardware `SSAA`** (smooths polygon edges + subpixel averages texels).
  2. **Hardware Trilinear (`0xC6 = 0x0107`)** with **`TEXLEVEL = -0.25 LOD` (`0xC8FC0002`)** at all SLOPE sites.
  - Result: zero sand/shimmer in motion while close-up cars, faces, decals, and camo stay richly detailed.

---

## 4. Entity-Cap Budgeting (`64 MiB` vs `32 MiB`)

Because `2×` `CLUT8` vehicles consume more `StreamingHeap` per loaded model:
- Set a **conservative `GAME.DTZ` fallback cap** (e.g., `7` loaded vehicles instead of `12`) so `32 MiB` fallback boots do not crash.
- Auto-scale upward via the `$gp`-relative `64 MiB` boot probe (e.g., `14` vehicles in a `20`-slot ring buffer, leaving `6` reserve slots and `20+ MiB` free `StreamHeap` headroom in PPSSPP stress tests).
- Explicitly tell the user `highmem, on` is mandatory for the `2×` upscale edition (`32 MiB` mode is tight even without crashes).
