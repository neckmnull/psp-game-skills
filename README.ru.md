<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./artwork/hero-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./artwork/hero-light.svg" />
  <img src="./artwork/hero-light.svg" width="100%" alt="psp-game-skills — самообучающиеся ИИ-скиллы для оптимизации и улучшения графики игр PSP" />
</picture>

<br />

<img src="https://img.shields.io/badge/validator-Python%203.10%2B%20%C2%B7%200%20deps%20%C2%B7%20--self--test-22D3EE?style=flat-square&amp;labelColor=0F172A" alt="Zero-dependency Python validator with --self-test" />
<img src="https://img.shields.io/badge/hardware-PSP--1000%20%E2%86%92%203008%20%C2%B7%20ARK--4%20%C2%B7%20PPSSPP-7C3AED?style=flat-square&amp;labelColor=0F172A" alt="Целевое железо: PSP-1000..3008, ARK-4, PPSSPP" />
<img src="https://img.shields.io/badge/architecture-Allegrex%20MIPS%20%C2%B7%202%20MiB%20eDRAM%20%C2%B7%2064%20MiB%20P2-0891B2?style=flat-square&amp;labelColor=0F172A" alt="Архитектура: Allegrex MIPS, 2 MiB eDRAM, 64 MiB P2" />
<img src="https://img.shields.io/badge/self--improving-evidence--gated-DB2777?style=flat-square&amp;labelColor=0F172A" alt="Самообучающиеся по доказательствам" />

<br /><br />

Два **самообучающихся** скилла в формате `SKILL.md` для реальной **PlayStation Portable** (`PSP-1000/2000/3000/Go/Street`, прошивки `ARK-4` / `PRO-C2`) и **PPSSPP** — собранные из практики MIPS-дизассемблирования, патчинга PRX, аудита исходников `ARK-4` и многорайонных стресс-тестов.<br />
Работают в **Claude Code**, **Antigravity**, **Codex / T3 Code** и любых других агентах с поддержкой `SKILL.md`.

<br />

<sub>
  <a href="#два-скилла">Два скилла</a> ·
  <a href="#установка">Установка</a> ·
  <a href="#самообучение-по-доказательствам">Самообучение</a> ·
  <a href="#структура-репозитория">Структура</a> ·
  <a href="./README.md">English</a>
</sub>

</div>

---

## Два скилла

| Скилл | Назначение | Ключевые приёмы |
|---|---|---|
| [`psp-game-optimization`](./psp-game-optimization/SKILL.md) | **Скорость, RAM, стриминг и безопасная заливка** | Авто-проба `32/64 МиБ` (`sceKernelMaxFreeMemSize() >> 24`), ловушка путей `SETTINGS.TXT` в `ARK-4` и отключение `infernocache`, чистые MIPS-патчи без коллизий `SHT_PRXREL`, лимит `1 модель/кадр`, чанки `128 КиБ` под `FAT32 64 КиБ`, защита от Use-After-Free в кольцевых буферах, lossless ISO9660 + Hot-Pool + симулятор `sceDeflateDecompress`, неблокирующие MIPS-трамплины счётчиков в PPSSPP и непрерывная USB-запись с `FILE_FLAG_NO_BUFFERING` `SHA-256`. |
| [`psp-game-enhancement`](./psp-game-enhancement/SKILL.md) | **Сглаживание, текстуры, свет и обложки XMB** | Разметка `2 МиБ eDRAM`, резкий `480×272 1:1` vs **чистый `512×320 → 480×272 RGBA8888 SSAA`** (без шлейфов `Trails`, с сохранением палитры `g_bTrails = 1` и вспышек урона), карта регистров GE (`0xC6`, `0xC8 TEXLEVEL`, `0xD0 TEXSLOPE`, ловушка `0xC9 TEXFUNC`), эталонный кодек `16×8` swizzle `CLUT4/8`, `2×` `CLUT8` апскейл в `StreamingHeap` (при защите `4 МиБ VolatileHeap`), анти-шиммер `-0.25 LOD`, свет/огни без раздувания геометрии `LOD` и уникальные обложки `ICON0`/`PIC1` при общем `DISC_ID`. |

---

## Установка

### Windows (PowerShell)

```powershell
git clone https://github.com/neckmnull/psp-game-skills

# Claude Code
Copy-Item -Recurse psp-game-skills\psp-game-optimization, psp-game-skills\psp-game-enhancement "$env:USERPROFILE\.claude\skills\"

# Antigravity
Copy-Item -Recurse psp-game-skills\psp-game-optimization, psp-game-skills\psp-game-enhancement "$env:USERPROFILE\.gemini\config\skills\"

# Codex / T3 Code
Copy-Item -Recurse psp-game-skills\psp-game-optimization, psp-game-skills\psp-game-enhancement "$env:USERPROFILE\.agents\skills\"
```

### macOS / Linux

```bash
git clone https://github.com/neckmnull/psp-game-skills
cp -r psp-game-skills/psp-game-optimization psp-game-skills/psp-game-enhancement ~/.claude/skills/
```

### Проверка и синхронизация между агентами

```bash
python psp-game-optimization/scripts/validate.py --self-test
python psp-game-optimization/scripts/validate.py --sync-global

python psp-game-enhancement/scripts/validate.py --self-test
python psp-game-enhancement/scripts/validate.py --sync-global
```

---

## Самообучение по доказательствам

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./artwork/loop-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./artwork/loop-light.svg" />
    <img src="./artwork/loop-light.svg" width="100%" alt="Четырёхшаговый цикл самообучения: Read LEARNINGS.md, Notice, Prove, Patch & Log + validate.py --sync-global" />
  </picture>
</p>

Каждая задача начинается с чтения **User preferences** и **Open gaps** в `LEARNINGS.md` (§0) и заканчивается обязательной проверкой новых фактов. В справочники попадают только подтверждённые находки (`verified-source` или `verified-test`); догадки (`inferred`) разрешены **только** как открытые пробелы (`G-NNN`) и маркеры `(unverified)` — `scripts/validate.py` автоматически отклоняет записи `fixed` с типом доказательства `inferred` и после правки побайтово синхронизирует скиллы во все установленные каталоги.

---

## Структура репозитория

```text
psp-game-skills/
├── psp-game-optimization/           # SKILL.md, LEARNINGS.md, 4 references/*.md, scripts/validate.py
├── psp-game-enhancement/            # SKILL.md, LEARNINGS.md, 4 references/*.md, scripts/validate.py
├── artwork/                         # Light/Dark SVG-баннеры
├── CONTRIBUTING.md
├── LICENSE
├── README.md
└── README.ru.md
```

Игровые образы и бинарники (`.iso`, `.cso`, `.prx`, `.elf`, `.dtz`, `.lvz`, `.img`) намеренно заблокированы в `.gitignore` и никогда не попадают в репозиторий.

MIT © 2026 [neckmnull](https://github.com/neckmnull)
