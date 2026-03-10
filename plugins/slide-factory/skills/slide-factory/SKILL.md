---
name: slide-factory
description: >-
  Creates complete PPTX-generating skills from reference PowerPoint slides.
  Analyzes a reference PPTX structurally (python-pptx) and visually
  (PowerPoint COM + Vision), classifies elements as template vs. configurable,
  then generates a standalone slide-{type} skill with YAML schema, Python
  generator script, and branded template. Use when the user says "スライドスキル作成",
  "slide skill", "スライド量産", "新しいスライドスキル", "create slide skill",
  "make a slide generator", "PPTXスキル", "スライドの型を作りたい",
  "スライドをテンプレート化", or wants to create a reusable slide generation
  workflow from an existing PowerPoint.
---

## Naming Convention

All PPTX-generating skills follow the `slide-{type}` pattern:

| Example | Type | Content |
|---------|------|---------|
| `slide-schedule` | schedule | Gantt chart / timeline |
| `slide-orgchart` | orgchart | Organization chart |
| `slide-comparison` | comparison | Before/after, A vs B table |
| `slide-kpi` | kpi | KPI dashboard / metrics |
| `slide-process` | process | Process flow diagram |
| `slide-matrix` | matrix | 2x2 matrix |
| `slide-roadmap` | roadmap | Product/project roadmap |

`{type}` is English kebab-case, describing the slide content.

## Workflow

### Step 0: Input & Setup

1. Get the reference PPTX path from `$ARGUMENTS` or ask the user
2. Determine the slide type name (ask or infer from reference content)
3. Create a working directory:

```bash
mkdir -p /c/temp/slide-factory-{type}
```

4. Confirm the final skill name will be `slide-{type}` and it will be placed at `Skills/global-pc/slide-{type}/`

### Step 1: Structural Analysis

Run the analysis script to extract shape data from the reference PPTX:

```bash
PYTHONUTF8=1 python "<skill-dir>/scripts/analyze_reference.py" \
  "<reference.pptx>" \
  -o /c/temp/slide-factory-{type}/analysis.json
```

This outputs JSON with every shape's type, EMU position/size, text, font, colors, and theme info. Read the JSON to understand the slide's structure.

### Step 2: Visual Analysis

Export the reference slide to PNG via PowerPoint COM:

```python
import comtypes.client
ppt = comtypes.client.CreateObject("Powerpoint.Application")
ppt.Visible = 1
prs = ppt.Presentations.Open("<absolute-path-to-reference.pptx>")
for i in range(1, prs.Slides.Count + 1):
    prs.Slides(i).Export(f"C:/temp/slide-factory-{type}/slide_{i}.png", "PNG", 1920, 1080)
prs.Close()
ppt.Quit()
```

Read each PNG with the Read tool. Understand:
- Overall layout pattern (grid, tree, flow, table, dashboard)
- Which elements are branded chrome (header bar, copyright, logo)
- Which elements carry variable content
- Visual hierarchy and grouping

### Step 3: Element Classification

Present a classification table to the user:

```markdown
| # | Element | Type | Position | Content | Classification |
|---|---------|------|----------|---------|----------------|
| 1 | Title | textbox | top-left | "組織図" | CONFIGURABLE |
| 2 | Logo | picture | top-right | (image) | FIXED |
| 3 | Box A | rectangle | center | "CEO\n山田" | CONFIGURABLE |
| 4 | Connector | line | vertical | — | DERIVED |
| 5 | Copyright | textbox | bottom | "© PRA" | FIXED |
```

Classifications:
- **FIXED**: Preserved in template (logos, copyright, backgrounds). Stripped from content but kept via slide master, or regenerated as constants.
- **CONFIGURABLE**: Driven by YAML config (titles, data cells, labels, values)
- **DERIVED**: Auto-calculated from config data (connectors, grid lines, spacing, positions)

Discuss with the user until the classification is agreed upon.

### Step 4: Design YAML Schema

Based on the classification, design the YAML configuration format:
- Required fields for CONFIGURABLE elements
- Sensible defaults to minimize config size
- See [references/yaml-design-guide.md](references/yaml-design-guide.md) for guidelines

Write 2 complete YAML examples:
1. Minimal (only required fields)
2. Full (all options exercised)

Get user confirmation on the schema before proceeding.

### Step 5: Generate the Skill

Create the skill directory and files:

```
Skills/global-pc/slide-{type}/
├── SKILL.md
├── scripts/
│   ├── generate_{type}.py
│   └── create_template.py
├── assets/
│   └── template.pptx
└── references/
    └── yaml-schema.md
```

#### 5a: Template

Extract the branded template:

```bash
PYTHONUTF8=1 python "<skill-dir>/scripts/create_template.py" \
  "<reference.pptx>" \
  "Skills/global-pc/slide-{type}/assets/template.pptx"
```

#### 5b: Generator Script

Write `generate_{type}.py` following the standard structure. Read [references/generator-template.md](references/generator-template.md) for the annotated template and [references/shape-primitives.md](references/shape-primitives.md) for proven shape-creation patterns.

The script must:
- Load the template PPTX, clear content shapes
- Parse the YAML config
- Create shapes using EMU values from Step 1's analysis
- Use `MSO_THEME_COLOR` for branded colors (never hardcode RGB for brand colors)
- Handle auto-scaling if content exceeds slide bounds
- Accept CLI args: `config.yaml [-o output.pptx] [-t template.pptx]`

#### 5c: YAML Schema Doc

Write `references/yaml-schema.md` with the schema from Step 4, including the 2 examples.

#### 5d: SKILL.md

Write the generated skill's SKILL.md following the 5-step workflow pattern:
1. Gather details (what data the user needs on this slide type)
2. Generate YAML config
3. Generate PPTX (command with paths)
4. Visual review (COM export to PNG)
5. Iterate

Use the `slide-schedule` skill as a reference for structure and tone:
```bash
cat "Skills/global-pc/slide-schedule/SKILL.md"
```

#### 5e: Copy create_template.py

```bash
cp "<skill-dir>/scripts/create_template.py" \
   "Skills/global-pc/slide-{type}/scripts/create_template.py"
```

### Step 6: Test

1. Create a sample YAML config based on the reference PPTX's actual content
2. Run the generator:

```bash
PYTHONUTF8=1 python "Skills/global-pc/slide-{type}/scripts/generate_{type}.py" \
  /c/temp/slide-factory-{type}/sample.yaml \
  -o /c/temp/slide-factory-{type}/test_output.pptx \
  -t "Skills/global-pc/slide-{type}/assets/template.pptx"
```

3. Export to PNG and visually compare with the reference using Vision
4. Fix discrepancies and re-test until the output closely matches the reference

### Step 7: Register & Deploy

1. Add `"slide-{type}"` to `global-pc` in `Skills/skills-config.json`
2. Run deployment:

```powershell
& Scripts/setup-skills.ps1
```

3. Report what was created:
   - Skill name and trigger phrases
   - YAML schema summary
   - File locations
   - Known limitations

## Layout Type Patterns

Different slide types need different generation algorithms:

| Layout | YAML Structure | Algorithm |
|--------|---------------|-----------|
| Grid/Table | rows × columns with cell data | Grid subdivision |
| Timeline | items with date ranges | Date-to-X mapping (see slide-schedule) |
| Hierarchy | nested parent-child tree | Recursive tree layout |
| Dashboard | sections with metric cards | Zone-based placement |
| Flow | nodes with connections | Sequential/branching layout |
| List | ordered items | Vertical stacking |

Choose the appropriate pattern based on the reference slide's visual structure.

## Reference Files

- [references/shape-primitives.md](references/shape-primitives.md) — Proven python-pptx shape-creation code patterns
- [references/generator-template.md](references/generator-template.md) — Standard generator script structure
- [references/yaml-design-guide.md](references/yaml-design-guide.md) — YAML schema design guidelines
