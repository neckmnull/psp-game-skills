#!/usr/bin/env python3
"""Integrity checker & global sync tool for self-improving PSP agent skills.

Usage:
  python scripts/validate.py               # validate this skill
  python scripts/validate.py --self-test   # test the validator logic
  python scripts/validate.py --sync-global # validate, then sync to installed skill roots

Zero external dependencies (Python 3.10+ stdlib only). Exit code 1 on any error.
"""
from __future__ import annotations

import hashlib
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
STATUSES = {"fixed", "open", "preference"}
EVIDENCE = ("verified-source", "verified-test", "user-preference", "inferred")
ENTRY_RE = re.compile(r"^### (L-\d{3}) · (\d{4}-\d{2}-\d{2}) · (\w+)\s*$", re.M)
BACKTICK_LINK_RE = re.compile(r"`((?:references|examples|scripts)/[\w.\-/]+|LEARNINGS\.md)`")
MD_LINK_RE = re.compile(r"\]\(\./((?:references|examples|scripts)/[^)#]+|LEARNINGS\.md)\)")
REQUIRED_LEARNINGS_HEADINGS = ("## User preferences", "## Open gaps", "## Log")
SYNC_ITEMS = ("SKILL.md", "LEARNINGS.md", "references", "scripts")


def _extract_description(frontmatter: str) -> str | None:
    lines = frontmatter.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^description:\s*(.*)$", line)
        if not m:
            continue
        val = m.group(1).strip()
        if val in (">-", ">", "|-", "|"):
            parts: List[str] = []
            for cont in lines[i + 1 :]:
                if cont.startswith((" ", "\t")) or cont == "":
                    if cont.strip():
                        parts.append(cont.strip())
                else:
                    break
            return " ".join(parts).strip()
        return val.strip("\"'")
    return None


def check_skill_md(text: str, skill_dir_name: str) -> List[str]:
    errors: List[str] = []
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        return ["SKILL.md: missing YAML frontmatter"]
    front = m.group(1)
    name_m = re.search(r"^name:\s*(.+)$", front, re.M)
    if not name_m or name_m.group(1).strip() != skill_dir_name:
        errors.append(f"SKILL.md: frontmatter name must be '{skill_dir_name}'")
    desc = _extract_description(front)
    if not desc:
        errors.append("SKILL.md: frontmatter description missing or empty")
    elif len(desc) > 1024:
        errors.append(f"SKILL.md: description is {len(desc)} chars (max 1024)")
    return errors


def check_links(text: str, root: Path) -> List[str]:
    errors: List[str] = []
    linked = set(BACKTICK_LINK_RE.findall(text)) | set(MD_LINK_RE.findall(text))
    for rel in sorted(linked):
        target = root / rel
        if not target.exists():
            errors.append(f"SKILL.md links missing file: {rel}")
        elif target.is_file() and target.stat().st_size == 0:
            errors.append(f"SKILL.md links empty file: {rel}")

    refs_dir = root / "references"
    if refs_dir.is_dir():
        for f in sorted(refs_dir.glob("*.md")):
            rel = f"references/{f.name}"
            if rel not in linked:
                errors.append(f"{rel} is not listed in SKILL.md")
    if (root / "LEARNINGS.md").exists() and "LEARNINGS.md" not in linked:
        errors.append("LEARNINGS.md is not listed in SKILL.md")
    if (root / "scripts" / "validate.py").exists() and "scripts/validate.py" not in linked:
        errors.append("scripts/validate.py is not listed in SKILL.md")
    return errors


def check_learnings(text: str) -> List[str]:
    errors: List[str] = []
    for heading in REQUIRED_LEARNINGS_HEADINGS:
        if heading not in text:
            errors.append(f"LEARNINGS.md: missing required heading '{heading}'")

    ids = ENTRY_RE.findall(text)
    seen = set()
    for idx, (eid, _date, status) in enumerate(ids, start=1):
        expected_id = f"L-{idx:03d}"
        if eid in seen:
            errors.append(f"LEARNINGS.md: duplicate id {eid}")
        elif eid != expected_id:
            errors.append(f"LEARNINGS.md: expected sequential id {expected_id}, got {eid}")
        seen.add(eid)
        if status not in STATUSES:
            errors.append(f"LEARNINGS.md: {eid} has status '{status}', expected one of {sorted(STATUSES)}")

    blocks = ENTRY_RE.split(text)[1:]  # [id, date, status, body, id, ...]
    for i in range(0, len(blocks), 4):
        eid, _date, status, body = blocks[i : i + 4]
        for field in ("Context", "Problem", "Fix", "Evidence"):
            if f"- {field}:" not in body:
                errors.append(f"LEARNINGS.md: {eid} lacks '- {field}:' line")
        ev = re.search(r"- Evidence:\s*(\S+)", body)
        if ev:
            token = ev.group(1).strip(".,;:*`")
            if not token.startswith(EVIDENCE):
                errors.append(f"LEARNINGS.md: {eid} evidence must start with one of {EVIDENCE} (got '{token}')")
            elif status == "fixed" and token.startswith("inferred"):
                errors.append(f"LEARNINGS.md: {eid} cannot have status 'fixed' with 'inferred' evidence")

    gaps = re.findall(r"^- (G-\d{3})\b", text, re.M)
    if len(gaps) != len(set(gaps)):
        errors.append("LEARNINGS.md: duplicate gap id")
    return errors


def _dir_hashes(root: Path) -> Dict[str, str]:
    hashes: Dict[str, str] = {}
    for item in SYNC_ITEMS:
        p = root / item
        if p.is_file():
            hashes[item] = hashlib.sha256(p.read_bytes()).hexdigest()
        elif p.is_dir():
            for fp in sorted(p.rglob("*")):
                if fp.is_file() and "__pycache__" not in fp.parts and fp.suffix != ".pyc":
                    rel = fp.relative_to(root).as_posix()
                    hashes[rel] = hashlib.sha256(fp.read_bytes()).hexdigest()
    return hashes


def validate_skill(root: Path = ROOT) -> Tuple[List[str], int, int]:
    skill_path = root / "SKILL.md"
    if not skill_path.exists():
        return ["SKILL.md missing"], 0, 0
    skill_text = skill_path.read_text(encoding="utf-8")
    errors = check_skill_md(skill_text, root.name) + check_links(skill_text, root)
    learn_path = root / "LEARNINGS.md"
    if learn_path.exists():
        errors += check_learnings(learn_path.read_text(encoding="utf-8"))
    else:
        errors.append("LEARNINGS.md missing")
    refs_dir = root / "references"
    refs_text = "".join(p.read_text(encoding="utf-8") for p in sorted(refs_dir.glob("*.md"))) if refs_dir.is_dir() else ""
    return errors, refs_text.count("(unverified)"), refs_text.count("(conflict)")


def _discover_sync_targets(root: Path) -> List[Path]:
    home = Path.home()
    candidates = [
        home / ".gemini" / "config" / "skills",
        home / ".agents" / "skills",
        home / ".claude" / "skills",
    ]
    # Also sync back to workspace .agents/skills when invoked from a repo checkout like <ws>/psp-game-skills/<skill>
    ws_agents_skills = root.parent.parent / ".agents" / "skills"
    if ws_agents_skills.is_dir():
        candidates.append(ws_agents_skills)

    targets: List[Path] = []
    seen = {root.resolve()}
    for parent in candidates:
        if not parent.is_dir():
            continue
        dst = (parent / root.name).resolve()
        if dst not in seen:
            seen.add(dst)
            targets.append(dst)
    return targets


def sync_global(root: Path = ROOT) -> int:
    errors, unv, conf = validate_skill(root)
    print(f"[{root.name}] (unverified) markers: {unv}, (conflict) markers: {conf}")
    if errors:
        for e in errors:
            print("ERROR:", e)
        print(f"{len(errors)} error(s) — aborting sync")
        return 1

    src_hashes = _dir_hashes(root)
    targets = _discover_sync_targets(root)
    if not targets:
        print("No existing global skill directories found to sync.")
        return 0

    for dst in targets:
        if dst.exists():
            shutil.rmtree(dst)
        dst.mkdir(parents=True, exist_ok=True)
        for item in SYNC_ITEMS:
            sp = root / item
            dp = dst / item
            if sp.is_file():
                shutil.copy2(sp, dp)
            elif sp.is_dir():
                shutil.copytree(
                    sp,
                    dp,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )
        dst_hashes = _dir_hashes(dst)
        if dst_hashes != src_hashes:
            print(f"ERROR: SHA-256 parity mismatch after syncing {dst}")
            return 1
        print(f"[SYNCED + PARITY OK] {dst} ({len(dst_hashes)} files)")
    print("OK")
    return 0


def main() -> int:
    errors, unv, conf = validate_skill(ROOT)
    print(f"[{ROOT.name}] (unverified) markers: {unv}, (conflict) markers: {conf}")
    for e in errors:
        print("ERROR:", e)
    print("OK" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


def self_test() -> int:
    # Frontmatter tests: single-line & folded >- block
    assert check_skill_md("---\nname: x\ndescription: y\n---\n", "x") == []
    assert check_skill_md("---\nname: x\ndescription: >-\n  line one\n  line two\n---\n", "x") == []
    assert check_skill_md("---\nname: z\ndescription: y\n---\n", "x")
    assert check_skill_md("no front", "x")
    assert check_skill_md(f"---\nname: x\ndescription: {'a' * 1025}\n---\n", "x")

    # Learnings tests
    hdr = "## User preferences\n- a\n\n## Open gaps\n- G-001 test\n\n## Log\n"
    good = hdr + "### L-001 · 2026-12-31 · fixed\n- Context: a\n- Problem: b\n- Fix: c\n- Evidence: verified-test.\n"
    assert check_learnings(good) == []

    bad = (
        hdr
        + "### L-001 · 2026-12-31 · fixed\n- Context: a\n- Problem: b\n- Fix: c\n- Evidence: inferred.\n"
        + "### L-001 · 2026-12-31 · done\n- Context: a\n- Evidence: guess\n"
        + "### L-005 · 2026-12-31 · open\n- Context: a\n- Problem: b\n- Fix: c\n- Evidence: inferred.\n"
    )
    errs = check_learnings(bad)
    assert any("cannot have status 'fixed' with 'inferred'" in e for e in errs), errs
    assert any("duplicate id" in e for e in errs), errs
    assert any("status 'done'" in e for e in errs), errs
    assert any("lacks '- Problem:'" in e for e in errs), errs
    assert any("evidence must start" in e for e in errs), errs
    assert any("expected sequential id L-003" in e for e in errs), errs
    print("self-test OK")
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    if "--sync-global" in sys.argv:
        sys.exit(sync_global())
    sys.exit(main())
