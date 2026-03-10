#!/usr/bin/env python3
"""
Quick validation script for skills - checks structure, frontmatter, and common anti-patterns.
"""

import sys
import re
import yaml
from pathlib import Path


def validate_skill(skill_path):
    """Validate a skill. Returns (valid, message) tuple."""
    skill_path = Path(skill_path)
    warnings = []

    # Check SKILL.md exists
    skill_md = skill_path / 'SKILL.md'
    if not skill_md.exists():
        return False, "SKILL.md not found"

    content = skill_md.read_text(encoding='utf-8')

    # --- Frontmatter validation ---
    if not content.startswith('---'):
        return False, "No YAML frontmatter found"

    match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if not match:
        return False, "Invalid frontmatter format"

    try:
        frontmatter = yaml.safe_load(match.group(1))
        if not isinstance(frontmatter, dict):
            return False, "Frontmatter must be a YAML dictionary"
    except yaml.YAMLError as e:
        return False, f"Invalid YAML in frontmatter: {e}"

    ALLOWED_PROPERTIES = {'name', 'description', 'license', 'allowed-tools', 'metadata'}
    unexpected = set(frontmatter.keys()) - ALLOWED_PROPERTIES
    if unexpected:
        return False, f"Unexpected frontmatter key(s): {', '.join(sorted(unexpected))}. Allowed: {', '.join(sorted(ALLOWED_PROPERTIES))}"

    if 'name' not in frontmatter:
        return False, "Missing 'name' in frontmatter"
    if 'description' not in frontmatter:
        return False, "Missing 'description' in frontmatter"

    # Validate name
    name = str(frontmatter['name']).strip()
    if not re.match(r'^[a-z0-9-]+$', name):
        return False, f"Name '{name}' must be lowercase letters, digits, and hyphens only"
    if name.startswith('-') or name.endswith('-') or '--' in name:
        return False, f"Name '{name}' cannot start/end with hyphen or contain consecutive hyphens"
    if len(name) > 64:
        return False, f"Name too long ({len(name)} chars). Max 64."

    # Validate description
    desc = str(frontmatter['description']).strip()
    if not desc:
        return False, "Description is empty"
    if '<' in desc or '>' in desc:
        return False, "Description cannot contain angle brackets (< or >)"
    if len(desc) > 1024:
        return False, f"Description too long ({len(desc)} chars). Max 1024."

    # --- Description quality warnings ---
    desc_lower = desc.lower()
    if not any(kw in desc_lower for kw in ['use when', 'use for', 'use this', 'trigger', 'when the user', 'when working']):
        warnings.append("Description should include when to use the skill (e.g., 'Use when...')")
    if desc.startswith(('I ', 'You ', 'We ')):
        warnings.append("Description should be third-person (not 'I can...' or 'You can...')")
    if len(desc) < 50:
        warnings.append(f"Description is short ({len(desc)} chars). Consider adding trigger contexts.")

    # --- Body validation ---
    body = content[match.end():].strip()
    body_lines = body.split('\n')
    line_count = len(body_lines)

    if line_count > 500:
        warnings.append(f"Body is {line_count} lines (recommended max: 500). Consider splitting to reference files.")

    # Check for TODO placeholders
    todo_count = body.count('[TODO')
    if todo_count > 0:
        warnings.append(f"Body contains {todo_count} [TODO] placeholder(s)")

    # Check for Windows-style paths
    win_paths = re.findall(r'[a-zA-Z]:\\|\\[a-zA-Z]', body)
    if win_paths:
        warnings.append(f"Found Windows-style paths. Use forward slashes: {win_paths[:3]}")

    # Check for "When to Use" section in body (should be in description)
    if re.search(r'#+\s*when\s+to\s+use', body, re.IGNORECASE):
        warnings.append("'When to Use' section found in body. Move this to the frontmatter description.")

    # Check for unnecessary files
    unnecessary = ['README.md', 'CHANGELOG.md', 'INSTALLATION_GUIDE.md', 'QUICK_REFERENCE.md']
    for fname in unnecessary:
        if (skill_path / fname).exists():
            warnings.append(f"Unnecessary file found: {fname}. Remove it.")

    # --- Result ---
    if warnings:
        warning_text = "\n  - ".join(warnings)
        return True, f"Skill is valid with warnings:\n  - {warning_text}"
    return True, "Skill is valid!"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python quick_validate.py <skill_directory>")
        sys.exit(1)

    valid, message = validate_skill(sys.argv[1])
    print(message)
    sys.exit(0 if valid else 1)
