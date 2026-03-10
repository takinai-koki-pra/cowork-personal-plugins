"""
Outlook Calendar Extractor via COM Automation.

Connects to Microsoft Outlook on Windows using win32com,
retrieves calendar items for a specified date range,
and outputs structured JSON to stdout.

Usage:
    python outlook_calendar.py --start 2026-02-25 --end 2026-02-25 --mode appointments
    python outlook_calendar.py --start 2026-02-25 --end 2026-02-27 --mode free-slots --min-duration 60
    python outlook_calendar.py --start 2026-02-25 --end 2026-02-28 --mode metadata
"""

import argparse
import io
import json
import sys
from datetime import datetime, timedelta

# Force UTF-8 output on Windows to avoid cp932 encoding errors
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


def parse_args():
    parser = argparse.ArgumentParser(description="Extract Outlook calendar data via COM.")
    today = datetime.now().strftime("%Y-%m-%d")
    parser.add_argument("--start", default=today, help="Start date (YYYY-MM-DD). Default: today.")
    parser.add_argument("--end", default=None, help="End date (YYYY-MM-DD). Default: same as start.")
    parser.add_argument(
        "--mode",
        choices=["appointments", "free-slots", "metadata"],
        default="appointments",
        help="Extraction mode. Default: appointments.",
    )
    parser.add_argument("--business-start", default="09:00", help="Business hours start (HH:MM). Default: 09:00.")
    parser.add_argument("--business-end", default="18:00", help="Business hours end (HH:MM). Default: 18:00.")
    parser.add_argument(
        "--min-duration", type=int, default=30, help="Minimum free slot duration in minutes. Default: 30."
    )
    parser.add_argument(
        "--shared-emails", nargs="+", default=None,
        help="Email addresses or display names of other people whose calendars to include. "
             "Used with free-slots mode to find mutually available times.",
    )
    parser.add_argument(
        "--category", default=None,
        help="Filter by category name (partial match, case-insensitive). E.g., 'Client', '1:Client'.",
    )
    parser.add_argument(
        "--color", default=None,
        help="Filter by category color name (case-insensitive). E.g., 'Red', 'Blue', 'Green'.",
    )
    args = parser.parse_args()
    if args.end is None:
        args.end = args.start
    return args


def validate_date(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return None


def error_response(error_type, message):
    return {"status": "error", "error_type": error_type, "message": message}


def connect_outlook():
    try:
        import win32com.client
    except ImportError:
        print(json.dumps(error_response("PYWIN32_NOT_INSTALLED", "pywin32 is not installed. Run: pip install pywin32")))
        sys.exit(1)

    try:
        outlook = win32com.client.Dispatch("Outlook.Application")
        namespace = outlook.GetNamespace("MAPI")
        return namespace
    except Exception as e:
        print(
            json.dumps(
                error_response(
                    "COM_CONNECTION_FAILED",
                    f"Could not connect to Outlook. Ensure Outlook is installed and configured. Detail: {e}",
                )
            )
        )
        sys.exit(1)


# OlCategoryColor enum → human-readable color name
_OL_CATEGORY_COLORS = {
    0: "None",
    1: "Red",
    2: "Orange",
    3: "Peach",
    4: "Yellow",
    5: "Green",
    6: "Teal",
    7: "Olive",
    8: "Blue",
    9: "Purple",
    10: "Maroon",
    11: "Steel",
    12: "DarkSteel",
    13: "Gray",
    14: "DarkGray",
    15: "Black",
    16: "DarkRed",
    17: "DarkOrange",
    18: "DarkPeach",
    19: "DarkYellow",
    20: "DarkGreen",
    21: "DarkTeal",
    22: "DarkOlive",
    23: "DarkBlue",
    24: "DarkPurple",
    25: "DarkMaroon",
}


def get_category_color_map(namespace):
    """Build a dict mapping category name → color name from Outlook's master list."""
    color_map = {}
    try:
        categories = namespace.Categories
        for i in range(1, categories.Count + 1):
            cat = categories.Item(i)
            name = cat.Name
            color_idx = cat.Color
            color_map[name] = _OL_CATEGORY_COLORS.get(color_idx, f"Unknown({color_idx})")
    except Exception:
        pass
    return color_map


def get_calendar_items(namespace, start_date, end_date):
    """Retrieve calendar items within the date range using Restrict."""
    try:
        # 9 = olFolderCalendar
        calendar_folder = namespace.GetDefaultFolder(9)
    except Exception as e:
        print(
            json.dumps(
                error_response("ACCESS_DENIED", f"Could not access the Calendar folder. Detail: {e}")
            )
        )
        sys.exit(1)

    items = calendar_folder.Items
    items.Sort("[Start]")
    items.IncludeRecurrences = True

    # Build Restrict filter — end_date is inclusive so add 1 day
    filter_end = (end_date + timedelta(days=1)).strftime("%Y-%m-%d")
    restriction = (
        f"[Start] >= '{start_date.strftime('%Y-%m-%d')}' "
        f"AND [Start] < '{filter_end}'"
    )
    restricted = items.Restrict(restriction)

    # Compute the strict upper bound for Python-side filtering
    # (COM Restrict with IncludeRecurrences can leak items from adjacent days)
    strict_end = (end_date + timedelta(days=1)).replace(hour=0, minute=0, second=0)

    results = []
    item = restricted.GetFirst()
    while item is not None:
        try:
            entry = extract_item(item)
            if entry:
                entry_start = datetime.fromisoformat(entry["start"])
                # Strict Python-side date filter
                if start_date <= entry_start < strict_end:
                    results.append(entry)
        except Exception:
            pass  # Skip items that cannot be read
        item = restricted.GetNext()

    return results


def get_shared_calendar_items(namespace, identifier, start_date, end_date):
    """Retrieve calendar items from another person's shared calendar.

    Args:
        namespace: MAPI namespace
        identifier: Email address or display name to resolve
        start_date: Start date for filtering
        end_date: End date for filtering

    Returns:
        tuple: (resolved_name, resolved_email, items_list) or (None, None, error_str)
    """
    recipient = namespace.CreateRecipient(identifier)
    recipient.Resolve()

    if not recipient.Resolved:
        return None, None, f"Could not resolve '{identifier}' in the address book."

    resolved_name = recipient.Name or identifier
    resolved_email = ""
    try:
        addr_entry = recipient.AddressEntry
        if addr_entry.Type == "EX":
            ex_user = addr_entry.GetExchangeUser()
            if ex_user and ex_user.PrimarySmtpAddress:
                resolved_email = ex_user.PrimarySmtpAddress
        if not resolved_email:
            raw = addr_entry.Address or ""
            resolved_email = raw if "@" in raw else resolved_name
    except Exception:
        resolved_email = identifier

    try:
        # olFolderCalendar = 9
        shared_cal = namespace.GetSharedDefaultFolder(recipient, 9)
    except Exception as e:
        return resolved_name, resolved_email, f"Cannot access calendar for '{resolved_name}': {e}"

    items = shared_cal.Items
    items.Sort("[Start]")
    items.IncludeRecurrences = True

    filter_end = (end_date + timedelta(days=1)).strftime("%Y-%m-%d")
    restriction = (
        f"[Start] >= '{start_date.strftime('%Y-%m-%d')}' "
        f"AND [Start] < '{filter_end}'"
    )
    restricted = items.Restrict(restriction)

    strict_end = (end_date + timedelta(days=1)).replace(hour=0, minute=0, second=0)

    results = []
    item = restricted.GetFirst()
    while item is not None:
        try:
            # For shared calendars, we only need busy status and time range
            start = getattr(item, "Start", None)
            end = getattr(item, "End", None)
            if start is not None and end is not None:
                start_dt = datetime(start.year, start.month, start.day, start.hour, start.minute, start.second)
                end_dt = datetime(end.year, end.month, end.day, end.hour, end.minute, end.second)
                if start_date <= start_dt < strict_end:
                    busy_map = {0: "Free", 1: "Tentative", 2: "Busy", 3: "OutOfOffice", 4: "WorkingElsewhere"}
                    busy_status = busy_map.get(getattr(item, "BusyStatus", 2), "Busy")
                    # Subject may be hidden for private items
                    subject = getattr(item, "Subject", "") or "(private)"
                    results.append({
                        "subject": subject,
                        "start": start_dt.isoformat(),
                        "end": end_dt.isoformat(),
                        "busy_status": busy_status,
                    })
        except Exception:
            pass
        item = restricted.GetNext()

    return resolved_name, resolved_email, results


def _resolve_smtp_address(recipient):
    """Resolve a Recipient object to an SMTP email address.

    Tries multiple strategies:
    1. ExchangeUser.PrimarySmtpAddress (for internal Exchange users)
    2. ExchangeDistributionList.PrimarySmtpAddress (for distribution lists)
    3. AddressEntry.Address if it looks like an email
    4. Falls back to Name as last resort
    """
    try:
        addr_entry = recipient.AddressEntry
        if addr_entry.Type == "EX":
            # Try to get SMTP via ExchangeUser
            try:
                ex_user = addr_entry.GetExchangeUser()
                if ex_user and ex_user.PrimarySmtpAddress:
                    return ex_user.PrimarySmtpAddress
            except Exception:
                pass
            # Try distribution list
            try:
                ex_dl = addr_entry.GetExchangeDistributionList()
                if ex_dl and ex_dl.PrimarySmtpAddress:
                    return ex_dl.PrimarySmtpAddress
            except Exception:
                pass
            # Try PR_SMTP_ADDRESS property (0x39FE001F)
            try:
                smtp = addr_entry.PropertyAccessor.GetProperty(
                    "http://schemas.microsoft.com/mapi/proptag/0x39FE001F"
                )
                if smtp:
                    return smtp
            except Exception:
                pass
        # Non-EX type or fallback: use Address if it looks like email
        raw_addr = addr_entry.Address or ""
        if "@" in raw_addr:
            return raw_addr
        # Last resort: display name
        return recipient.Name or ""
    except Exception:
        return recipient.Name or recipient.Address or ""


def extract_item(item):
    """Extract fields from a single Outlook AppointmentItem."""
    try:
        subject = getattr(item, "Subject", "") or ""
        start = getattr(item, "Start", None)
        end = getattr(item, "End", None)
        if start is None or end is None:
            return None

        start_dt = datetime(start.year, start.month, start.day, start.hour, start.minute, start.second)
        end_dt = datetime(end.year, end.month, end.day, end.hour, end.minute, end.second)
        duration = getattr(item, "Duration", 0) or 0

        location = getattr(item, "Location", "") or ""
        organizer = getattr(item, "Organizer", "") or ""

        # Extract attendees — resolve SMTP addresses from Exchange DNs
        attendees = []
        try:
            recipients = item.Recipients
            for i in range(1, recipients.Count + 1):
                recip = recipients.Item(i)
                addr = _resolve_smtp_address(recip)
                if addr:
                    attendees.append(addr)
        except Exception:
            pass

        # Extract categories
        categories_str = getattr(item, "Categories", "") or ""
        categories = [c.strip() for c in categories_str.split(",") if c.strip()] if categories_str else []

        is_recurring = getattr(item, "IsRecurring", False)

        body = getattr(item, "Body", "") or ""
        body_preview = body[:200] if body else ""

        # Sensitivity: 0=Normal, 1=Personal, 2=Private, 3=Confidential
        sensitivity_map = {0: "Normal", 1: "Personal", 2: "Private", 3: "Confidential"}
        sensitivity = sensitivity_map.get(getattr(item, "Sensitivity", 0), "Normal")

        # BusyStatus: 0=Free, 1=Tentative, 2=Busy, 3=OutOfOffice, 4=WorkingElsewhere
        busy_map = {0: "Free", 1: "Tentative", 2: "Busy", 3: "OutOfOffice", 4: "WorkingElsewhere"}
        busy_status = busy_map.get(getattr(item, "BusyStatus", 2), "Busy")

        return {
            "subject": subject,
            "start": start_dt.isoformat(),
            "end": end_dt.isoformat(),
            "duration_minutes": duration,
            "location": location,
            "organizer": organizer,
            "attendees": attendees,
            "categories": categories,
            "is_recurring": bool(is_recurring),
            "body_preview": body_preview,
            "sensitivity": sensitivity,
            "busy_status": busy_status,
        }
    except Exception:
        return None


def mode_appointments(items, start_date, end_date):
    return {
        "status": "ok",
        "mode": "appointments",
        "range": {"start": start_date.strftime("%Y-%m-%d"), "end": end_date.strftime("%Y-%m-%d")},
        "count": len(items),
        "appointments": items,
    }


def mode_free_slots(items, start_date, end_date, business_start, business_end, min_duration,
                    shared_items_map=None):
    """Find free time slots.

    Args:
        items: My calendar items
        shared_items_map: dict of {name: items_list} for shared calendars (optional)
    """
    bh_start_h, bh_start_m = map(int, business_start.split(":"))
    bh_end_h, bh_end_m = map(int, business_end.split(":"))

    # Collect all blocking items from my calendar + shared calendars
    blocking = [
        it for it in items if it["busy_status"] in ("Busy", "Tentative", "OutOfOffice")
    ]
    if shared_items_map:
        for _name, shared_items in shared_items_map.items():
            blocking.extend(
                it for it in shared_items if it["busy_status"] in ("Busy", "Tentative", "OutOfOffice")
            )

    slots = []
    current_date = start_date
    while current_date <= end_date:
        # Skip weekends (5=Saturday, 6=Sunday)
        if current_date.weekday() >= 5:
            current_date += timedelta(days=1)
            continue

        day_start = current_date.replace(hour=bh_start_h, minute=bh_start_m, second=0)
        day_end = current_date.replace(hour=bh_end_h, minute=bh_end_m, second=0)
        date_str = current_date.strftime("%Y-%m-%d")

        # Get busy blocks for this day, sorted by start
        day_busy = []
        for it in blocking:
            it_start = datetime.fromisoformat(it["start"])
            it_end = datetime.fromisoformat(it["end"])
            # Clip to business hours
            block_start = max(it_start, day_start)
            block_end = min(it_end, day_end)
            if block_start < block_end:
                day_busy.append((block_start, block_end))

        day_busy.sort(key=lambda x: x[0])

        # Merge overlapping blocks
        merged = []
        for bs, be in day_busy:
            if merged and bs <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], be))
            else:
                merged.append((bs, be))

        # Find gaps
        cursor = day_start
        for bs, be in merged:
            if cursor < bs:
                gap_minutes = (bs - cursor).total_seconds() / 60
                if gap_minutes >= min_duration:
                    slots.append(
                        {
                            "date": date_str,
                            "start": cursor.isoformat(),
                            "end": bs.isoformat(),
                            "duration_minutes": int(gap_minutes),
                        }
                    )
            cursor = max(cursor, be)

        if cursor < day_end:
            gap_minutes = (day_end - cursor).total_seconds() / 60
            if gap_minutes >= min_duration:
                slots.append(
                    {
                        "date": date_str,
                        "start": cursor.isoformat(),
                        "end": day_end.isoformat(),
                        "duration_minutes": int(gap_minutes),
                    }
                )

        current_date += timedelta(days=1)

    return {
        "status": "ok",
        "mode": "free-slots",
        "range": {"start": start_date.strftime("%Y-%m-%d"), "end": end_date.strftime("%Y-%m-%d")},
        "business_hours": {"start": business_start, "end": business_end},
        "min_duration_minutes": min_duration,
        "slots": slots,
    }


def mode_metadata(items, start_date, end_date):
    categories_summary = {}
    attendees_summary = {}

    for it in items:
        for cat in it.get("categories", []):
            categories_summary[cat] = categories_summary.get(cat, 0) + 1
        for att in it.get("attendees", []):
            attendees_summary[att] = attendees_summary.get(att, 0) + 1

    # Slim down appointment entries for metadata mode
    slim_items = []
    for it in items:
        slim_items.append(
            {
                "subject": it["subject"],
                "start": it["start"],
                "end": it["end"],
                "categories": it["categories"],
                "attendees": it["attendees"],
                "organizer": it["organizer"],
            }
        )

    return {
        "status": "ok",
        "mode": "metadata",
        "range": {"start": start_date.strftime("%Y-%m-%d"), "end": end_date.strftime("%Y-%m-%d")},
        "categories_summary": categories_summary,
        "attendees_summary": attendees_summary,
        "appointments": slim_items,
    }


def _build_filter_info(args):
    """Build a filter info dict from active filter arguments."""
    f = {}
    if args.category:
        f["category"] = args.category
    if args.color:
        f["color"] = args.color
    return f if f else None


def main():
    args = parse_args()

    start_date = validate_date(args.start)
    if start_date is None:
        print(json.dumps(error_response("INVALID_DATE_FORMAT", f"Invalid start date: {args.start}. Use YYYY-MM-DD.")))
        sys.exit(1)

    end_date = validate_date(args.end)
    if end_date is None:
        print(json.dumps(error_response("INVALID_DATE_FORMAT", f"Invalid end date: {args.end}. Use YYYY-MM-DD.")))
        sys.exit(1)

    if end_date < start_date:
        print(json.dumps(error_response("INVALID_DATE_FORMAT", "End date must be on or after start date.")))
        sys.exit(1)

    namespace = connect_outlook()
    category_colors = get_category_color_map(namespace)
    items = get_calendar_items(namespace, start_date, end_date)

    # Enrich items with category color info
    for it in items:
        it["category_colors"] = {
            cat: category_colors.get(cat, "None") for cat in it.get("categories", [])
        }

    # Apply category name filter if specified
    if args.category:
        filter_lower = args.category.lower()
        items = [
            it for it in items
            if any(filter_lower in cat.lower() for cat in it.get("categories", []))
        ]

    # Apply color filter if specified
    if args.color:
        color_lower = args.color.lower()
        items = [
            it for it in items
            if any(color_lower in c.lower() for c in it.get("category_colors", {}).values())
        ]

    # Fetch shared calendars if requested
    shared_items_map = {}
    shared_info = []
    if args.shared_emails:
        for identifier in args.shared_emails:
            name, email, result_or_error = get_shared_calendar_items(
                namespace, identifier, start_date, end_date
            )
            if isinstance(result_or_error, str):
                # Error string
                shared_info.append({"identifier": identifier, "status": "error", "message": result_or_error})
            else:
                shared_items_map[name] = result_or_error
                shared_info.append({
                    "identifier": identifier,
                    "resolved_name": name,
                    "resolved_email": email,
                    "status": "ok",
                    "items_count": len(result_or_error),
                })

    if not items and args.mode == "appointments":
        result = {
            "status": "ok",
            "mode": "appointments",
            "range": {"start": args.start, "end": args.end},
            "count": 0,
            "appointments": [],
            "category_master": category_colors,
            "note": "No appointments found in the specified date range.",
        }
        result["filter"] = _build_filter_info(args)
    elif args.mode == "appointments":
        result = mode_appointments(items, start_date, end_date)
        result["category_master"] = category_colors
        result["filter"] = _build_filter_info(args)
    elif args.mode == "free-slots":
        result = mode_free_slots(
            items, start_date, end_date, args.business_start, args.business_end, args.min_duration,
            shared_items_map=shared_items_map if shared_items_map else None,
        )
        if shared_info:
            result["shared_calendars"] = shared_info
    elif args.mode == "metadata":
        result = mode_metadata(items, start_date, end_date)
        result["category_master"] = category_colors

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
