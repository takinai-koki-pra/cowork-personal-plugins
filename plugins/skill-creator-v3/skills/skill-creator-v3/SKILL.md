---
name: skill-creator-v3
description: Create new skills, modify and improve existing skills, and measure skill performance with automated evaluation. Use when users want to create a skill from scratch, update or optimize an existing skill, run evals to test a skill, benchmark skill performance with variance analysis, or optimize a skill's description for better triggering accuracy. Triggers include "create a skill", "make a skill", "new skill", "update skill", "improve skill", "skill doesn't work", "skill quality", "run evals", "benchmark skill", "optimize description".
---

# Skill Creator

Create, test, and iteratively improve Claude skills. Four modes cover the full lifecycle:

| Mode | Purpose | When to use |
|------|---------|-------------|
| **Create** | Build a new skill from scratch | "I want a skill that does X" |
| **Eval** | Test a skill with automated evaluation | "Run evals on my skill" |
| **Improve** | Iteratively refine based on eval results | "Make my skill better" |
| **Optimize Description** | Tune trigger accuracy | "My skill doesn't trigger reliably" |

Figure out where the user is in this process and jump in. Be flexible — if they say "just vibe with me", skip the formal eval loop.

## Communicating with the User

Pay attention to the user's technical level. Default guidelines:
- "Evaluation" and "benchmark" are fine to use freely
- For "JSON" and "assertion", check for cues the user knows them before using without explanation
- Briefly explain terms when in doubt

---

## Skill Structure

```
skill-name/
├── SKILL.md              # Required: frontmatter + instructions
├── scripts/              # Optional: executable code (run without loading into context)
├── references/           # Optional: docs loaded on-demand into context
└── assets/               # Optional: files used in output (templates, images, fonts)
```

No other files (README.md, CHANGELOG.md, INSTALLATION_GUIDE.md, etc.).

### Frontmatter

```yaml
---
name: processing-pdfs
description: Extracts text and tables from PDF files, fills forms, merges documents. Use when working with PDF files or when the user mentions PDFs, forms, or document extraction.
---
```

**name** (required): Max 64 chars. Lowercase letters, digits, hyphens only. No consecutive hyphens, no leading/trailing hyphens.

**description** (required): Max 1024 chars. No angle brackets. This is the primary trigger mechanism — the body is only loaded AFTER triggering.

Description rules:
- **Third-person only**. "Processes Excel files" not "I can help you process Excel files"
- **Include BOTH** what the skill does AND when to use it
- **Include trigger keywords** the user would say
- **Be specific**. "Helps with documents" is useless for selection from 100+ skills
- **Be slightly pushy** to combat undertriggering. Explicitly mention scenarios where the skill should activate, even when the user doesn't name the skill directly.

### Body Rules

- Under 500 lines. Split to reference files when approaching this limit.
- Imperative form ("Extract text", not "You should extract text")
- Only add context Claude doesn't already have
- One level deep references only (SKILL.md -> reference file, never reference -> reference)
- Forward slashes in all paths (even on Windows)
- Consistent terminology (pick one term, use it everywhere)
- No time-sensitive information
- Do NOT put "When to Use" sections in the body — that belongs in the description

### Progressive Disclosure

Skills use a three-level loading system:
1. **Metadata** (name + description) — Always in context (~100 words)
2. **SKILL.md body** — In context when skill triggers (<500 lines ideal)
3. **Bundled resources** — Loaded as needed (unlimited, scripts execute without loading)

Keep SKILL.md lean. Push domain-specific details into reference files with clear pointers about when to read them. For large reference files (>300 lines), include a table of contents.

---

## Mode: Create

### Step 1: Understand Usage with Concrete Examples

Ask the user (not all at once — start with the most important):

1. What tasks should this skill handle? Get 2-3 concrete examples with expected input/output.
2. When should this skill trigger? (what user phrases/contexts)
3. What domain knowledge or procedures does Claude currently lack for these tasks?
4. Should we set up test cases? (objectively verifiable outputs benefit from tests; subjective outputs often don't)

If the current conversation already contains a workflow ("turn this into a skill"), extract answers from context first. Conclude when you have clear examples of inputs, expected behavior, and trigger phrases.

### Step 2: Plan Reusable Contents

For each concrete example from Step 1, identify:

- **Scripts**: Code that would be rewritten each time (e.g., `scripts/rotate_pdf.py`)
- **References**: Domain knowledge Claude lacks (e.g., `references/schema.md`)
- **Assets**: Files used in output (e.g., `assets/template.pptx`)

Present the plan to the user before proceeding.

### Step 3: Initialize the Skill

For new skills:

```bash
python scripts/init_skill.py <skill-name> --path <output-directory>
```

Skip if updating an existing skill.

### Step 4: Implement the Skill

#### 4a: Build Reusable Resources First

Implement scripts, references, and assets from Step 2. May require user input (brand assets, API docs, schemas, etc.).

**Script rules:**
- Test every script by running it
- Handle errors explicitly — solve problems, don't punt to Claude
- Document all constants (no magic numbers: `TIMEOUT = 47  # Why 47?`)
- Clearly state execution intent: "Run `script.py`" (execute) vs "See `script.py` for algorithm" (read)
- List required packages with install commands

**Reference file rules:**
- Files >100 lines need a table of contents at the top
- Name descriptively (`form_validation_rules.md`, not `doc2.md`)
- No duplication between SKILL.md and reference files

Delete any example/placeholder files not needed.

#### 4b: Write SKILL.md Body

See [references/patterns.md](references/patterns.md) for detailed pattern examples.

**Choose patterns based on skill type:**

| Skill type | Pattern | Key element |
|---|---|---|
| Multi-step process | Workflow + checklist | `- [ ] Step 1: ...` |
| Quality-critical | Feedback loop | Validate -> fix -> validate again |
| Branching logic | Conditional workflow | Decision tree with clear paths |
| Consistent output | Template | Strict or flexible structure |
| Style-dependent | Examples | Input/output pairs |

**Provide defaults, not options:**
```
Bad:  "Use pypdf, or pdfplumber, or PyMuPDF, or..."
Good: "Use pdfplumber for text extraction. For scanned PDFs requiring OCR, use pdf2image instead."
```

**For MCP tools, use fully qualified names:**
```
Use the BigQuery:bigquery_schema tool to retrieve table schemas.
```

See [references/writing-guide.md](references/writing-guide.md) for anti-patterns and content guidelines.

#### 4c: Degree of Freedom Check

Review each instruction:

- **High freedom** (open field): Multiple valid approaches. Give direction, trust Claude. Example: code review guidelines.
- **Medium freedom** (path with markers): Preferred pattern exists. Provide template with parameters. Example: report generation.
- **Low freedom** (narrow bridge): Fragile/error-prone operations. Exact commands, no deviation. Example: database migrations.

#### Writing Style

Explain the **why** behind requirements rather than heavy-handed MUSTs. LLMs have good theory of mind — reasoning is more effective than rigid rules. If you find yourself writing ALWAYS or NEVER in all caps, reframe and explain the reasoning instead.

Write a draft, then review with fresh eyes and improve.

### Step 5: Validate and Package

Validate:
```bash
python scripts/quick_validate.py <path/to/skill-folder>
```

Package into distributable `.skill` file:
```bash
python scripts/package_skill.py <path/to/skill-folder> [output-directory]
```

### Step 6: Quality Checklist

Before packaging, verify:

**Frontmatter:**
- [ ] Name: lowercase, hyphens, digits only, max 64 chars
- [ ] Description: third-person, specific, includes trigger contexts, max 1024 chars

**Body:**
- [ ] Under 500 lines
- [ ] Only context Claude doesn't already have
- [ ] No time-sensitive information
- [ ] Consistent terminology throughout
- [ ] References one level deep only
- [ ] Forward slashes in all paths
- [ ] Defaults provided (not menu of options)

**Scripts:**
- [ ] All scripts tested by running them
- [ ] Error handling is explicit
- [ ] No magic constants
- [ ] Required packages listed with install commands

**Resources:**
- [ ] No unnecessary files (no README.md, CHANGELOG.md, etc.)
- [ ] Reference files >100 lines have table of contents
- [ ] No duplication between SKILL.md and reference files

---

## Mode: Eval

Test a skill's quality by running eval prompts with and without the skill, then comparing results.

### Step 1: Create Test Cases

Come up with 2-3 realistic test prompts — the kind of thing a real user would actually say. Share them: "Here are a few test cases I'd like to try. Do these look right?"

Save to `evals/evals.json`:
```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's task prompt",
      "expected_output": "Description of expected result",
      "files": []
    }
  ]
}
```

See `references/schemas.md` for the full schema.

### Step 2: Run, Grade, and Review

This is a continuous sequence — do not stop partway through:

1. **Spawn all runs** — with-skill AND baseline, in parallel subagents
2. **Draft assertions** while runs progress (do not wait idle)
3. **Capture timing** from subagent notifications immediately
4. **Grade** each run using `agents/grader.md`
5. **Aggregate** into benchmark with `scripts/aggregate_benchmark.py`
6. **Analyze** patterns with `agents/analyzer.md`
7. **Launch viewer** with `eval-viewer/generate_review.py`
8. **Collect feedback** from `feedback.json`

For detailed execution steps, see [references/eval-workflow.md](references/eval-workflow.md).

---

## Mode: Improve

Iteratively refine a skill based on eval results and user feedback.

### Improvement Principles

1. **Generalize from feedback.** You're iterating on a few examples, but the skill needs to work across millions of uses. Avoid overfitting — try different metaphors or patterns rather than fiddly changes.

2. **Keep the prompt lean.** Remove things not pulling their weight. Read transcripts — if the skill makes the model waste time unproductively, cut those parts.

3. **Explain the why.** LLMs have good theory of mind. Explain reasoning rather than rigid rules. Yellow flag: excessive ALL CAPS or hyper-rigid structures.

4. **Look for repeated work.** If all test runs independently wrote similar helper scripts, bundle that script in `scripts/` instead of reinventing it each time.

### Iteration Loop

1. Apply improvements to the skill
2. Rerun all test cases into `iteration-<N+1>/`, including baseline runs
3. Launch viewer with `--previous-workspace` pointing to previous iteration
4. Wait for user review and feedback
5. Read feedback, improve again, repeat

**Stop when:**
- User says they're happy
- All feedback is empty
- Not making meaningful progress

### Blind Comparison (Advanced)

For rigorous A/B comparison between skill versions, see `agents/comparator.md` and `agents/analyzer.md`. Give two outputs to an independent agent without revealing which is which. Optional — most users won't need it.

---

## Mode: Optimize Description

The description field determines whether Claude invokes a skill. Optimize it after the skill is stable.

### Step 1: Generate Trigger Eval Queries

Create 20 eval queries (should-trigger + should-not-trigger):

```json
[
  {"query": "the user prompt", "should_trigger": true},
  {"query": "another prompt", "should_trigger": false}
]
```

**Query quality:**
- Realistic, concrete, specific — file paths, personal context, company names, backstory
- Mix of lengths, lowercase/abbreviations/typos/casual speech
- Focus on edge cases, not clear-cut examples

**Should-trigger (8-10):** Different phrasings of same intent. Cases where user doesn't name the skill but clearly needs it. Uncommon use cases.

**Should-not-trigger (8-10):** Near-misses sharing keywords but needing something different. Adjacent domains. Genuinely tricky, not obviously irrelevant.

Bad: `"Format this data"`, `"Extract text from PDF"`
Good: `"ok so my boss just sent me this xlsx file (its in my downloads, called something like 'Q4 sales final FINAL v2.xlsx') and she wants me to add a column..."`

### Step 2: Review with User

1. Read template from `assets/eval_review.html`
2. Replace placeholders: `__EVAL_DATA_PLACEHOLDER__`, `__SKILL_NAME_PLACEHOLDER__`, `__SKILL_DESCRIPTION_PLACEHOLDER__`
3. Write to temp file and open
4. User edits queries, toggles should-trigger, clicks "Export Eval Set"
5. Exported file downloads to `~/Downloads/eval_set.json`

### Step 3: Run the Optimization Loop

```bash
python -m scripts.run_loop \
  --eval-set <path-to-eval-set.json> \
  --skill-path <path-to-skill> \
  --model <model-id-powering-this-session> \
  --max-iterations 5 \
  --verbose
```

This automatically: splits eval set into 60% train / 40% test, evaluates current description (3 runs per query), calls Claude with extended thinking to propose improvements, re-evaluates, and iterates up to 5 times. Selects best description by test score (not train) to avoid overfitting.

**How skill triggering works:** Claude evaluates the description to decide whether to invoke. Simple one-step queries may not trigger a skill even with a perfect description — Claude handles those directly. Complex, multi-step, or specialized queries reliably trigger when the description matches. Design eval queries accordingly.

### Step 4: Apply the Result

Take `best_description` from the output and update the SKILL.md frontmatter. Show the user before/after and report the scores.

---

## Platform Notes

**Claude.ai**: No subagents — run test cases one at a time yourself. Skip baselines and quantitative benchmarking. Present results inline. Description optimization requires `claude` CLI (skip if unavailable).

**Cowork**: Subagents work. Use `--static <output_path>` for viewer (no browser). Feedback downloads as file. Always generate the eval viewer BEFORE evaluating outputs yourself.

---

## Reference Files

**Agents** (read when spawning the relevant subagent):
- `agents/grader.md` — Evaluate assertions against outputs
- `agents/comparator.md` — Blind A/B comparison
- `agents/analyzer.md` — Analyze benchmark patterns

**References:**
- `references/patterns.md` — 7 design patterns for skill instructions
- `references/writing-guide.md` — Anti-patterns and content guidelines
- `references/eval-workflow.md` — Detailed eval execution steps
- `references/schemas.md` — JSON schemas for evals, grading, benchmarks

**Scripts:**
- `scripts/init_skill.py` — Initialize new skill directory
- `scripts/quick_validate.py` — Validate skill structure
- `scripts/package_skill.py` — Package into distributable .skill file
- `scripts/run_eval.py` — Test description trigger accuracy
- `scripts/improve_description.py` — Generate improved descriptions
- `scripts/run_loop.py` — Automated eval + improvement loop
- `scripts/aggregate_benchmark.py` — Aggregate benchmark results
- `scripts/generate_report.py` — Generate HTML reports

**Viewer:**
- `eval-viewer/generate_review.py` — Browser-based eval review UI
- `assets/eval_review.html` — Eval set editor template
