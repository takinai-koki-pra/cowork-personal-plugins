# Eval Workflow — Detailed Execution Steps

Step-by-step procedure for running skill evaluations. Referenced from the main SKILL.md's Eval mode.

## Workspace Layout

```
<skill-name>-workspace/
├── iteration-1/
│   ├── eval-0-descriptive-name/
│   │   ├── eval_metadata.json
│   │   ├── timing.json
│   │   ├── with_skill/
│   │   │   ├── outputs/
│   │   │   └── grading.json
│   │   └── without_skill/
│   │       ├── outputs/
│   │       └── grading.json
│   ├── eval-1-another-test/
│   ├── benchmark.json
│   └── benchmark.md
├── iteration-2/
└── evals/
    └── evals.json
```

Create directories as you go — do not scaffold everything upfront.

## Step 1: Spawn All Runs in One Turn

Launch both with-skill and baseline runs as parallel subagents in the same turn.

**With-skill subagent prompt:**
```
Execute this task:
- Skill path: <path-to-skill>
- Task: <eval prompt>
- Input files: <eval files if any, or "none">
- Save outputs to: <workspace>/iteration-<N>/eval-<ID>-<name>/with_skill/outputs/
- Outputs to save: <what the user cares about>
```

**Baseline subagent prompt** (same prompt, different config):
- **New skill**: No skill at all. Save to `without_skill/outputs/`.
- **Improving existing skill**: Snapshot the old version (`cp -r <skill> <workspace>/skill-snapshot/`), point baseline at snapshot. Save to `old_skill/outputs/`.

**Create eval_metadata.json** for each test case:
```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name-here",
  "prompt": "The user's task prompt",
  "assertions": []
}
```

Give each eval a descriptive name based on what it tests — not just "eval-0". If this iteration uses new or modified prompts, create fresh metadata files (do not assume they carry over from previous iterations).

## Step 2: Draft Assertions While Runs Progress

Do not wait idle. Use this time to:

1. Draft quantitative assertions for each test case
2. Explain assertions to the user
3. If assertions exist in `evals/evals.json`, review and explain them
4. Update `eval_metadata.json` and `evals/evals.json` with assertions

**Good assertions are:**
- Objectively verifiable
- Descriptive names (clear at a glance in the viewer)
- Discriminating (pass when skill succeeds, fail when it doesn't)

Subjective skills (writing style, design quality) are better evaluated qualitatively — do not force assertions onto things that need human judgment.

## Step 3: Capture Timing Data

When each subagent completes, the notification includes `total_tokens` and `duration_ms`. Save **immediately** to `timing.json` in the run directory:

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3
}
```

This data is only available in the notification — it is not persisted elsewhere. Capture it as each notification arrives.

## Step 4: Grade

Spawn a grader subagent (or grade inline) following `agents/grader.md`:
- Evaluate each assertion against the outputs
- Save to `grading.json` in each run directory
- Field names **must** be `text`, `passed`, `evidence` (not `name`/`met`/`details` — the viewer depends on these exact names)
- For assertions that can be checked programmatically, write and run a script rather than eyeballing it

## Step 5: Aggregate Benchmark

Run from the skill-creator directory:
```bash
python -m scripts.aggregate_benchmark <workspace>/iteration-N --skill-name <name>
```

Produces `benchmark.json` and `benchmark.md` with pass_rate, time, and tokens per configuration (mean +/- stddev and delta). Put each with_skill version before its baseline counterpart.

If generating `benchmark.json` manually, follow `references/schemas.md` exactly — the viewer reads field names literally.

## Step 6: Analyst Pass

Read benchmark data and surface hidden patterns. See `agents/analyzer.md` (the "Analyzing Benchmark Results" section). Look for:
- Assertions that always pass regardless of skill (non-discriminating)
- High-variance evals (possibly flaky)
- Time/token tradeoffs
- Outlier runs that skew aggregates

## Step 7: Launch Viewer

```bash
nohup python <skill-creator-path>/eval-viewer/generate_review.py \
  <workspace>/iteration-N \
  --skill-name "my-skill" \
  --benchmark <workspace>/iteration-N/benchmark.json \
  > /dev/null 2>&1 &
VIEWER_PID=$!
```

For iteration 2+, add: `--previous-workspace <workspace>/iteration-<N-1>`

**Headless / Cowork**: Use `--static <output_path>` to write standalone HTML instead of starting a server.

Always use `generate_review.py` — do not write custom HTML.

Tell the user: "I've opened the results in your browser. The 'Outputs' tab lets you click through each test case and leave feedback. The 'Benchmark' tab shows the quantitative comparison. Come back here when you're done."

## What the User Sees

**Outputs tab** (one test case at a time):
- **Prompt**: the task given
- **Output**: files produced, rendered inline
- **Previous Output** (iteration 2+): collapsed
- **Formal Grades** (if grading was run): assertion pass/fail
- **Feedback**: auto-saving textbox
- **Previous Feedback** (iteration 2+): prior comments

**Benchmark tab**:
- Pass rates, timing, token usage per configuration
- Per-eval breakdowns
- Analyst observations

Navigation: prev/next buttons or arrow keys. "Submit All Reviews" saves to `feedback.json`.

## Step 8: Read Feedback

When the user says they're done, read `feedback.json`:

```json
{
  "reviews": [
    {"run_id": "eval-0-with_skill", "feedback": "the chart is missing axis labels", "timestamp": "..."},
    {"run_id": "eval-1-with_skill", "feedback": "", "timestamp": "..."},
    {"run_id": "eval-2-with_skill", "feedback": "perfect, love this", "timestamp": "..."}
  ],
  "status": "complete"
}
```

Empty feedback = user thought it was fine. Focus improvements on specific complaints.

```bash
kill $VIEWER_PID 2>/dev/null
```
