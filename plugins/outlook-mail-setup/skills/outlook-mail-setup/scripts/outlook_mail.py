"""
Outlook Mail Manager via COM Automation.

Connects to Microsoft Outlook on Windows using win32com,
provides four modes for inbox management:
  - fetch: List inbox emails with metadata
  - draft-reply: Create a reply draft for a specific email (Save only, NEVER Send)
  - archive: Mark as read and move to archive folder
  - draft-meeting: Create a meeting invitation draft (Save + Display, NEVER Send)

SAFETY: This script NEVER calls .Send() on any item.
All drafts are saved via .Save() only.
The user must manually open Outlook and send/send invitations themselves.

Usage:
    python outlook_mail.py --mode fetch [--limit 50]
    python outlook_mail.py --mode draft-reply --entry-id <ID> --body "reply text"
    python outlook_mail.py --mode archive --entry-ids <ID1> <ID2> ...
    python outlook_mail.py --mode draft-meeting --subject "Meeting" --start "2026-03-04 13:00" --end "2026-03-04 14:00" --attendees a@example.com [--body "text"] [--online-meeting]
"""

import argparse
import io
import json
import sys
from datetime import datetime

# Force UTF-8 output on Windows to avoid cp932 encoding errors
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


def parse_args():
    parser = argparse.ArgumentParser(description="Manage Outlook inbox via COM.")
    parser.add_argument(
        "--mode",
        choices=["fetch", "draft-reply", "archive", "draft-meeting"],
        required=True,
        help="Operation mode.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Max emails to fetch (fetch mode). Default: 50.",
    )
    parser.add_argument(
        "--entry-id",
        default=None,
        help="EntryID of the target email (draft-reply mode).",
    )
    parser.add_argument(
        "--body",
        default=None,
        help="Reply body text (draft-reply mode).",
    )
    parser.add_argument(
        "--reply-all",
        action="store_true",
        default=False,
        help="Use ReplyAll instead of Reply (draft-reply mode).",
    )
    parser.add_argument(
        "--entry-ids",
        nargs="+",
        default=None,
        help="EntryIDs of emails to archive (archive mode).",
    )
    parser.add_argument(
        "--body-length",
        type=int,
        default=2000,
        help="Max characters of email body to include (fetch mode). Default: 2000.",
    )
    # draft-meeting mode arguments
    parser.add_argument(
        "--subject",
        default=None,
        help="Meeting subject (draft-meeting mode).",
    )
    parser.add_argument(
        "--start",
        default=None,
        help="Meeting start datetime 'YYYY-MM-DD HH:MM' (draft-meeting mode).",
    )
    parser.add_argument(
        "--end",
        default=None,
        help="Meeting end datetime 'YYYY-MM-DD HH:MM' (draft-meeting mode).",
    )
    parser.add_argument(
        "--attendees",
        nargs="+",
        default=None,
        help="Required attendees email addresses (draft-meeting mode).",
    )
    parser.add_argument(
        "--optional-attendees",
        nargs="+",
        default=None,
        help="Optional attendees email addresses (draft-meeting mode).",
    )
    parser.add_argument(
        "--location",
        default=None,
        help="Meeting location (draft-meeting mode).",
    )
    parser.add_argument(
        "--online-meeting",
        action="store_true",
        default=False,
        help="Enable Teams online meeting and display in Outlook UI (draft-meeting mode).",
    )
    return parser.parse_args()


def error_response(error_type, message):
    return {"status": "error", "error_type": error_type, "message": message}


def connect_outlook():
    try:
        import win32com.client
    except ImportError:
        print(
            json.dumps(
                error_response(
                    "PYWIN32_NOT_INSTALLED",
                    "pywin32 is not installed. Run: pip install pywin32",
                )
            )
        )
        sys.exit(1)

    try:
        outlook = win32com.client.Dispatch("Outlook.Application")
        namespace = outlook.GetNamespace("MAPI")
        return outlook, namespace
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


def _resolve_smtp_address(recipient):
    """Resolve a Recipient object to an SMTP email address."""
    try:
        addr_entry = recipient.AddressEntry
        if addr_entry.Type == "EX":
            try:
                ex_user = addr_entry.GetExchangeUser()
                if ex_user and ex_user.PrimarySmtpAddress:
                    return ex_user.PrimarySmtpAddress
            except Exception:
                pass
            try:
                smtp = addr_entry.PropertyAccessor.GetProperty(
                    "http://schemas.microsoft.com/mapi/proptag/0x39FE001F"
                )
                if smtp:
                    return smtp
            except Exception:
                pass
        raw_addr = addr_entry.Address or ""
        if "@" in raw_addr:
            return raw_addr
        return recipient.Name or ""
    except Exception:
        return recipient.Name or recipient.Address or ""


def _get_sender_email(mail_item):
    """Extract sender's SMTP email address from a MailItem."""
    try:
        # SenderEmailType == "EX" means Exchange DN, need to resolve
        if getattr(mail_item, "SenderEmailType", "") == "EX":
            try:
                sender = mail_item.Sender
                if sender:
                    ex_user = sender.GetExchangeUser()
                    if ex_user and ex_user.PrimarySmtpAddress:
                        return ex_user.PrimarySmtpAddress
            except Exception:
                pass
            try:
                pa = mail_item.PropertyAccessor
                smtp = pa.GetProperty(
                    "http://schemas.microsoft.com/mapi/proptag/0x0065001F"
                )
                if smtp and "@" in smtp:
                    return smtp
            except Exception:
                pass
        # Direct SenderEmailAddress for SMTP type
        addr = getattr(mail_item, "SenderEmailAddress", "") or ""
        if "@" in addr:
            return addr
        return getattr(mail_item, "SenderName", "") or ""
    except Exception:
        return getattr(mail_item, "SenderName", "") or ""


def _get_recipients_list(mail_item):
    """Extract To/CC recipients as a list of dicts."""
    results = []
    try:
        recipients = mail_item.Recipients
        for i in range(1, recipients.Count + 1):
            recip = recipients.Item(i)
            addr = _resolve_smtp_address(recip)
            # Type: 1=To, 2=CC, 3=BCC
            recip_type = {1: "To", 2: "CC", 3: "BCC"}.get(recip.Type, "Unknown")
            results.append({"address": addr, "type": recip_type})
    except Exception:
        pass
    return results


def _com_datetime_to_iso(com_dt):
    """Convert COM datetime to ISO string."""
    try:
        dt = datetime(
            com_dt.year, com_dt.month, com_dt.day,
            com_dt.hour, com_dt.minute, com_dt.second,
        )
        return dt.isoformat()
    except Exception:
        return str(com_dt)


def extract_mail_item(item, body_length=2000):
    """Extract fields from a single Outlook MailItem or MeetingItem."""
    try:
        # 43 = olMail, 53 = MeetingRequest, 54 = MeetingCancellation,
        # 55 = MeetingResponseNegative, 56 = MeetingResponsePositive,
        # 57 = MeetingResponseTentative
        item_class = getattr(item, "Class", 0)
        meeting_classes = (53, 54, 55, 56, 57)
        if item_class not in (43, *meeting_classes):
            return None

        item_type = "meeting" if item_class in meeting_classes else "mail"

        subject = getattr(item, "Subject", "") or ""
        sender_name = getattr(item, "SenderName", "") or ""
        sender_email = _get_sender_email(item)
        received = getattr(item, "ReceivedTime", None)
        received_iso = _com_datetime_to_iso(received) if received else ""
        unread = getattr(item, "UnRead", False)
        importance = {0: "Low", 1: "Normal", 2: "High"}.get(
            getattr(item, "Importance", 1), "Normal"
        )
        has_attachments = bool(getattr(item, "Attachments", None) and item.Attachments.Count > 0)

        # Attachment names
        attachment_names = []
        if has_attachments:
            try:
                for i in range(1, item.Attachments.Count + 1):
                    attachment_names.append(item.Attachments.Item(i).FileName)
            except Exception:
                pass

        body = getattr(item, "Body", "") or ""
        body_preview = body[:body_length] if body else ""

        # To / CC
        recipients = _get_recipients_list(item)

        entry_id = getattr(item, "EntryID", "") or ""
        conversation_id = getattr(item, "ConversationID", "") or ""

        # Categories
        categories_str = getattr(item, "Categories", "") or ""
        categories = [c.strip() for c in categories_str.split(",") if c.strip()] if categories_str else []

        # Flag status: 0=NoFlag, 1=FlagComplete, 2=FlagMarked
        flag_status = {0: "NoFlag", 1: "Complete", 2: "Flagged"}.get(
            getattr(item, "FlagStatus", 0), "NoFlag"
        )

        result = {
            "entry_id": entry_id,
            "item_type": item_type,
            "subject": subject,
            "sender_name": sender_name,
            "sender_email": sender_email,
            "received": received_iso,
            "unread": bool(unread),
            "importance": importance,
            "has_attachments": has_attachments,
            "attachment_names": attachment_names,
            "body": body_preview,
            "recipients": recipients,
            "conversation_id": conversation_id,
            "categories": categories,
            "flag_status": flag_status,
        }

        # Meeting-specific: message class (e.g. IPM.Schedule.Meeting.Canceled)
        if item_type == "meeting":
            msg_class = getattr(item, "MessageClass", "") or ""
            result["message_class"] = msg_class

        return result
    except Exception:
        return None


def _find_archive_folder(namespace):
    """Find the Archive folder in Outlook.

    Searches top-level folders in each store for 'Archive' or 'アーカイブ'.
    Note: GetDefaultFolder(25) is olFolderRssFeeds, NOT archive.
    """
    # Search by name in each store's top-level folders
    # Note: GetDefaultFolder(25) is olFolderRssFeeds, NOT archive.
    # There is no reliable default folder constant for Archive in Outlook COM.
    archive_names = {"archive", "アーカイブ"}
    try:
        for store_idx in range(1, namespace.Folders.Count + 1):
            store = namespace.Folders.Item(store_idx)
            for folder_idx in range(1, store.Folders.Count + 1):
                folder = store.Folders.Item(folder_idx)
                if folder.Name.lower() in archive_names:
                    return folder
    except Exception:
        pass

    return None


def mode_fetch(namespace, limit, body_length):
    """Fetch inbox emails."""
    try:
        # 6 = olFolderInbox
        inbox = namespace.GetDefaultFolder(6)
    except Exception as e:
        return error_response("ACCESS_DENIED", f"Could not access inbox. Detail: {e}")

    items = inbox.Items
    items.Sort("[ReceivedTime]", True)  # Newest first

    results = []
    item = items.GetFirst()
    count = 0
    while item is not None and count < limit:
        entry = extract_mail_item(item, body_length)
        if entry:
            results.append(entry)
            count += 1
        item = items.GetNext()

    return {
        "status": "ok",
        "mode": "fetch",
        "inbox_total": inbox.Items.Count,
        "fetched": len(results),
        "emails": results,
    }


def mode_draft_reply(outlook, namespace, entry_id, body_text, reply_all=False):
    """Create a reply draft for a specific email."""
    if not entry_id:
        return error_response("MISSING_PARAM", "entry-id is required for draft-reply mode.")
    if not body_text:
        return error_response("MISSING_PARAM", "body is required for draft-reply mode.")

    try:
        mail_item = namespace.GetItemFromID(entry_id)
    except Exception as e:
        return error_response("ITEM_NOT_FOUND", f"Could not find email with EntryID. Detail: {e}")

    try:
        reply = mail_item.ReplyAll() if reply_all else mail_item.Reply()
        # Prepend the new body as styled HTML before the quoted original
        body_html = body_text.replace("\n", "<br>")
        styled = (
            '<div style="font-family:Calibri,sans-serif;font-size:11pt;line-height:1.0;">'
            + body_html
            + '</div><br>'
        )
        reply.HTMLBody = styled + reply.HTMLBody
        reply.Save()

        return {
            "status": "ok",
            "mode": "draft-reply",
            "original_subject": getattr(mail_item, "Subject", ""),
            "reply_to": _get_sender_email(mail_item),
            "draft_entry_id": reply.EntryID,
            "message": "Reply draft saved to Drafts folder. Open Outlook to review and send.",
        }
    except Exception as e:
        return error_response("DRAFT_FAILED", f"Could not create reply draft. Detail: {e}")


def mode_archive(namespace, entry_ids):
    """Mark emails as read and move to archive folder."""
    if not entry_ids:
        return error_response("MISSING_PARAM", "entry-ids is required for archive mode.")

    archive_folder = _find_archive_folder(namespace)
    if not archive_folder:
        return error_response(
            "ARCHIVE_FOLDER_NOT_FOUND",
            "Could not find Archive folder. Create an 'Archive' folder in Outlook first.",
        )

    results = []
    for eid in entry_ids:
        try:
            mail_item = namespace.GetItemFromID(eid)
            subject = getattr(mail_item, "Subject", "(no subject)")
            sender = getattr(mail_item, "SenderName", "")

            # Mark as read
            mail_item.UnRead = False
            mail_item.Save()

            # Move to archive
            mail_item.Move(archive_folder)

            results.append({
                "entry_id": eid,
                "status": "archived",
                "subject": subject,
                "sender": sender,
            })
        except Exception as e:
            results.append({
                "entry_id": eid,
                "status": "failed",
                "error": str(e),
            })

    succeeded = sum(1 for r in results if r["status"] == "archived")
    failed = sum(1 for r in results if r["status"] == "failed")

    return {
        "status": "ok",
        "mode": "archive",
        "archive_folder": archive_folder.Name,
        "total": len(entry_ids),
        "succeeded": succeeded,
        "failed": failed,
        "results": results,
    }


def mode_draft_meeting(outlook, args):
    """Create a meeting invitation draft and display in Outlook."""
    if not args.subject:
        return error_response("MISSING_PARAM", "--subject is required for draft-meeting mode.")
    if not args.start:
        return error_response("MISSING_PARAM", "--start is required for draft-meeting mode.")
    if not args.end:
        return error_response("MISSING_PARAM", "--end is required for draft-meeting mode.")
    if not args.attendees:
        return error_response("MISSING_PARAM", "--attendees is required for draft-meeting mode.")

    # Validate datetime format
    for label, val in [("start", args.start), ("end", args.end)]:
        try:
            datetime.strptime(val, "%Y-%m-%d %H:%M")
        except ValueError:
            return error_response(
                "INVALID_DATETIME",
                f"--{label} must be 'YYYY-MM-DD HH:MM' format. Got: {val}",
            )

    try:
        # olAppointmentItem = 1
        meeting = outlook.CreateItem(1)
        # olMeeting = 1 (sets this as a meeting with attendees, not just an appointment)
        meeting.MeetingStatus = 1
        meeting.Subject = args.subject
        meeting.Start = args.start
        meeting.End = args.end

        # Add required attendees
        for email in args.attendees:
            recipient = meeting.Recipients.Add(email)
            # olRequired = 1
            recipient.Type = 1

        # Add optional attendees
        if args.optional_attendees:
            for email in args.optional_attendees:
                recipient = meeting.Recipients.Add(email)
                # olOptional = 2
                recipient.Type = 2

        meeting.Recipients.ResolveAll()

        if args.location:
            meeting.Location = args.location
        elif args.online_meeting:
            # Reminder in Location field — gets replaced when Teams is toggled ON
            meeting.Location = "⚠ Teams会議をオンにしてください（ドラフト）"

        if args.body:
            try:
                body_html = args.body.replace("\n", "<br>")
                meeting.HTMLBody = (
                    '<div style="font-family:Calibri,sans-serif;font-size:11pt;line-height:1.0;">'
                    + body_html
                    + "</div>"
                )
            except Exception:
                meeting.Body = args.body

        meeting.Save()

        # Display in Outlook UI so user can toggle Teams ON and send
        # Note: New Outlook ignores COM IsOnlineMeeting property,
        # so Teams must be toggled on manually in the UI.
        if args.online_meeting:
            meeting.Display()

        return {
            "status": "ok",
            "mode": "draft-meeting",
            "subject": args.subject,
            "start": args.start,
            "end": args.end,
            "attendees": args.attendees,
            "optional_attendees": args.optional_attendees or [],
            "online_meeting": args.online_meeting,
            "message": (
                "Meeting draft created and displayed in Outlook. Toggle Teams ON, then send."
                if args.online_meeting
                else "Meeting draft saved. Open Outlook to review and send."
            ),
        }
    except Exception as e:
        return error_response("MEETING_DRAFT_FAILED", f"Could not create meeting draft. Detail: {e}")


def main():
    args = parse_args()
    outlook, namespace = connect_outlook()

    if args.mode == "fetch":
        result = mode_fetch(namespace, args.limit, args.body_length)
    elif args.mode == "draft-reply":
        result = mode_draft_reply(outlook, namespace, args.entry_id, args.body, args.reply_all)
    elif args.mode == "archive":
        result = mode_archive(namespace, args.entry_ids)
    elif args.mode == "draft-meeting":
        result = mode_draft_meeting(outlook, args)
    else:
        result = error_response("UNKNOWN_MODE", f"Unknown mode: {args.mode}")

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
