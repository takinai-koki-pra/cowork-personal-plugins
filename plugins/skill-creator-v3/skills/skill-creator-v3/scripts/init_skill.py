#!/usr/bin/env python3
"""
Skill Initializer - Creates a new skill from template

Usage:
    init_skill.py <skill-name> --path <path>

Examples:
    init_skill.py processing-pdfs --path ./skills
    init_skill.py analyzing-data --path /custom/location
"""

import sys
from pathlib import Path


SKILL_TEMPLATE = """---
name: {skill_name}
description: |
  [TODO: Third-person description. Include BOTH what the skill does AND when to use it.
  Include trigger keywords. Max 1024 chars. No angle brackets.]
---

# {skill_title}

[TODO: Write concise instructions. Under 500 lines. Only add context Claude doesn't already have.
Use imperative form. Link to reference files for detailed content.]
"""

EXAMPLE_SCRIPT = '''#!/usr/bin/env python3
"""
Example script for {skill_name}.
Replace with actual implementation or delete if not needed.
"""

def main():
    print("Example script for {skill_name}")
    # TODO: Implement actual logic

if __name__ == "__main__":
    main()
'''

EXAMPLE_REFERENCE = """# {skill_title} Reference

[TODO: Add detailed reference material here. Include a table of contents if >100 lines.
This file is loaded on-demand when Claude determines it's needed.]
"""


def title_case_skill_name(skill_name):
    """Convert hyphenated skill name to Title Case."""
    return ' '.join(word.capitalize() for word in skill_name.split('-'))


def init_skill(skill_name, path):
    """Initialize a new skill directory with template SKILL.md."""
    skill_dir = Path(path).resolve() / skill_name

    if skill_dir.exists():
        print(f"Error: Skill directory already exists: {skill_dir}")
        return None

    try:
        skill_dir.mkdir(parents=True, exist_ok=False)
    except Exception as e:
        print(f"Error creating directory: {e}")
        return None

    skill_title = title_case_skill_name(skill_name)

    # Create SKILL.md
    skill_md = skill_dir / 'SKILL.md'
    skill_md.write_text(
        SKILL_TEMPLATE.format(skill_name=skill_name, skill_title=skill_title)
    )
    print(f"Created: {skill_md}")

    # Create scripts/ with example
    scripts_dir = skill_dir / 'scripts'
    scripts_dir.mkdir()
    example_script = scripts_dir / 'example.py'
    example_script.write_text(EXAMPLE_SCRIPT.format(skill_name=skill_name))
    example_script.chmod(0o755)
    print(f"Created: {example_script}")

    # Create references/ with example
    refs_dir = skill_dir / 'references'
    refs_dir.mkdir()
    example_ref = refs_dir / 'reference.md'
    example_ref.write_text(EXAMPLE_REFERENCE.format(skill_title=skill_title))
    print(f"Created: {example_ref}")

    # Create assets/ (empty)
    assets_dir = skill_dir / 'assets'
    assets_dir.mkdir()
    print(f"Created: {assets_dir}")

    print(f"\nSkill '{skill_name}' initialized at {skill_dir}")
    print("Next: Edit SKILL.md, implement resources, delete unused example files.")
    return skill_dir


def main():
    if len(sys.argv) < 4 or sys.argv[2] != '--path':
        print("Usage: init_skill.py <skill-name> --path <path>")
        print("  Skill name: lowercase, digits, hyphens only (max 64 chars)")
        print("  Examples:")
        print("    init_skill.py processing-pdfs --path ./skills")
        print("    init_skill.py analyzing-data --path /custom/location")
        sys.exit(1)

    skill_name = sys.argv[1]
    path = sys.argv[3]

    result = init_skill(skill_name, path)
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
