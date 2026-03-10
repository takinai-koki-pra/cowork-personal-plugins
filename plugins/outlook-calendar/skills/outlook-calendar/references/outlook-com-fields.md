# Outlook COM AppointmentItem Fields Reference

Reference for fields available on `Outlook.AppointmentItem` via COM automation.

## Commonly Used Properties

| Property | Type | Description |
|----------|------|-------------|
| Subject | String | Meeting/appointment title |
| Start | DateTime | Start date and time |
| End | DateTime | End date and time |
| Duration | Integer | Duration in minutes |
| Location | String | Location text |
| Body | String | Full body text (plain text) |
| HTMLBody | String | Body as HTML |
| Organizer | String | Organizer display name |
| Recipients | Recipients | Collection of attendees |
| Categories | String | Comma-separated category names |
| IsRecurring | Boolean | Whether the item recurs |
| Sensitivity | Integer | 0=Normal, 1=Personal, 2=Private, 3=Confidential |
| BusyStatus | Integer | 0=Free, 1=Tentative, 2=Busy, 3=OutOfOffice, 4=WorkingElsewhere |
| AllDayEvent | Boolean | Whether this is an all-day event |
| ReminderSet | Boolean | Whether a reminder is configured |
| Importance | Integer | 0=Low, 1=Normal, 2=High |
| RequiredAttendees | String | Semicolon-separated required attendees |
| OptionalAttendees | String | Semicolon-separated optional attendees |
| ResponseStatus | Integer | 0=None, 1=Organized, 2=Tentative, 3=Accepted, 4=Declined |
| MeetingStatus | Integer | 0=NonMeeting, 1=Meeting, 3=Received, 5=Canceled, 7=ReceivedAndCanceled |
| EntryID | String | Unique identifier for the item |
| GlobalAppointmentID | String | Global unique identifier |

## Folder Constants

| Constant | Value | Description |
|----------|-------|-------------|
| olFolderCalendar | 9 | Default calendar folder |
| olFolderInbox | 6 | Default inbox |
| olFolderContacts | 10 | Default contacts |

## Restrict Filter Syntax

Outlook Items.Restrict uses a specific filter syntax:

```
"[Start] >= '2026-02-25' AND [Start] < '2026-02-26'"
```

- Date values must be quoted strings
- Use `>=`, `<=`, `>`, `<`, `=` operators
- Combine with `AND`, `OR`
- Field names in square brackets

## Important Notes

- Always set `Items.IncludeRecurrences = True` before calling `Restrict` or `Sort`
  to ensure recurring appointment instances are expanded.
- Always call `Items.Sort("[Start]")` before setting `IncludeRecurrences`.
- COM DateTime objects need conversion to Python datetime for reliable formatting.
- Recipients collection is 1-indexed (starts at 1, not 0).
