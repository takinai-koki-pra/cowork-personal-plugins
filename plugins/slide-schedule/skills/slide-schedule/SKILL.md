---
name: slide-schedule
description: Generates a branded PowerPoint schedule slide (Gantt chart) from YAML configuration. Converts conversational schedule descriptions into a YAML config, then runs a Python script to produce the PPTX. Supports single-month and multi-month periods, multiple sections with activities and colored bars. Use when the user says "スケジュールスライド", "ガントチャート", "schedule slide", "スケジュールを作って", "PPTXスケジュール", "スケジュール表", "工程表", or wants to create/update a project schedule PowerPoint.
---

## Workflow

### Step 1: Gather Schedule Details

Detect the user's input type and adapt:

**A. Screenshot / Image** (most common — user pastes a photo of a draft schedule, WBS, Excel, or whiteboard)
- Read the image with Vision
- Extract sections, activities, date ranges, and any visible milestones
- Generate a YAML draft and show it to the user for confirmation
- Ask only about missing information (title, key message, holidays)

**B. Document / Meeting minutes** (user provides a file path or pastes text from a proposal, minutes, or project plan)
- Read the document and extract schedule-relevant information
- Infer sections, activities, and rough date ranges from context
- Generate a YAML draft and confirm with the user

**C. Conversational text** (user describes the schedule in free-form text or bullet points, e.g., "4月: 要件整理、5月: 開発、6月: テスト")
- Structure the information into sections and activities
- Ask for missing details: exact date ranges, key message, holidays
- Generate YAML once enough information is gathered

**D. Existing YAML edit** (user has a previous YAML file and wants modifications)
- Read the existing YAML
- Apply the requested changes (extend period, add activities, adjust dates, etc.)
- Show the diff and confirm before regenerating

In all cases, the required information is:
- Time period (start/end dates)
- Sections and activities with date ranges
- Title and key message
- Holidays to mark (optional)

### Step 2: Generate YAML Config

Convert the schedule details into YAML. See [references/yaml-schema.md](references/yaml-schema.md) for the full format and examples.

Write the YAML to a temp file (e.g., `C:/temp/schedule_config.yaml`).

### Step 3: Generate PPTX

Run the generation script:

```bash
PYTHONUTF8=1 python "<skill-dir>/scripts/generate_schedule.py" \
  <config.yaml> \
  -o <output.pptx> \
  -t "<skill-dir>/assets/template.pptx"
```

Replace `<skill-dir>` with the absolute path to this skill's directory.

Required packages: `python-pptx`, `pyyaml`, `lxml` (bundled with python-pptx).

### Step 4: Visual Review

Export the slide to PNG via PowerPoint COM for visual review:

```python
import comtypes.client
ppt = comtypes.client.CreateObject("Powerpoint.Application")
ppt.Visible = 1
prs = ppt.Presentations.Open("<absolute-path-to-output.pptx>")
prs.Slides(1).Export("C:/temp/schedule_preview.png", "PNG", 1920, 1080)
prs.Close()
ppt.Quit()
```

Read the PNG with the Read tool to visually check the output.

### Step 5: Iterate

If the user wants changes:
- Edit the YAML config
- Re-run the generation script
- Re-export and review

Common adjustments:
- Adjust bar date ranges
- Add/remove activities or sections
- Change the key message
- Extend/shorten the time period
- Add/remove holidays

## Template Management

The template (`assets/template.pptx`) is a blank slide preserving the slide master (branding, theme colors, copyright). To create a template from a different branded PPTX:

```bash
PYTHONUTF8=1 python "<skill-dir>/scripts/create_template.py" \
  <source.pptx> \
  <output_template.pptx>
```

## Layout Constraints

- Activities per section: no hard limit, but ~4–6 per section looks best
- Total activity rows: up to ~15 rows fit comfortably on one slide
- Period length: 1 month to 3–4 months recommended (longer periods work but columns get narrow)

## Key Design Decisions

- **Week columns**: All weeks have equal width regardless of the number of business days they contain. Week labels are "1W", "2W", etc., resetting per month. Bars are proportionally positioned within each week.
- **Month-spanning weeks**: Weeks are month-scoped (split at month boundaries). Partial weeks with ≤2 business days are merged into the adjacent week within the same month.
- **Bar color**: Uses the theme's `accent2` — automatically matches the template's brand color.
- **Z-order**: Gantt bars render on top of grid lines, not behind them. Text labels are on top of everything.
- **Grid lines**: Gray (#7F7F7F) at week boundaries, thicker lines at month boundaries.
- **Holidays**: Optional `holidays` field in YAML places semi-transparent overlays with vertical labels (e.g., "GW") on the chart.
- **Key message**: Always 18pt. If the text is too long for one line, it wraps automatically.
- **Title**: 24pt, theme accent1 color (not bold, not italic).
- **Font**: Meiryo UI throughout (matching the pragmateches template).
- **Business days only**: Mon–Fri; weekends are skipped. Holidays are visual markers only (they don't remove columns).
- **Auto-scaling**: When rows exceed available height, row spacing and bar size scale down while keeping font at 12pt minimum.
