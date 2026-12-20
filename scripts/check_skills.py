#!/usr/bin/env python3
"""Check that every skill, its references and the plugin manifests are well formed.

  python3 scripts/check_skills.py

Standard library only.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_WORDS = 2000  # keep the always-loaded part of a skill cheap
errors = []


def frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    fields = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith(" "):
            fields[key.strip()] = value.strip()
    return fields


skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
if not skills:
    errors.append("no skills found under skills/")

for path in skills:
    rel = path.relative_to(ROOT)
    text = path.read_text(encoding="utf-8")
    fields = frontmatter(text)
    if fields is None:
        errors.append(f"{rel}: missing --- frontmatter ---")
        continue
    name, desc = fields.get("name", ""), fields.get("description", "")
    if name != path.parent.name:
        errors.append(f"{rel}: name '{name}' does not match folder '{path.parent.name}'")
    if not NAME_RE.match(name) or len(name) > 64:
        errors.append(f"{rel}: name must be lowercase letters, digits and hyphens, at most 64 characters")
    if not desc:
        errors.append(f"{rel}: description is empty")
    elif len(desc) > 1024:
        errors.append(f"{rel}: description is {len(desc)} characters (max 1024)")
    words = len(text.split())
    if words > MAX_WORDS:
        errors.append(f"{rel}: {words} words (max {MAX_WORDS}); move detail into references/")
    for ref in re.findall(r"`((?:references|scripts)/[^`]+)`", text):
        if not (path.parent / ref).exists():
            errors.append(f"{rel}: points to {ref}, which does not exist")

for manifest in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
    try:
        json.loads((ROOT / manifest).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        errors.append(f"{manifest}: {exc}")

for e in errors:
    print(f"error: {e}")
print(f"{len(skills)} skills checked, {len(errors)} errors")
sys.exit(1 if errors else 0)
