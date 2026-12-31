# Contributing

Both skills in this repository improve **strictly from verified evidence** — never from guesses or folklore.

## What makes a valid contribution

1. **Closing an open gap (`G-NNN`)** listed in `psp-game-optimization/LEARNINGS.md` or `psp-game-enhancement/LEARNINGS.md` with primary proof (`verified-source` or `verified-test`).
2. **Documenting a verified PSP engine, CFW (`ARK-4` / `PRO-C2`), GE register, or PPSSPP finding** encountered on real hardware or reproducible emulator testing.
3. **Improving the validator (`scripts/validate.py`)** while keeping zero external dependencies and passing `--self-test`.

## Evidence levels

Every entry in `LEARNINGS.md` must begin its `- Evidence:` line with one of:

- `verified-source` — confirmed directly in disassembly, game binaries, or official CFW/SDK source code (include file, URL, or VA).
- `verified-test` — measured by a static verifier, PPSSPP telemetry, screenshot inspection, or real PSP hardware (include exact metrics).
- `user-preference` — workflow or visual defaults (never overrides hardware facts).
- `inferred` — allowed **only** for `open` gaps and `(unverified)` notes. `validate.py` rejects `fixed` entries backed by `inferred` evidence.

## Before opening a pull request

1. Never commit proprietary game files (`.iso`, `.cso`, `.zso`, `.prx`, `.elf`, `.dtz`, `.lvz`, `.img`, `.pbp`).
2. Edit the narrowest affected `references/*.md` file and preserve existing `(unverified)` / `(conflict)` markers unless your change proves that exact claim.
3. Append the next sequential `### L-NNN · YYYY-MM-DD · fixed|open|preference` entry with `- Context:`, `- Problem:`, `- Fix:`, and `- Evidence:`.
4. Run both validators and self-tests locally:

```bash
python psp-game-optimization/scripts/validate.py
python psp-game-optimization/scripts/validate.py --self-test
python psp-game-enhancement/scripts/validate.py
python psp-game-enhancement/scripts/validate.py --self-test
```
