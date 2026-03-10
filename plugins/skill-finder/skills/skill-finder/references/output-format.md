# Output Format - Obsidian File Template

## File Location

```
00_Inbox/
└── skill_search_{keyword}_{date}.md
```

**Naming convention:**
- `{keyword}`: Main search keyword (lowercase, underscores for spaces)
- `{date}`: YYYY-MM-DD format

**Examples:**
- `skill_search_excel_2026-02-15.md`
- `skill_search_git_automation_2026-02-15.md`

---

## Full File Template

```markdown
---
created: {YYYY-MM-DD}
tags: [スキル検索, Claude-Code, リサーチ]
search_keyword: {comma-separated keywords}
purpose: {one-line purpose}
total_hits: {number}
checked: {number}
---

# スキル検索結果：{Main Keyword}

## 調査の背景・目的

### 背景
{User's context and situation - 1-2 paragraphs}

### 目的
{What the user wants to achieve - specific goals}

### 調査の観点
- **{観点1}**: {説明}
- **{観点2}**: {説明}
- **{観点3}**: {説明}

### 求める機能
- {機能1}
- {機能2}
- {機能3}

---

## 検索条件
- **キーワード**: {main keywords}
- **関連キーワード**: {related keywords}
- **期間**: {all / last 3 months / last 6 months}
- **ヒット数**: {total}件
- **詳細確認**: {checked}件

---

## 詳細分析

### 1. {Skill Name} {Match Stars} {Match Level}

#### 基本情報
- **リポジトリ**: {github-url}
- **スター数**: {stars}k / {stars}
- **最終更新**: {YYYY-MM-DD}
- **種別**: Anthropic公式 / コミュニティ
- **フォーク数**: {forks}

#### ディレクトリ構成
\`\`\`
{skill-name}/
├── SKILL.md                    ({size}KB, 約{tokens}トークン)
│   └── [Brief description of what's in SKILL.md]
├── scripts/                    ({count} files)
│   ├── {script1}.py           ({purpose})
│   ├── {script2}.py           ({purpose})
│   └── {script3}.sh           ({purpose})
├── references/                 ({count} files)
│   ├── {doc1}.md              ({purpose})
│   ├── {doc2}.md              ({purpose})
│   └── {doc3}.md              ({purpose})
└── assets/                     ({count} files)
    ├── {asset1}               ({purpose})
    └── {asset2}               ({purpose})
\`\`\`

**構成の特徴:**
- {Notable organization aspect 1}
- {Notable organization aspect 2}

#### 目的マッチ度：{★★★ / ★★☆ / ★☆☆}

**{Match Level Explanation}**
- {Reason 1 - why this match level}
- {Reason 2 - specific alignment or gaps}

**カバー範囲:**
- ✅ {Covered feature 1}
- ✅ {Covered feature 2}
- ⚠️ {Partially covered feature 3}
- ❌ {Missing feature 4}

**用途:**
- {Use case 1}
- {Use case 2}
- {Use case 3}

#### 使える判断：{そのまま使える / 要カスタマイズ / 参考のみ}

**{Usability Judgment}**

✅ **長所:**
- {Strength 1}
- {Strength 2}
- {Strength 3}

⚠️ **制限・注意点:**
- {Limitation 1}
- {Limitation 2}

**カスタマイズポイント:**
- {Customization need 1}
- {Customization need 2}

#### 実装概要

**技術スタック:**
- **言語**: {Python / JavaScript / Bash / etc.}
- **主要ライブラリ**: {library1}, {library2}, {library3}
- **依存関係**: {dependency1}, {dependency2}

**データフロー:**
1. {Step 1 - input processing}
2. {Step 2 - main processing}
3. {Step 3 - output generation}

**特徴:**
- {Feature 1 - architecture or design choice}
- {Feature 2 - unique capability}
- {Feature 3 - performance or efficiency aspect}

**コード品質:**
- {Quality aspect 1 - e.g., error handling}
- {Quality aspect 2 - e.g., modularity}
- {Quality aspect 3 - e.g., documentation}

#### 推奨度

{🌟🌟🌟 / 🌟🌟☆ / 🌟☆☆} **{Priority Level}** - {Brief rationale}

**推奨理由:**
- {Reason 1}
- {Reason 2}

**次のステップ:**
- {Action 1}
- {Action 2}

---

[Repeat above structure for each analyzed skill]

---

## 推奨アクション

### 1. {Top Skill} をクローン（最優先）

**理由:**
- {Reason 1}
- {Reason 2}

**クローン手順:**
\`\`\`bash
cd ~/.claude/skills/
git clone {repo-url} temp
cp -r temp/{skill-name} ./
rm -rf temp

# または、dev-dotfilesに保存してシンボリックリンク
cd ~/dev/dev-dotfiles/claude-skills/
git clone {repo-url} {skill-name}
cd ~/.claude/skills/
ln -s ~/dev/dev-dotfiles/claude-skills/{skill-name} {skill-name}
\`\`\`

**次の作業:**
- {Task 1 - e.g., test the skill}
- {Task 2 - e.g., customize for use case}

### 2. {Second Skill} を検討（代替案）

**いつ使うか:**
- {Scenario 1}
- {Scenario 2}

**カスタマイズ前提:**
- {Customization 1}
- {Customization 2}

### 3. 次の10件を確認（オプション）

**確認する価値がある理由:**
- {Reason 1 - e.g., specialized implementations}
- {Reason 2 - e.g., different approaches}

---

## 全候補リスト（メタデータのみ）

### 完全一致（{count}件）

1. **{skill1}** ★{stars} - {updated}
   - 用途: {brief description}
   - リポジトリ: {url}

2. **{skill2}** ★{stars} - {updated}
   - 用途: {brief description}
   - リポジトリ: {url}

### 類似スキル（{count}件）

3. **{skill3}** ★{stars} - {updated}
   - 用途: {brief description}
   - リポジトリ: {url}

### 関連技術（{count}件）

4. **{skill4}** ★{stars} - {updated}
   - 用途: {brief description}
   - リポジトリ: {url}

---

## 検索結果サマリー

### 統計
- **総ヒット数**: {total}
- **詳細確認**: {checked}
- **Anthropic公式**: {count}
- **コミュニティ**: {count}
- **平均スター数**: {avg_stars}
- **最終更新（平均）**: {avg_updated}

### カテゴリ分布
- **文書操作**: {count}件
- **自動化**: {count}件
- **データ処理**: {count}件
- **Web関連**: {count}件
- **その他**: {count}件

### 品質評価
- **高品質（そのまま使える）**: {count}件
- **中品質（要カスタマイズ）**: {count}件
- **参考のみ**: {count}件

---

## 学んだパターン

### 共通する実装パターン

**1. {Pattern Name}**
- {Description}
- 使用例: {skill1}, {skill2}
- 適用場面: {when to use}

**2. {Pattern Name}**
- {Description}
- 使用例: {skill3}, {skill4}
- 適用場面: {when to use}

### ディレクトリ構成のベストプラクティス

- {Best practice 1 observed across skills}
- {Best practice 2 observed across skills}
- {Best practice 3 observed across skills}

### 避けるべきアンチパターン

- {Anti-pattern 1 identified}
- {Anti-pattern 2 identified}

---

## 関連リソース

### 公式リポジトリ
- [Anthropic Skills](https://github.com/anthropics/skills)
- [SkillsMP](https://github.com/mhattingpete/claude-skills-marketplace)
- [Awesome Claude Skills](https://github.com/travisvn/awesome-claude-skills)

### 関連する既存調査
- {Link to related research in Vault}

### 次の調査候補
- {Topic 1 to investigate further}
- {Topic 2 to investigate further}

---

## メタデータ

**調査日時**: {YYYY-MM-DD HH:MM}
**調査者**: Claude Code (skill-finder)
**検索エンジン**: Local + GitHub + WebSearch
**信頼性**: {High / Medium / Low}

**更新履歴:**
- {YYYY-MM-DD}: 初回調査
```

---

## Output Sections - Detailed Guidelines

### 調査の背景・目的

**Purpose:** Help future readers (including the user) understand why this search was conducted.

**Content to include:**
- User's current situation or problem
- What they're trying to achieve
- Why automation/skill is needed
- Constraints or requirements

**Why important:** Makes the file searchable and contextual for future reference.

### ディレクトリ構成

**Purpose:** Give a complete view of the skill's organization.

**Content to include:**
- Full directory tree (max 3 levels deep)
- File sizes and types
- Purpose of each major file/directory
- Notable patterns or organization

**Format:**
```
skill-name/
├── SKILL.md                    (10KB, 約2,400トークン)
│   └── Core workflow instructions
├── scripts/                    (3 files)
│   ├── main_script.py         (Primary automation logic)
│   ├── helper.py              (Utility functions)
│   └── validator.sh           (Input validation)
```

### 目的マッチ度

**Rating criteria:**

**★★★ Perfect Match:**
- Directly solves the user's problem
- Minimal to no customization needed
- Well-documented and maintained

**★★☆ Needs Customization:**
- Solves similar problem
- Requires moderate customization
- Good reference for patterns

**★☆☆ Reference Only:**
- Different domain but similar patterns
- Significant customization required
- Useful for learning approach

### 実装概要

**Purpose:** Help users understand technical implementation without reading all code.

**Content to include:**
- Programming language and version
- Key libraries and dependencies
- Data flow (step-by-step)
- Architectural decisions
- Performance considerations

### 推奨アクション

**Purpose:** Give clear next steps based on analysis.

**Content to include:**
1. **Top recommendation** - Most suitable skill with clone instructions
2. **Alternative** - Second-best option with when/why to use
3. **Further exploration** - If more options should be reviewed

**Clone instructions format:**
```bash
# Standard clone
cd ~/.claude/skills/
git clone {url} temp
cp -r temp/{skill} ./
rm -rf temp

# Or with dotfiles management
cd ~/dev/dev-dotfiles/claude-skills/
git clone {url} {skill}
cd ~/.claude/skills/
ln -s ~/dev/dev-dotfiles/claude-skills/{skill} {skill}
```

### 全候補リスト

**Purpose:** Provide quick reference of all results.

**Content to include:**
- Name, stars, last update
- One-line description
- Repository URL

**Categories:**
- Exact match
- Similar skills
- Related technology

---

## Console Output Format

**Purpose:** Quick summary for immediate decision-making.

**Template:**

```markdown
## スキル検索結果：{keyword}

🔍 全{total}件ヒット、{checked}件を詳細確認

---

## 詳細確認したスキル

### 1. {name} {★★★/★★☆/★☆☆} {Match Level}
- **マッチ度**: {one-line explanation}
- **構成**: {brief structure summary}
- **判定**: {well-organized / needs customization / reference only}
- **実装**: {language/main-libraries}

[Repeat for each analyzed skill]

---

📄 詳細はObsidianに保存しました
→ {full-path-to-obsidian-file}

---

## 推奨アクション
1. **{top-skill} をクローン** - {brief rationale}
2. {second-skill} を検討 - {when to use}
3. 次の10件を見る - {if applicable}
```

**Key principles:**
- Keep console output brief (<30 lines per skill)
- Focus on actionable information
- Always include Obsidian file path
- Provide clear next steps

---

## Token Efficiency Notes

**Metadata phase (Steps 1-5):**
- ~100 tokens per skill (name, description, stars, updated)
- Total: ~3,000 tokens for 30 results

**Detailed analysis phase (Step 6):**
- ~2,400 tokens per SKILL.md read
- ~500 tokens per directory structure
- Total: ~2,900 tokens per analyzed skill

**Output phase (Step 7):**
- Console: ~200 tokens
- Obsidian: Write only (no additional reads)

**Total for typical search:**
- 30 results metadata: ~3,000 tokens
- 3 detailed analyses: ~8,700 tokens
- Output: ~200 tokens
- **Grand total: ~12,000 tokens**

This is efficient compared to reading all 30 SKILL.md files (~72,000 tokens).
