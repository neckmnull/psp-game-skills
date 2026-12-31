# Lighting, Coronas & Multi-Edition XMB Branding

High-impact atmospheric upgrades at near-zero GPU cost, multi-edition XMB cover packaging that shares savegames, and native `480×272` visual QA checklist.

---

## 1. Zero-LOD-Inflation Lighting & Timecycle Upgrades

Never inflate 3D mesh LOD draw distances on real PSP-3008 just to make horizons look nicer — extra triangles destroy `30 FPS` stability. Instead, transform atmosphere in the `CTimeCycle` / weather tables and corona emitters:

| Control | Conservative **`L1`** (PSP+ Feel) | Rich **`L2`** (PS2 Sunset & Neon) | GPU Cost |
|---|---|---|---|
| **Foreground `FogStart`** | Push back moderately (e.g., `37 → 488`) | Push back strongly (e.g., `37 → 732`) | ~`0%` (same `FarClip` tris) |
| **Sky & directional tint** | Gentle contrast/warmth polish | Iconic warm orange/magenta sunsets & cooler nights | `0%` |
| **Night `SpriteBrightness`** | Subtle boost | Fix overly dim/washed-out night street & neon sprites | `0%` |
| **Light coronas (`CCoronas`)** | `+18–20%` brightness + faster fade-in | `+38–40%` brightness + faster fade-in | Minimal |
| **Wet-road reflections** | Stock | Slightly stronger max reflection alpha in rain/night | Low (test rain leg!) |

Always verify trailing data sections after the timecycle table (e.g., font atlases in `GAME.DTZ` after `0x53A755`) remain **100% byte-identical**.

---

## 2. Multi-Edition XMB Cover Branding (Shared Savegames!)

When shipping multiple editions side-by-side in `ms0:/ISO/` (`OPT`, `ULTRA V1`, `ULTRA V2`, `ULTRA UPSCALE`), players need to tell them apart immediately in the XMB without losing progress:

1. **Keep `PARAM.SFO` `DISC_ID` identical** across all editions (e.g., `ULES00502`) so every edition reads/writes the exact same `ms0:/PSP/SAVEDATA/` folders.
2. **Give each edition a unique `PARAM.SFO` `TITLE`** (valid NUL-terminated UTF-8, zero-padded to the `128`-byte slot, keys strictly ASCII-sorted, `MEMSIZE = 1` present):
   - e.g., `GTA: Vice City Stories [3008 OPT]`, `[3008 ULTRA V1]`, `[3008 ULTRA V2]`, `[3008 UPSCALE]`.
3. **Give each edition distinct XMB artwork** fitted inside existing ISO extent slots:
   - **`/PSP_GAME/ICON0.PNG`:** exact **`144 × 80`** 24-bit RGB PNG (high-contrast color accent per edition — e.g., Cyan / Neon Pink / VIP Gold).
   - **`/PSP_GAME/PIC1.PNG`:** exact **`480 × 272`** 24-bit RGB PNG matching the edition's accent theme and label.
   - Zero-pad trailing bytes inside the original LBA slot, update only the directory record's both-endian `uint32` size field, and verify zero overlap with adjacent files.
4. **Refresh XMB cache:** Inform users that `ms0:/PSP/SYSTEM/ISOCACHE.BIN` caches titles/icons on PSP, and changing ISO filenames avoids stale cache collisions.

---

## 3. Native `480×272` Visual QA Checklist

Always capture and visually inspect `1×` native **`480×272`** screenshots (never judge only from high-res `4×` PPSSPP renders!) across all 4 gameplay legs:

- [ ] **No blit-strip seams:** Check building facades, skies, and moving vehicles across vertical `32`-px strip boundaries (`x = 0, 32, 64, ...`, horizontal bands) — make sure vertical offsets on stepped buildings aren't misdiagnosed, and verify HUD/rain/road are continuous.
- [ ] **No Trails ghosting / smear:** Fast panning past streetlights, cars, and traffic lights leaves crisp edges with zero double-image trails.
- [ ] **Sunset & neon grading intact:** Confirm `g_bTrails == 1` palette warmth on `19:30` sunset sky and `20:30` dusk bridge.
- [ ] **Clean UI, radar & fonts:** Check `1:1` crispness on clock, money, radar icons, weapon icon, and subtitles (confirms skip taxonomy protected all glyphs/HUD).
- [ ] **Anti-shimmer on `2×` textures:** Confirm fences, road lines, camo clothes, and vehicle chrome decals look smooth without noisy pixel sparkling.
- [ ] **Night rain stress:** Confirm `22:30` rain streaks, headlights, wet reflections, and explosions stay clean with no eDRAM corruption or out-of-memory glitches.
