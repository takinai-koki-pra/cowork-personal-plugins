# Skill Design Patterns

## Contents
- Sequential workflow with checklist
- Conditional workflow
- Feedback loop
- Template pattern
- Examples pattern (input/output)
- Progressive disclosure
- Verifiable intermediate outputs

## Sequential Workflow with Checklist

For multi-step processes. The checklist helps Claude and users track progress.

````markdown
## PDF Form Filling Workflow

Copy this checklist and check off items as you complete them:

```
Task Progress:
- [ ] Step 1: Analyze the form (run analyze_form.py)
- [ ] Step 2: Create field mapping (edit fields.json)
- [ ] Step 3: Validate mapping (run validate_fields.py)
- [ ] Step 4: Fill the form (run fill_form.py)
- [ ] Step 5: Verify output (run verify_output.py)
```

**Step 1: Analyze the form**

Run: `python scripts/analyze_form.py input.pdf`

This extracts form fields and their locations, saving to `fields.json`.

**Step 2: Create field mapping**

Edit `fields.json` to add values for each field.

[... remaining steps ...]
````

## Conditional Workflow

For tasks with branching logic. Guide Claude through decision points.

```markdown
## Document Modification

1. Determine the modification type:

   **Creating new content?** -> Follow "Creation workflow" below
   **Editing existing content?** -> Follow "Editing workflow" below

2. Creation workflow:
   - Use docx-js library
   - Build document from scratch
   - Export to .docx format

3. Editing workflow:
   - Unpack existing document
   - Modify XML directly
   - Validate after each change
   - Repack when complete
```

If workflows become large, push them into separate reference files and tell Claude to read the appropriate file based on the task.

## Feedback Loop

For quality-critical tasks. Run validator -> fix errors -> repeat.

```markdown
## Document Editing

1. Make edits to `word/document.xml`
2. **Validate immediately**: `python scripts/validate.py unpacked_dir/`
3. If validation fails:
   - Review the error message carefully
   - Fix the issues
   - Run validation again
4. **Only proceed when validation passes**
5. Rebuild: `python scripts/pack.py unpacked_dir/ output.docx`
```

Works for non-code skills too:
```markdown
## Content Review

1. Draft content following STYLE_GUIDE.md
2. Review against checklist:
   - Terminology consistency
   - Examples follow standard format
   - All required sections present
3. If issues found -> revise -> review again
4. Only proceed when all requirements met
```

## Template Pattern

Match strictness to requirements.

**Strict** (API responses, data formats):

````markdown
## Report Structure

ALWAYS use this exact template:

```markdown
# [Analysis Title]

## Executive summary
[One-paragraph overview]

## Key findings
- Finding 1 with supporting data
- Finding 2 with supporting data

## Recommendations
1. Specific actionable recommendation
2. Specific actionable recommendation
```
````

**Flexible** (when adaptation is useful):

````markdown
## Report Structure

Sensible default format — adapt as needed:

```markdown
# [Analysis Title]

## Executive summary
[Overview]

## Key findings
[Adapt sections based on what you discover]

## Recommendations
[Tailor to the specific context]
```
````

## Examples Pattern (Input/Output)

For output style and quality. Examples communicate style more clearly than descriptions.

````markdown
## Commit Message Format

Generate commit messages following these examples:

**Example 1:**
Input: Added user authentication with JWT tokens
Output:
```
feat(auth): implement JWT-based authentication

Add login endpoint and token validation middleware
```

**Example 2:**
Input: Fixed bug where dates displayed incorrectly in reports
Output:
```
fix(reports): correct date formatting in timezone conversion

Use UTC timestamps consistently across report generation
```

Follow this style: type(scope): brief description, then detailed explanation.
````

## Progressive Disclosure

Keep SKILL.md lean. Link to reference files for depth.

**Pattern 1: High-level guide with references**

```markdown
# PDF Processing

## Quick start
Extract text with pdfplumber:
[concise code example]

## Advanced features
- **Form filling**: See [FORMS.md](FORMS.md) for complete guide
- **API reference**: See [REFERENCE.md](REFERENCE.md) for all methods
```

**Pattern 2: Domain-specific organization**

```
bigquery-skill/
├── SKILL.md (overview and navigation)
└── references/
    ├── finance.md (revenue, billing metrics)
    ├── sales.md (opportunities, pipeline)
    └── product.md (API usage, features)
```

SKILL.md points to the right file; Claude reads only what's relevant.

**Pattern 3: Variant-specific organization**

```
cloud-deploy/
├── SKILL.md (workflow + provider selection)
└── references/
    ├── aws.md
    ├── gcp.md
    └── azure.md
```

User picks AWS -> Claude reads only aws.md.

## Verifiable Intermediate Outputs

For complex, open-ended tasks. Create a plan file, validate it, then execute.

```markdown
## Batch Update Workflow

1. Analyze input: `python scripts/analyze.py input.pdf`
2. Create plan: Generate `changes.json` with proposed updates
3. **Validate plan**: `python scripts/validate_plan.py changes.json`
4. If validation fails -> fix plan -> validate again
5. Execute plan: `python scripts/apply_changes.py changes.json input.pdf output.pdf`
6. Verify output: `python scripts/verify.py output.pdf`
```

Make validation scripts verbose with specific error messages:
`"Field 'signature_date' not found. Available fields: customer_name, order_total, signature_date_signed"`

Use when: batch operations, destructive changes, complex validation rules, high-stakes operations.
