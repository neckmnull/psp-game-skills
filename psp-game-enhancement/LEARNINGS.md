# LEARNINGS: what real use taught psp-game-enhancement

Read **User preferences** and **Open gaps** before starting any task (§0 of `SKILL.md`), and append evidence-backed entries at the end of every task (Self-Improvement Loop in `SKILL.md`). Keep the top two sections short; keep the log evidence-gated.

## User preferences (apply unless the current request says otherwise)
- Maintain locked native `30 FPS` on real **PSP-3008** (`333/166 MHz`) without breaking physics, audio, or mission timers.
- Keep stock 3D geometry `LOD` draw distances (`0%` extra triangle transform cost); deliver visual gains through sharper/`2×` upscaled textures, clean hardware anti-aliasing, pushed-back `FogStart`, rich sunset/neon timecycle grading, and brighter night coronas.
- Ship distinct color-coded XMB covers (`ICON0.PNG`, `PIC1.PNG`) and `PARAM.SFO` `TITLE` per edition while preserving shared `DISC_ID` savegames.
- Keep skill text in English; communicate with the user in their language with clickable file links.

## Open gaps (no trusted value yet: mark `(unverified)` if used, and close when proved by source/test)
- G-001 Safe `2×` texture memory ceiling for engines that allocate vehicle/character textures from fixed `MainMem` rather than an expandable `StreamingHeap` (`(unverified)` outside RenderWare/Leeds; requires per-engine heap audit).
- G-002 Visual quality vs bandwidth trade-off of `16-bit` (`GU_PSM_5650` + hardware dithering `GE_CMD_DTE 0x1A`) supersampling on titles whose `2.00 MiB eDRAM` Z-buffer leaves `< 640 KiB` for a `32-bit` offscreen render target (`(unverified)`).
- G-003 Interaction between global render-pass `GE_CMD_TEXLEVEL` SLOPE bias and per-material shader display lists in Sony PhyreEngine / custom `libgu` titles (`(unverified)`).

## Log
Entry format: `### L-NNN · YYYY-MM-DD · fixed|open|preference`, followed by `- Context:`, `- Problem:`, `- Fix:`, and `- Evidence:` lines.

### L-001 · 2026-12-31 · fixed
- Context: Auditing PSP GE mipmap/slope emitters in `ULES-00502` (`0x089596D0..0x089596F0`).
- Problem: `GE_CMD 0xC9` (`0xC9010100` at `0x089596E8`) was nearly mistaken for `TEXSLOPE`; it is actually `GE_CMD_TEXFUNC` (modulate/RGBA/`2×`). Modifying it corrupts texture blending across the entire game.
- Fix: Recorded exact opcode map in `references/ge-sampling-and-swizzled-textures.md`: `0xC8` = `TEXLEVEL`, `0xC9` = `TEXFUNC` (**DO NOT TOUCH**), and `0xD0` = `TEXSLOPE` (emitted at `0x0895AD1C`, `0x0895C474`).
- Evidence: verified-source (`ULES-00502` MIPS disassembly + PSP GE command reference).

### L-002 · 2026-12-31 · fixed
- Context: Designing `2×` texture super-resolution across world (`BEACH/MAINLA/MALL.IMG`) and dynamic entity (`GTA3PSP.IMG`) archives.
- Problem: World streaming chunks (`DLRW`/`AREA`) live inside the PSP's fixed `4.00 MiB` kernel `VolatileHeap` (`4 × 774,000 B` slots backed up to `eDRAM` on sleep/resume) and already peak at `98.9–100.3%`. Upscaling them `2×` overflows slots to `181–403%`.
- Fix: Keep fixed-slot `VolatileHeap` world archives on `1×` in-place `T2` perceptual CLUT remastering (`0` byte growth) and apply `2×` `CLUT4 → CLUT8` super-resolution exclusively to `StreamingHeap` archives (`GTA3PSP.IMG`, `2,535` textures, compact `xet\0` rebuilds capped at `<= 0x70000` B).
- Evidence: verified-source and verified-test (`CWorldStream` `0x08957A8C` disassembly + `verify_opt_iso.py` `113/113 PASSED` + PPSSPP `VolHeap = 4.00 MiB` intact).

### L-003 · 2026-12-31 · fixed
- Context: `GTA_VCS_3008_ULTRA_UPSCALE.iso` combining `2×` `CLUT8` textures with `480×272` 1:1 raw rasterization and `-0.75 LOD` mip bias.
- Problem: `480×272` 1:1 leaves `0×` polygon edge anti-aliasing, and pairing `2×` textures (`−1.0` mip octave) with `-0.75 LOD` pushed sampling density to `~3.36` texels/px, producing jagged silhouettes and Nyquist shimmering in motion.
- Fix: Added `T3_SSAA` mode keeping stock `512×320 → 480×272` `RGBA8888` Hardware `SSAA` (`+25.5%` subpixel density, `TEXSLOPE = 0.6f`), bypassing Trails temporal smear (`0x08A08348`), and calibrating all 4 SLOPE `GE_CMD_TEXLEVEL` sites to `-0.25 LOD` (`0xC8FC0002`).
- Evidence: verified-test (`build_ultra_eboot.py` `74` words / `0` reloc collisions + `verify_opt_iso.py` `113/113 PASSED` + PPSSPP 4-district `64 MiB` test `10/10 PASSED` + native `480×272` sunset/dusk/day/rain-night proof screenshots visually inspected).

### L-004 · 2026-12-31 · fixed
- Context: Removing Trails/CMBlur ghosting ("мыло") from the `512×320` supersampled render pipeline.
- Problem: Setting `g_bTrails = 0` switches the entire timecycle to a colder non-trails palette, and stubbing `CCamera::RenderMotionBlur` risks removing immediate explosion/damage/wasted screen tint overlays.
- Fix: Branch directly over only the multi-frame temporal alpha-blend draw (`0xDF000032`) inside `BuildBlitTrailsDL` (`VA 0x08A08348: 0x1080005C → 0x1000005C`), keeping `g_bTrails == 1` and immediate screen flashes intact while saving a full-screen 32-bit `ALPHA_BLEND` pass every frame.
- Evidence: verified-source and verified-test (`BuildBlitTrailsDL` disassembly + `leg2_mainland_sunset.png` / `leg3_bridge_crossing_dusk.png` confirm warm Vice City sunset/dusk grading with zero double-image ghosting).

### L-005 · 2026-12-31 · preference
- Context: Defining visual enhancement defaults for PSP-3008 editions.
- Problem: Needed an explicit trade-off between geometry draw distance, texture crispness, edge anti-aliasing, and edition differentiation.
- Fix: Default to enhanced textures + rich `L2` timecycle/coronas + hardware `SSAA` for `2×` upscale without inflating 3D geometry `LOD`, paired with distinct color-coded `ICON0.PNG`/`PIC1.PNG` covers and shared `DISC_ID`.
- Evidence: user-preference (requested directly during PSP-3008 remaster tuning).
