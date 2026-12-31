# GE Sampling & `16×8` Swizzled Texture Remastering

Exact PSP GE texture-unit registers, lossless `16×8` block swizzle/unswizzle codecs, perceptual `CLUT4/8` remastering guidelines, and strict asset-exclusion taxonomy.

---

## 1. PSP GE Texture Register Map (Check Opcodes Twice!)

| Command | Opcode | Purpose & Key Bits | Safe Tuning Rule |
|---|---|---|---|
| `GE_CMD_TMODE` | `0xC2` | Swizzle enable (`bit 0`), mip levels (`bits [18:16] = nl - 1`) | Keep accurate to stored data |
| `GE_CMD_TPSM` | `0xC3` | Pixel format (`4 = CLUT4`, `5 = CLUT8`) | `CLUT4 → CLUT8` only when rebuilding chunk + CLUT |
| `GE_CMD_CMODE` | `0xC5` | CLUT format (`3 = RGBA8888`), shift/mask | `0xC501FF01` (CLUT4), `0xC501FF03` (CLUT8) |
| **`GE_CMD_TFLT`** | **`0xC6`** | Min/mag filter: `0x0107` = `GU_LINEAR_MIPMAP_LINEAR` (Hardware Trilinear) | Confirm `0x0107` is active for smooth mip blending |
| **`GE_CMD_TEXLEVEL`** | **`0xC8`** | `bits [1:0]`: mode (`2 = SLOPE`); `bits [23:16]`: **signed `4.4` fixed-point LOD bias** | `0x00` = `0.0`, **`0xF4` = `−0.75`** (`1×` crisp), **`0xFC` = `−0.25`** (`2×` anti-shimmer) |
| **`GE_CMD_TEXFUNC`** | **`0xC9`** | Texture blend func (`0xC9010100` = modulate/RGBA/2×) | **DO NOT TOUCH!** Frequently confused with `TEXSLOPE` |
| **`GE_CMD_TEXSLOPE`** | **`0xD0`** | Global mip slope multiplier (float `(fov / fbWidth) * k`) | Scale `k` by `480/512` (`0.6f → 0.5625f`) ONLY in `480×272` mode |

> **Verification rule:** Never emit or patch `0xC8` bias blindly — check all SLOPE-mode sites (`0xC8000002` in `lui + addiu` pairs) and verify `0` `SHT_PRXREL` collisions. *(Interaction with per-material shader display lists in Sony PhyreEngine / custom `libgu` titles is `(unverified)` — `G-003`.)*

---

## 2. Exact Lossless PSP GE `16×8` Block Swizzle Codec (Python)

Always verify `swizzle_psp(unswizzle_psp(b, stride, h)) == b` across **every** texture and mip level in the archive before performing any pixel transformation. Note narrow mips (`stride == 16` or `h < 8`) stay linear:

```python
import numpy as np

def unswizzle_psp(data: bytes, stride: int, h: int) -> np.ndarray:
    arr = np.frombuffer(data, dtype=np.uint8)
    if arr.size != stride * h:
        raise ValueError(f"Size mismatch: {arr.size} != {stride}*{h}")
    if stride == 16 or h < 8:
        return arr.reshape(h, stride).copy()
    bx, by = stride >> 4, h >> 3
    return arr.reshape(by, bx, 8, 16).transpose(0, 2, 1, 3).reshape(h, stride).copy()

def swizzle_psp(lin: np.ndarray) -> bytes:
    h, stride = lin.shape
    if stride == 16 or h < 8:
        return np.ascontiguousarray(lin, dtype=np.uint8).tobytes()
    bx, by = stride >> 4, h >> 3
    return np.ascontiguousarray(
        lin.reshape(by, 8, bx, 16).transpose(0, 2, 1, 3), dtype=np.uint8
    ).tobytes()

def unpack_clut_indices(lin: np.ndarray, w: int, bpp: int) -> np.ndarray:
    h = lin.shape[0]
    if bpp == 8:
        return lin[:, :w].copy()
    if bpp == 4:
        wb = (w + 1) >> 1
        used = lin[:, :wb]
        idx = np.empty((h, wb << 1), dtype=np.uint8)
        idx[:, 0::2] = used & 0x0F
        idx[:, 1::2] = used >> 4
        return idx[:, :w]
    raise ValueError(bpp)
```

When repacking `CLUT4` indices, preserve any trailing stride-padding bytes verbatim from the original linear buffer.

---

## 3. Tier 1 (`T2`) In-Place `CLUT4/8` Remaster Principles

In-place remastering keeps **identical** byte length, dimensions, mipmap count, bit depth (`CLUT4`/`CLUT8`), and swizzle flag → **`0%` extra GE `8 KiB` cache misses and `0%` FPS cost**.

- Enhance luminance micro-contrast and restrained unsharp detail inside **Rec.601 luminance-weighted RGB space** (`[0.299, 0.587, 0.114]`) so halos/ringing never appear on crisp low-res signage.
- Re-quantize cleanly onto the exact existing palette size (`16` or `256` RGBA8888 entries), preserving exact alpha masks (`0` / binary cutout / semi-transparent glass).
- Regenerate mip levels consistently from the enhanced level `0` (so surfaces don't snap or darken at mip transitions).

---

## 4. Mandatory Asset Skip Taxonomy (Never Filter or Upscale These!)

Always skip texture enhancement/upscaling on:
- **Fonts & UI atlases:** `bigtext`, `gametext`, `fancytext`, `font`, `frontend`, `fsfonts`, `radio_`, `radar`, radar blips.
- **Projected shadows & lights:** `shad_`, `lamp_shad`, `corona`, `headlight`, `pointlight`, `glow`, `flare`, `reflection`.
- **Particles & alpha FX:** `cloud`, `smoke`, `splash`, `spray`, `wake`, `rain`, `flame`, `explo`, `gunflash`, `muzzle`, `spark`, `blood`, `heathaze`, `firehose`, `mphit`, `footprint`, `rubber`, `particleskid`, `wincrack`, `scratch`, `crackedglass`.
- **Crosshairs, rings & utility masks:** `sniper`, `crosshair`, `target`, `ringborder`, `fight_ring`, `outline`, `zonewhite`, `streek`, `white`, `sand`, `gunge`.

Inside mixed FX/misc dictionaries (such as `GAME.DTZ` `0x3F7FB0`), use an explicit **allowlist** of clean surface textures (e.g., water surfaces, newspapers, crosswalks, car debris) instead of processing blindly.
