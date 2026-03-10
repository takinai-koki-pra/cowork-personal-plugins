---
name: skill-finder
description: Search for existing Claude Code skills and MCP servers. Use when the user asks "〇〇のスキルを探して", "〇〇のMCPサーバーはある?", "〇〇を自動化するスキルはある?", "参考になるスキルを見つけて", or wants to find existing skills/MCP servers for a specific task or domain. Helps users discover Anthropic official skills, MCP servers, community skills on GitHub, and implementation patterns.
---

# Skill & MCP Finder

Search for existing Claude Code skills and MCP servers, and provide detailed analysis to help users leverage existing work.

## Workflow

### 1. Search Category & Keywords

**A. Category Selection**

Ask user to select search category:

| Category | What to search |
|----------|---------------|
| Skills | Claude Code skills (SKILL.md) |
| MCP | MCP servers (mcp-server, modelcontextprotocol) |
| Both | Skills + MCP servers |

If the user's request clearly indicates one category (e.g., "MCPサーバーを探して" → MCP, "スキルを探して" → Skills), select automatically and confirm.

**B. Keyword Extraction**

Analyze user's request to generate search keywords:
- Main functionality (e.g., "excel", "spreadsheet")
- Related technologies (e.g., "markdown", "conversion")
- Domain terms (e.g., "meeting notes", "automation")

Ask user to confirm: category, keywords, and optional time filter (all / last 3 months / last 6 months).

### 2. Multi-Stage Search (Metadata Only)

Run searches based on selected category. If "Both", run all searches.

**A. Local Search**

```bash
# [Skills] Search local skills directory
for skill_dir in ~/.claude/skills/*/; do
  if [ -f "$skill_dir/SKILL.md" ]; then
    grep -qi "{keyword}" "$skill_dir/SKILL.md" && echo "[Skill] $(basename $skill_dir)"
  fi
done

# [MCP] Search local MCP config
if [ -f ~/.claude.json ]; then
  cat ~/.claude.json | python3 -c "
import json, sys
config = json.load(sys.stdin)
for name, cfg in config.get('mcpServers', {}).items():
    print(f'[MCP] {name}: {cfg.get(\"command\", \"\")} {\" \".join(cfg.get(\"args\", []))}')" 
fi
```

**B. GitHub Search**

```bash
# [Skills] Search for SKILL.md files
gh search repos "SKILL.md {keyword}" \
  --sort stars \
  --limit 100 \
  --json fullName,description,stargazersCount,updatedAt,url

# [MCP] Search for MCP servers
gh search repos "mcp-server {keyword}" \
  --sort stars \
  --limit 100 \
  --json fullName,description,stargazersCount,updatedAt,url
```

**C. WebSearch (Fallback)**

Only if A+B return 0-2 results:
```
# [Skills]
"Claude Code skill {keyword} site:github.com"

# [MCP]
"mcp server {keyword} site:github.com"
```

### 3. Filter and Rank

**Evaluation criteria (priority order):**
1. Anthropic official → Top priority
2. Star count → Community skills: 10+ stars
3. Last updated → Prefer 2024+
4. Fork count → Indicates practical use
5. Match precision → Exact > Similar > Related

**Filters:**
- Remove: Time filter violations, <10 stars (community), duplicates
- Sort: By evaluation criteria above

### 4. Paginated Display (10 per page)

Show 10 results at a time with metadata only:

```markdown
## Search Results

Found 35 total, showing top 10 (1-10)

### Exact Match
1. [Skill] **xlsx** (Anthropic Official) ★69.8k - 2025/12 updated
   - Purpose: Comprehensive Excel creation and editing
   - Repo: github.com/anthropics/skills

2. [MCP] **mcp-server-spreadsheet** (Community) ★85 - 2025/11 updated
   - Purpose: Spreadsheet operations via MCP
   - Repo: github.com/user/mcp-server-spreadsheet

3. [Skill] **spreadsheet-automation** (Community) ★120 - 2025/01 updated
   - Purpose: Spreadsheet automation workflows
   - Repo: github.com/user/spreadsheet-automation

...

**Actions:**
- View details: Specify numbers (e.g., 1, 3, 5)
- Next page: "Next" or "11-20"
- Previous page: "Back" (if on page 2+)
```

### 5. User Selection

Wait for user to:
- Select skills for detailed analysis (by number)
- Navigate pages ("Next", "Back")
- Refine search (back to step 1)

### 6. Detailed Analysis (Selected Skills Only)

For each selected skill, fetch and analyze:

**Directory structure:**
```bash
# Get repository structure
gh api repos/{owner}/{repo}/contents/{skill-path} \
  | jq -r '.[] | "\(.type): \(.name) (\(.size) bytes)"'
```

**Analysis dimensions:**
1. **Purpose match** (★★★ Perfect / ★★☆ Needs customization / ★☆☆ Reference only)
2. **Directory structure** (SKILL.md, scripts/, references/, assets/)
3. **Usability** (Well-organized / Needs customization / Reference only)
4. **Brief rationale** (1-2 lines)
5. **Implementation** (Language, libraries, data flow)

### 7. Two-Level Output

**A. Console Output (Brief)**

```markdown
## Search Results: {keyword}

Found {total}, analyzed {checked}

---

## Analyzed Results

### 1. [Skill] xlsx ★★★ Perfect Match
- **Match**: Perfect for Excel operations
- **Structure**: SKILL.md + scripts/ (3 files) + references/ + assets/
- **Usability**: Well-organized, ready to use
- **Implementation**: Python/openpyxl

...

---

📄 Full details saved to Obsidian
→ 00_Inbox/skill_search_{keyword}_{date}.md

---

## Recommended Actions
1. **Clone xlsx** - Top candidate
2. Review spreadsheet-automation - If customization needed
3. View next 10 - Explore more options
```

**B. Obsidian File (Detailed)**

Save detailed report to:
```
00_Inbox/
└── skill_search_{keyword}_{date}.md
```

See references/output-format.md for full Obsidian file structure.

## Error Handling

**No results found:**
- Suggest alternative keywords
- Suggest related technology skills
- Recommend creating new skill with skill-creator

**Too many results:**
- Show top 10 with pagination
- Display evaluation criteria

**GitHub API limit:**
- Check: `gh auth status`
- Fallback to WebSearch

## Key References

- **references/search-strategies.md** - Detailed search commands, keyword mapping
- **references/output-format.md** - Obsidian file template and structure

## Token Efficiency

- **Steps 1-5**: Near zero (metadata only)
- **Step 6**: ~2,400 tokens per selected skill
- **Step 7**: Output only (no additional reads)
