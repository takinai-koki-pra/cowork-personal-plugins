---
name: list-skills
description: >-
  Display all available Claude Code skills grouped by category.
  Use when user says "スキル一覧", "skills", "list skills",
  "使えるスキル", "what skills", "スキルを見せて".
---

Run `bash Scripts/list-skills.sh` from the vault root and display the output to the user.

If the user specifies a filter (e.g., "モバイルで使えるスキル", "PC限定スキル", "globalスキル"), pass the corresponding argument:

| User intent | Argument |
|-------------|----------|
| mobile / モバイル | `mobile` |
| PC / PC限定 | `pc` |
| global / 全リポ | `global` |
| vault / Vault専用 | `vault` |
| specific category | `global-mobile`, `global-pc`, `vault-mobile`, `vault-pc` |
| all / 全部 (default) | (no argument) |
