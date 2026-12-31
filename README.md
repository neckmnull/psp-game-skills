<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./artwork/hero-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./artwork/hero-light.svg" />
  <img src="./artwork/hero-light.svg" width="100%" alt="psp-game-skills — self-improving AI skills for PlayStation Portable optimization and graphics enhancement" />
</picture>

<br />

<img src="https://img.shields.io/badge/validator-Python%203.10%2B%20%C2%B7%200%20deps%20%C2%B7%20--self--test-22D3EE?style=flat-square&amp;labelColor=0F172A" alt="Zero-dependency Python validator with --self-test" />
<img src="https://img.shields.io/badge/hardware-PSP--1000%20%E2%86%92%203008%20%C2%B7%20ARK--4%20%C2%B7%20PPSSPP-7C3AED?style=flat-square&amp;labelColor=0F172A" alt="Target hardware: PSP-1000 to 3008, ARK-4, PPSSPP" />
<img src="https://img.shields.io/badge/architecture-Allegrex%20MIPS%20%C2%B7%202%20MiB%20eDRAM%20%C2%B7%2064%20MiB%20P2-0891B2?style=flat-square&amp;labelColor=0F172A" alt="Architecture: Allegrex MIPS, 2 MiB eDRAM, 64 MiB P2" />
<img src="https://img.shields.io/badge/self--improving-evidence--gated-DB2777?style=flat-square&amp;labelColor=0F172A" alt="Self-improving, evidence-gated" />

<br /><br />

Two **self-improving** `SKILL.md` agent skills for real **PlayStation Portable** hardware (`PSP-1000/2000/3000/Go/Street`, `ARK-4` / `PRO-C2` CFW) and **PPSSPP** — distilled from full MIPS disassembly, binary PRX patching, `ARK-4` kernel source audits, and multi-district emulator stress tests.<br />
Works with **Claude Code**, **Antigravity**, **Codex / T3 Code**, and any agent harness supporting the `SKILL.md` format.

<br />

<sub>
  <a href="#two-skills">Two Skills</a> ·
  <a href="#install">Install</a> ·
  <a href="#self-improving-from-evidence">Self-Improving</a> ·
  <a href="#repository-layout">Layout</a> ·
  <a href="#contributing">Contributing</a> ·
  <a href="./README.ru.md">По-русски</a>
</sub>

</div>

---

## Two skills

| Skill | Focus | Key techniques |
|---|---|---|
| [`psp-game-optimization`](./psp-game-optimization/SKILL.md) | **Speed, RAM, Streaming &amp; Safe Deploy** | Dual-mode `32/64 MiB` boot probe (`sceKernelMaxFreeMemSize() >> 24`), `ARK-4` `SETTINGS.TXT` priority trap + `infernocache, off`, `SHT_PRXREL`-clean MIPS patching, `1 model/frame` async conversion pacing, `128 KiB` FAT32-matched chunks, ring-buffer Use-After-Free prevention, lossless ISO9660/Hot-Pool/deflate-gap rebuilding, non-halting PPSSPP MIPS counter trampolines, and Win32 contiguous `FILE_FLAG_NO_BUFFERING` `SHA-256` USB deploy. |
| [`psp-game-enhancement`](./psp-game-enhancement/SKILL.md) | **Anti-Aliasing, Textures, Lighting &amp; XMB** | `2 MiB eDRAM` layout math, crisp `480×272` 1:1 vs **`Clean 512×320 → 480×272` `RGBA8888` Hardware `SSAA`** (Trails smear bypassed while keeping `g_bTrails = 1` palette &amp; hit flashes), GE register map (`0xC6`, `0xC8 TEXLEVEL`, `0xD0 TEXSLOPE`, `0xC9 TEXFUNC` trap), exact `16×8` swizzled `CLUT4/8` codec, `2×` `CLUT8` super-resolution inside `StreamingHeap` (protecting fixed `4 MiB VolatileHeap`), Nyquist `-0.25 LOD` anti-shimmer, zero-LOD-inflation timecycle/corona upgrades, and multi-edition `ICON0`/`PIC1` XMB covers sharing one `DISC_ID`. |

---

## Install

### Windows (PowerShell)

```powershell
git clone https://github.com/neckmnull/psp-game-skills

# Claude Code
Copy-Item -Recurse psp-game-skills\psp-game-optimization, psp-game-skills\psp-game-enhancement "$env:USERPROFILE\.claude\skills\"

# Antigravity
Copy-Item -Recurse psp-game-skills\psp-game-optimization, psp-game-skills\psp-game-enhancement "$env:USERPROFILE\.gemini\config\skills\"

# Codex / T3 Code / cross-agent
Copy-Item -Recurse psp-game-skills\psp-game-optimization, psp-game-skills\psp-game-enhancement "$env:USERPROFILE\.agents\skills\"
```

### macOS / Linux

```bash
git clone https://github.com/neckmnull/psp-game-skills

# Install into ~/.claude/skills/ (swap path for ~/.gemini/config/skills/ or ~/.agents/skills/)
cp -r psp-game-skills/psp-game-optimization psp-game-skills/psp-game-enhancement ~/.claude/skills/
```

### Validate &amp; keep global copies in sync

Each skill ships a zero-dependency validator (`Python 3.10+` stdlib only):

```bash
python psp-game-optimization/scripts/validate.py --self-test
python psp-game-optimization/scripts/validate.py --sync-global

python psp-game-enhancement/scripts/validate.py --self-test
python psp-game-enhancement/scripts/validate.py --sync-global
```

---

## Self-improving from evidence

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./artwork/loop-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./artwork/loop-light.svg" />
    <img src="./artwork/loop-light.svg" width="100%" alt="Four-step evidence-gated self-improvement loop: Read LEARNINGS.md, Detect Friction, Require Evidence, Patch and Log with validate.py --sync-global" />
  </picture>
</p>

Every task starts by reading **User preferences** and **Open gaps** from `LEARNINGS.md` (§0) and ends with a mandatory review step:

- **`verified-source`** — confirmed directly in disassembly, binaries, or official CFW/SDK source code.
- **`verified-test`** — measured by a static verifier, PPSSPP telemetry, screenshot QA, or real PSP hardware.
- **`user-preference`** — workflow or visual defaults (never overrides hardware facts).
- **`inferred`** — allowed **only** for `open` gaps and `(unverified)` markers (`validate.py` rejects `fixed` entries backed by `inferred` evidence!).

After every edit, `validate.py --sync-global` checks YAML frontmatter (including folded `>-` blocks and the 1024-char limit), bidirectional file-map links, sequential `L-NNN` schema, evidence rules, counts `(unverified)`/`(conflict)` markers, and byte-for-byte `SHA-256` syncs across all installed skill roots.

<details>
<summary><b>Real lessons already captured (L-001 – L-005 per skill) &amp; open gaps (G-001 – G-003)</b></summary>
<br />

**`psp-game-optimization/LEARNINGS.md`:**
- **`L-001` (`verified-source` + `verified-test`)** — Fixed `m_vehiclesLoaded[20]` Use-After-Free crash when `desired == 20` via `$gp`-relative `32/64 MiB` auto-scaling (`12 → 15`, `7 → 14` for `2×` upscale, leaving `5–6` reserve slots; `ov20 = 0`).
- **`L-002` (`verified-source` + `verified-test`)** — Fixed random near-player vehicle despawns caused by `ARK-4` ignoring `PARAM.SFO` `MEMSIZE=1` for ISOs (`apitype == 0x120`) + inflated pending queues (`32 → 16` reverted; `StreamHeap = 34.85 MiB`, `emVehDel = 0`).
- **`L-003` (`verified-test`)** — Full Flash `ARK-4` installs omit `ARK_01234/`; auto-configurator must create `ms0:/SEPLUGINS/SETTINGS.TXT` when absent.
- **`L-004` (`verified-test`)** — Replaced racy halting WebSocket breakpoints in PPSSPP with `--disable-config-bool=IgnoreBadMemAccess` + 6-instruction non-halting MIPS counter trampolines.
- **`L-005` (`verified-test`)** — Always pass resolved absolute ISO paths to `PPSSPPWindows64.exe` and verify `CPedPool` vs `CVehiclePool` offsets in disassembly.

**`psp-game-enhancement/LEARNINGS.md`:**
- **`L-001` (`verified-source`)** — `GE_CMD 0xC9` is `TEXFUNC` (**do not touch!**); actual `TEXSLOPE` is `0xD0`.
- **`L-002` (`verified-source` + `verified-test`)** — Fixed `4.00 MiB` kernel `VolatileHeap` world `.IMG` chunks (`98.9–100.3%` full) must stay `1×` in-place; `2×` `CLUT8` goes only into expandable `StreamingHeap`.
- **`L-003` (`verified-test`)** — `2×` textures + `480×272` raw + `-0.75 LOD` shimmered; fixed with `Clean 512×320 → 480×272 RGBA8888 SSAA` + `-0.25 LOD` (`0xC8FC0002`) trilinear calibration (`113/113` static + `10/10` 4-district PPSSPP pass).
- **`L-004` (`verified-source` + `verified-test`)** — Skip only temporal `Trails` feedback at `0x08A08348` to remove smear while preserving `g_bTrails == 1` sunset palette and explosion/damage screen flashes.
- **`L-005` (`user-preference`)** — Prioritize textures + `L2` lighting + `SSAA` without inflating 3D mesh `LOD`, with distinct XMB covers per edition.

</details>

---

## Repository layout

```text
psp-game-skills/
├── psp-game-optimization/
│   ├── SKILL.md
│   ├── LEARNINGS.md
│   ├── references/
│   │   ├── ark4-cfw-and-64mb-ram.md
│   │   ├── mips-prx-and-streaming-patches.md
│   │   ├── iso9660-archives-and-usb-deploy.md
│   │   └── ppsspp-telemetry-and-stress-test.md
│   └── scripts/validate.py
├── psp-game-enhancement/
│   ├── SKILL.md
│   ├── LEARNINGS.md
│   ├── references/
│   │   ├── ge-display-ssaa-and-postfx.md
│   │   ├── ge-sampling-and-swizzled-textures.md
│   │   ├── 2x-upscale-and-heap-budgets.md
│   │   └── lighting-coronas-and-xmb-branding.md
│   └── scripts/validate.py
├── artwork/                         # Light/Dark README SVG banners
├── CONTRIBUTING.md
├── LICENSE
├── README.md
└── README.ru.md
```

---

## Contributing

Read [`CONTRIBUTING.md`](./CONTRIBUTING.md) before opening a PR — never commit proprietary game files (`.iso`, `.cso`, `.prx`, `.elf`, `.dtz`, `.lvz`, `.img`). Contributions closing open gaps `G-001`–`G-003` with primary evidence are very welcome.

MIT © 2026 [neckmnull](https://github.com/neckmnull)
