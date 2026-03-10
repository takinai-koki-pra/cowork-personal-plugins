# Search Strategies - Detailed Implementation

## Keyword Extraction

### Common Synonyms and Related Terms

Build search queries with synonyms to improve coverage:

```
Excel → excel, spreadsheet, xlsx, workbook
PDF → pdf, document, portable document
Markdown → markdown, md, markup
Meeting → meeting, minutes, notes, memo
Automation → automation, workflow, automate
```

### Multi-Keyword Strategy

Combine main functionality + domain + format:
- Main: `excel`, `spreadsheet`
- Domain: `meeting`, `notes`, `minutes`
- Format: `markdown`, `md`

Search: `"SKILL.md excel markdown meeting"`

---

## Local Search

### Skills (Anthropic Official + Installed)

```bash
# List skill names
ls -1 ~/.claude/skills/ | grep -v "^\." | grep -v "\.md$"

# List with descriptions
for skill_dir in ~/.claude/skills/*/; do
  if [ -f "$skill_dir/SKILL.md" ]; then
    name=$(basename "$skill_dir")
    desc=$(head -10 "$skill_dir/SKILL.md" | grep "^description:" | sed 's/description: //')
    echo "[Skill] $name: $desc"
  fi
done
```

### MCP Servers (Installed)

```bash
# List configured MCP servers from ~/.claude.json
if [ -f ~/.claude.json ]; then
  cat ~/.claude.json | python3 -c "
import json, sys
config = json.load(sys.stdin)
for name, cfg in config.get('mcpServers', {}).items():
    cmd = cfg.get('command', '')
    args = ' '.join(cfg.get('args', []))
    print(f'[MCP] {name}: {cmd} {args}')"
fi
```

### Keyword Search in Local Skills

```bash
# Search in SKILL.md files
for skill_dir in ~/.claude/skills/*/; do
  if [ -f "$skill_dir/SKILL.md" ]; then
    if grep -qi "excel\|spreadsheet" "$skill_dir/SKILL.md"; then
      echo "[Skill] $(basename $skill_dir)"
    fi
  fi
done

# Case-insensitive with context
grep -ri "excel\|spreadsheet" ~/.claude/skills/*/SKILL.md
```

---

## GitHub Search

### Basic Search

```bash
# [Skills] Search for SKILL.md files containing keyword
gh search repos "SKILL.md excel" \
  --sort stars \
  --limit 100 \
  --json fullName,description,stargazersCount,updatedAt,url

# [MCP] Search for MCP servers containing keyword
gh search repos "mcp-server excel" \
  --sort stars \
  --limit 100 \
  --json fullName,description,stargazersCount,updatedAt,url

# Multiple keywords (AND)
gh search repos "SKILL.md excel spreadsheet" \
  --sort stars \
  --limit 100

# Multiple keywords (OR) - use in:readme
gh search repos "SKILL.md (excel OR spreadsheet)" \
  --sort stars \
  --limit 100
```

### Time Filters

```bash
# Last 3 months
gh search repos "SKILL.md excel pushed:>$(date -d '-3 months' +%Y-%m-%d)" \
  --sort stars \
  --limit 100

# Last 6 months
gh search repos "SKILL.md excel pushed:>$(date -d '-6 months' +%Y-%m-%d)" \
  --sort stars \
  --limit 100

# Specific date range
gh search repos "SKILL.md excel pushed:2024-01-01..2024-12-31" \
  --sort stars \
  --limit 100
```

### Repository Filters

```bash
# Anthropic organization only
gh search repos "SKILL.md excel org:anthropics" \
  --sort stars

# Exclude forks
gh search repos "SKILL.md excel fork:false" \
  --sort stars \
  --limit 100

# Minimum stars
gh search repos "SKILL.md excel stars:>10" \
  --sort stars \
  --limit 100

# Language filter
gh search repos "SKILL.md excel language:markdown" \
  --sort stars \
  --limit 100
```

### Combined Filters

```bash
# Best practice: Recent, popular, non-fork
gh search repos "SKILL.md excel" \
  --sort stars \
  --limit 100 \
  --json fullName,description,stargazersCount,updatedAt,url,forkCount \
  | jq '.[] | select(.stargazersCount > 10) | select(.updatedAt > "2024-01-01")'
```

---

## Directory Structure Retrieval

### Using GitHub API

```bash
# Get file tree
gh api repos/{owner}/{repo}/git/trees/{branch}?recursive=1 \
  | jq -r '.tree[] | select(.path | startswith("skill-name")) | "\(.type): \(.path) (\(.size) bytes)"'

# Get specific directory contents
gh api repos/{owner}/{repo}/contents/{skill-path} \
  | jq -r '.[] | "\(.type): \(.name) (\(.size) bytes)"'

# Get SKILL.md content
gh api repos/{owner}/{repo}/contents/{skill-path}/SKILL.md \
  | jq -r '.content' \
  | base64 -d
```

### Using Shallow Clone

```bash
# Clone only specific directory (faster)
git clone --depth 1 --filter=blob:none --sparse {repo-url} /tmp/skill-temp
cd /tmp/skill-temp
git sparse-checkout set {skill-path}

# Show structure
tree -L 3 {skill-path}

# Cleanup
cd ~ && rm -rf /tmp/skill-temp
```

---

## WebSearch (Fallback)

### Search Patterns

```
# [Skills] GitHub-specific
"Claude Code skill {keyword} site:github.com"
"SKILL.md {keyword} site:github.com"

# [MCP] GitHub-specific
"mcp server {keyword} site:github.com"
"modelcontextprotocol {keyword} site:github.com"

# Recent results
"Claude Code {keyword} automation 2025"
"{keyword} skill Claude Code filetype:md"
"{keyword} mcp server 2025"

# Specific repositories
"{keyword} site:github.com/anthropics/skills"
"{keyword} site:github.com/mhattingpete/claude-skills-marketplace"
"{keyword} site:github.com/modelcontextprotocol/servers"
```

### Result Extraction

From WebSearch results:
1. Extract GitHub URLs matching pattern: `github.com/{owner}/{repo}`
2. Check if repository contains `SKILL.md` file
3. Verify it's a Claude Code skill (has proper frontmatter)

---

## Evaluation and Ranking

### Scoring Algorithm

```python
def calculate_score(skill):
    score = 0

    # Anthropic official (highest priority)
    if skill.is_anthropic_official:
        score += 10000

    # Star count (logarithmic scale)
    score += log10(skill.stars + 1) * 100

    # Recency bonus (within last year)
    days_since_update = (now - skill.updated_at).days
    if days_since_update < 365:
        score += (365 - days_since_update) / 365 * 50

    # Fork count (indicates practical use)
    score += log10(skill.forks + 1) * 20

    # Match precision
    if exact_match(skill.name, keyword):
        score += 200
    elif partial_match(skill.description, keyword):
        score += 100
    elif related_terms(skill.content, keyword):
        score += 50

    return score
```

### Filtering Rules

**Minimum requirements:**
- Community skills: ≥10 stars
- Last updated: 2024-01-01 or later (if time filter applied)
- Has valid SKILL.md with frontmatter
- Not a duplicate repository

**Sorting:**
1. Anthropic official first
2. By calculated score (descending)
3. By star count (descending) as tiebreaker

---

## Error Handling

### GitHub API Rate Limit

```bash
# Check rate limit status
gh api rate_limit | jq '.rate'

# If exceeded, wait or use fallback
if ! gh auth status &>/dev/null; then
    echo "GitHub CLI not authenticated. Using WebSearch fallback."
fi
```

### No Results Found

**Actions:**
1. Suggest alternative keywords (synonyms, related terms)
2. Suggest related technology skills (e.g., docx for spreadsheet-like tasks)
3. Recommend creating new skill with skill-creator

**Example message:**
```markdown
🔍 No skills found for "{keyword}"

**Suggestions:**
- Try alternative keywords: "{synonym1}", "{synonym2}"
- Related skills that might help: {related_skill1}, {related_skill2}
- Create new skill: Use `/skill-creator` to build one
```

---

## Pagination Implementation

### State Management

```python
class PaginationState:
    results: List[Skill]  # All results
    page_size: int = 10
    current_page: int = 0

    def get_current_page(self):
        start = self.current_page * self.page_size
        end = start + self.page_size
        return self.results[start:end]

    def next_page(self):
        if (self.current_page + 1) * self.page_size < len(self.results):
            self.current_page += 1
            return True
        return False

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            return True
        return False
```

### Display Format

```markdown
🔍 Found {total} total, showing {start}-{end}

[Results 1-10]

---
**Page {current}/{total_pages}**
Actions: View details (1,3,5) | Next | Back
```

---

## Reference Information

### Major Repositories

**Skills:**

1. **Anthropic Official**: `github.com/anthropics/skills`
   - 16 high-quality skills
   - Gold standard implementations
   - Always check first

2. **SkillsMP**: `github.com/mhattingpete/claude-skills-marketplace`
   - Engineering workflow focus
   - Git automation, testing, code review

3. **Awesome Claude Skills**: `github.com/travisvn/awesome-claude-skills`
   - Curated community list
   - Quality checked

**MCP Servers:**

4. **MCP Official Servers**: `github.com/modelcontextprotocol/servers`
   - Anthropic公式のリファレンス実装
   - filesystem, git, slack, google-drive 等

5. **Awesome MCP Servers**: `github.com/punkpeye/awesome-mcp-servers`
   - コミュニティ管理のMCPサーバー一覧
   - カテゴリ別に整理されている

### Skill Quality Indicators

**High quality:**
- ✅ Clear frontmatter (name, description)
- ✅ Well-organized directory structure
- ✅ Scripts for repetitive tasks
- ✅ References for domain knowledge
- ✅ Recent updates (2024+)
- ✅ Good documentation

**Low quality:**
- ❌ Vague description ("useful tool")
- ❌ Single file with no structure
- ❌ No updates in 2+ years
- ❌ Minimal documentation
- ❌ No SKILL.md frontmatter
