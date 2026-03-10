---
name: outlook-calendar
description: >-
  Extracts calendar data from Microsoft Outlook via COM automation on Windows.
  Retrieves appointments, meetings, free/busy slots, and metadata (categories,
  attendees, locations) for a specified date range and outputs structured JSON.
  Use when user says "Outlookの予定を取得して", "カレンダー情報を抽出して",
  "今日の予定を見せて", "空き時間を教えて", "extract Outlook calendar",
  or "show my schedule". Do NOT use for sending emails or managing contacts.
compatibility: Requires Windows with Microsoft Outlook installed. Python 3.10+ with pywin32 package.
allowed-tools: "Bash(python:*)"
metadata:
  author: TakinaiKoki
  version: 0.1.0
  category: workflow-automation
  tags: [outlook, calendar, com, windows]
---

# Outlook Calendar

## Purpose

Extract calendar information from Microsoft Outlook using Windows COM automation.
This skill runs a Python script that connects to Outlook, retrieves appointments
for a specified date range, and outputs structured JSON. It serves as a foundation
for higher-level skills such as pipeline updates, scheduling, and todo synchronization.

## Important

- Outlook desktop application must be running (or at least installed and configured) on the local machine.
- If `pywin32` is not installed, run `pip install pywin32` before using this skill.
- All dates use `YYYY-MM-DD` format. Times are in the local timezone of the Outlook profile.
- The script reads calendar data only. It never creates, modifies, or deletes any Outlook items.
- When Outlook displays a security prompt about programmatic access, the user must approve it.

## Instructions

### Step 1: Determine Date Range and Mode

Parse the user's request to determine:

1. **Date range** — Extract start and end dates from the request.
   - "today" → start=today, end=today
   - "this week" → start=Monday of current week, end=Friday of current week
   - "next week" → start=Monday of next week, end=Friday of next week
   - "2026-03-01 to 2026-03-07" → explicit range
   - If no range specified, default to today.

2. **Mode** — Determine which type of extraction the user needs:
   - `appointments` — Full list of appointments/meetings (default)
   - `free-slots` — Available time slots within business hours
   - `metadata` — Focused extraction of categories, attendees, and tags

### Step 2: Execute the Python COM Script

Run the extraction script located at this skill's `scripts/outlook_calendar.py`.

```bash
python ~/.claude/skills/outlook-calendar/scripts/outlook_calendar.py \
  --start YYYY-MM-DD \
  --end YYYY-MM-DD \
  --mode appointments|free-slots|metadata
```

**Optional arguments for free-slots mode:**
- `--business-start HH:MM` — Business hours start (default: 09:00)
- `--business-end HH:MM` — Business hours end (default: 18:00)
- `--min-duration MINUTES` — Minimum slot duration to report (default: 30)

The script outputs JSON to stdout. Capture the full output.

### Step 3: Parse and Structure the Output

The script returns JSON in one of three schemas depending on mode.
See `Script Output Schemas` section below for details.

If the script returns an error JSON (`"status": "error"`), proceed to Troubleshooting.

### Step 4: Present Results to User

Format the JSON output into a human-readable response appropriate to the mode:

- **appointments mode:** Present as a table or chronological list with subject, time, location, and attendees.
- **free-slots mode:** Present available slots grouped by date, showing start time, end time, and duration.
- **metadata mode:** Present as a structured summary grouped by category or attendee.

Always include the date range in the response header so the user knows what period is covered.

## Script Interface

### Command-Line Arguments

| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| `--start` | No | today | Start date (YYYY-MM-DD) |
| `--end` | No | same as start | End date (YYYY-MM-DD) |
| `--mode` | No | appointments | One of: appointments, free-slots, metadata |
| `--business-start` | No | 09:00 | Business hours start (HH:MM) |
| `--business-end` | No | 18:00 | Business hours end (HH:MM) |
| `--min-duration` | No | 30 | Minimum free slot duration in minutes |
| `--shared-emails` | No | (none) | Email addresses or display names of others to include in free-slots search |

### Script Output Schemas

**appointments mode:**
```json
{
  "status": "ok",
  "mode": "appointments",
  "range": {"start": "2026-02-25", "end": "2026-02-25"},
  "count": 3,
  "appointments": [
    {
      "subject": "Weekly Standup",
      "start": "2026-02-25T09:00:00",
      "end": "2026-02-25T09:30:00",
      "duration_minutes": 30,
      "location": "Teams Meeting",
      "organizer": "tanaka@example.com",
      "attendees": ["sato@example.com", "suzuki@example.com"],
      "categories": ["Team"],
      "is_recurring": true,
      "body_preview": "First 200 chars of body...",
      "sensitivity": "Normal",
      "busy_status": "Busy"
    }
  ]
}
```

**free-slots mode:**
```json
{
  "status": "ok",
  "mode": "free-slots",
  "range": {"start": "2026-02-25", "end": "2026-02-27"},
  "business_hours": {"start": "09:00", "end": "18:00"},
  "min_duration_minutes": 30,
  "slots": [
    {
      "date": "2026-02-25",
      "start": "2026-02-25T10:00:00",
      "end": "2026-02-25T12:00:00",
      "duration_minutes": 120
    }
  ]
}
```

**free-slots mode (with shared calendars):**

When `--shared-emails` is specified, the response includes a `shared_calendars` array:
```json
{
  "status": "ok",
  "mode": "free-slots",
  "slots": [...],
  "shared_calendars": [
    {
      "identifier": "堀内",
      "resolved_name": "Horiuchi_Kentaro",
      "resolved_email": "horiuchi.kentaro@pragmateches.com",
      "status": "ok",
      "items_count": 42
    }
  ]
}
```

Slots are computed as the intersection of all calendars (only times when everyone is free).

**metadata mode:**
```json
{
  "status": "ok",
  "mode": "metadata",
  "range": {"start": "2026-02-25", "end": "2026-02-28"},
  "categories_summary": {
    "Team": 5,
    "Client": 3,
    "1on1": 2
  },
  "attendees_summary": {
    "sato@example.com": 4,
    "suzuki@example.com": 3
  },
  "appointments": [
    {
      "subject": "Weekly Standup",
      "start": "2026-02-25T09:00:00",
      "end": "2026-02-25T09:30:00",
      "categories": ["Team"],
      "attendees": ["sato@example.com"],
      "organizer": "tanaka@example.com"
    }
  ]
}
```

**error response:**
```json
{
  "status": "error",
  "error_type": "COM_CONNECTION_FAILED",
  "message": "Could not connect to Outlook. Ensure Outlook is installed and configured."
}
```

## Examples

### Example 1: Get today's appointments

User says: "今日の予定を見せて"

Actions:
1. Determine: start=today, end=today, mode=appointments
2. Run: `python ~/.claude/skills/outlook-calendar/scripts/outlook_calendar.py --start 2026-02-25 --end 2026-02-25 --mode appointments`
3. Parse JSON output
4. Present as chronological list

Result: A formatted table of today's meetings with times, subjects, and attendees.

### Example 2: Find free slots this week

User says: "今週の空き時間を教えて（1時間以上）"

Actions:
1. Determine: start=Monday, end=Friday, mode=free-slots, min-duration=60
2. Run: `python ~/.claude/skills/outlook-calendar/scripts/outlook_calendar.py --start 2026-02-23 --end 2026-02-27 --mode free-slots --min-duration 60`
3. Parse JSON output
4. Present slots grouped by day

Result: List of available 1-hour+ slots for each day of the week.

### Example 3: Extract category and attendee metadata

User says: "来週のカテゴリ情報を抽出して"

Actions:
1. Determine: start=next Monday, end=next Friday, mode=metadata
2. Run: `python ~/.claude/skills/outlook-calendar/scripts/outlook_calendar.py --start 2026-03-02 --end 2026-03-06 --mode metadata`
3. Parse JSON output with category/attendee summaries
4. Present as structured summary

Result: Category breakdown and attendee frequency for next week's meetings.

## Troubleshooting

### Error: COM_CONNECTION_FAILED

Cause: Outlook is not installed, not configured, or the COM server is not responding.
Solution:
1. Ensure Microsoft Outlook is installed on this machine.
2. Open Outlook at least once to complete initial setup.
3. Try restarting Outlook, then retry the command.

### Error: NO_APPOINTMENTS_FOUND

Cause: No calendar items exist in the specified date range.
Solution: This is not a failure. Report to the user that the calendar is clear for the specified period.

### Error: PYWIN32_NOT_INSTALLED

Cause: The `pywin32` package is not installed in the Python environment.
Solution: Run `pip install pywin32` and retry.

### Error: ACCESS_DENIED

Cause: Outlook security settings block programmatic access.
Solution:
1. Check Outlook Trust Center settings (File > Options > Trust Center > Programmatic Access).
2. If using antivirus, it may intercept COM access — configure an exception.
3. The user may need to approve a security dialog when the script first runs.

### Error: INVALID_DATE_FORMAT

Cause: Date arguments are not in YYYY-MM-DD format.
Solution: Ensure dates are passed as YYYY-MM-DD strings.
