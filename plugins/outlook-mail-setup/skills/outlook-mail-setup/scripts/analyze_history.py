"""
Analyze sent and archived emails from the past N months to extract classification patterns.

Outputs a JSON summary of:
- Sent items: who the user replies to, domains, subject patterns
- Archived items: what gets archived, sender patterns, domains

Usage:
    python analyze_history.py [--months 3] [--limit 500] [--my-email user@example.com]
    python analyze_history.py --include-body --sent-limit 100 --body-length 1500
"""

import argparse
import io
import json
import sys
from collections import Counter
from datetime import datetime, timedelta

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


def parse_args():
    parser = argparse.ArgumentParser(description="Analyze Outlook mail history.")
    parser.add_argument("--months", type=int, default=3, help="Months of history to analyze. Default: 3.")
    parser.add_argument("--limit", type=int, default=500, help="Max items per folder. Default: 500.")
    parser.add_argument("--sent-limit", type=int, default=None,
                        help="Max sent items to fetch (overrides --limit for sent folder).")
    parser.add_argument("--my-email", default=None,
                        help="User's email address for detecting own role in recipients. "
                             "Auto-detected from Outlook if not provided.")
    parser.add_argument("--include-body", action="store_true", default=False,
                        help="Include email body text in sent items output (for writing style analysis).")
    parser.add_argument("--body-length", type=int, default=1000,
                        help="Max characters of email body when --include-body is set. Default: 1000.")
    return parser.parse_args()


def connect_outlook():
    import win32com.client
    outlook = win32com.client.Dispatch("Outlook.Application")
    namespace = outlook.GetNamespace("MAPI")
    return namespace


def _detect_my_email(namespace):
    """Auto-detect the current user's SMTP email from Outlook."""
    try:
        current_user = namespace.CurrentUser
        if current_user:
            addr_entry = current_user.AddressEntry
            if addr_entry.Type == "EX":
                ex_user = addr_entry.GetExchangeUser()
                if ex_user and ex_user.PrimarySmtpAddress:
                    return ex_user.PrimarySmtpAddress.lower()
            raw = addr_entry.Address or ""
            if "@" in raw:
                return raw.lower()
    except Exception:
        pass
    return None


def _get_sender_email(item):
    try:
        if getattr(item, "SenderEmailType", "") == "EX":
            try:
                sender = item.Sender
                if sender:
                    ex_user = sender.GetExchangeUser()
                    if ex_user and ex_user.PrimarySmtpAddress:
                        return ex_user.PrimarySmtpAddress.lower()
            except Exception:
                pass
        addr = getattr(item, "SenderEmailAddress", "") or ""
        if "@" in addr:
            return addr.lower()
        return ""
    except Exception:
        return ""


def _get_recipients(item):
    results = []
    try:
        recipients = item.Recipients
        for i in range(1, recipients.Count + 1):
            recip = recipients.Item(i)
            try:
                addr_entry = recip.AddressEntry
                if addr_entry.Type == "EX":
                    try:
                        ex_user = addr_entry.GetExchangeUser()
                        if ex_user and ex_user.PrimarySmtpAddress:
                            results.append(ex_user.PrimarySmtpAddress.lower())
                            continue
                    except Exception:
                        pass
                raw = addr_entry.Address or ""
                if "@" in raw:
                    results.append(raw.lower())
            except Exception:
                pass
    except Exception:
        pass
    return results


def _domain(email):
    if "@" in email:
        return email.split("@")[1]
    return ""


def _find_archive_folder(namespace):
    archive_names = {"archive", "アーカイブ"}
    try:
        for si in range(1, namespace.Folders.Count + 1):
            store = namespace.Folders.Item(si)
            for fi in range(1, store.Folders.Count + 1):
                folder = store.Folders.Item(fi)
                if folder.Name.lower() in archive_names:
                    return folder
    except Exception:
        pass
    return None


def fetch_folder_items(folder, since_date, limit, my_email_id=None,
                       include_body=False, body_length=1000):
    """Fetch mail items from a folder since a given date."""
    if limit <= 0:
        return []

    items = folder.Items
    items.Sort("[ReceivedTime]", True)

    restriction = f"[ReceivedTime] >= '{since_date.strftime('%Y-%m-%d')}'"
    restricted = items.Restrict(restriction)

    results = []
    item = restricted.GetFirst()
    count = 0
    while item is not None and count < limit:
        try:
            if getattr(item, "Class", 0) != 43:  # olMail
                item = restricted.GetNext()
                continue

            sender_email = _get_sender_email(item)
            recipients = _get_recipients(item)
            subject = getattr(item, "Subject", "") or ""
            received = getattr(item, "ReceivedTime", None)
            received_str = ""
            if received:
                try:
                    received_str = datetime(
                        received.year, received.month, received.day,
                        received.hour, received.minute
                    ).isoformat()
                except Exception:
                    pass

            # Determine recipient type for this user
            recip_type = "unknown"
            if my_email_id:
                try:
                    for i in range(1, item.Recipients.Count + 1):
                        r = item.Recipients.Item(i)
                        try:
                            addr = ""
                            ae = r.AddressEntry
                            if ae.Type == "EX":
                                try:
                                    eu = ae.GetExchangeUser()
                                    if eu and eu.PrimarySmtpAddress:
                                        addr = eu.PrimarySmtpAddress.lower()
                                except Exception:
                                    pass
                            if not addr:
                                addr = (ae.Address or "").lower()
                            if my_email_id in addr:
                                recip_type = {1: "To", 2: "CC", 3: "BCC"}.get(r.Type, "unknown")
                                break
                        except Exception:
                            pass
                except Exception:
                    pass

            entry = {
                "sender_email": sender_email,
                "sender_domain": _domain(sender_email),
                "recipients": recipients,
                "recipient_domains": list(set(_domain(r) for r in recipients if _domain(r))),
                "subject": subject,
                "received": received_str,
                "my_role": recip_type,
            }

            if include_body:
                body = getattr(item, "Body", "") or ""
                entry["body"] = body[:body_length] if body else ""

            results.append(entry)
            count += 1
        except Exception:
            pass
        item = restricted.GetNext()

    return results


def analyze(sent_items, archive_items):
    """Produce classification patterns from history."""

    # --- Sent analysis: who does the user reply to? ---
    sent_to_counter = Counter()
    sent_domain_counter = Counter()
    for item in sent_items:
        for r in item["recipients"]:
            sent_to_counter[r] += 1
            d = _domain(r)
            if d:
                sent_domain_counter[d] += 1

    # --- Archive analysis: who gets archived? ---
    archive_sender_counter = Counter()
    archive_domain_counter = Counter()
    archive_my_role = Counter()
    archive_subject_prefixes = Counter()
    for item in archive_items:
        s = item["sender_email"]
        if s:
            archive_sender_counter[s] += 1
        d = item["sender_domain"]
        if d:
            archive_domain_counter[d] += 1
        archive_my_role[item["my_role"]] += 1

        # Extract common subject prefixes/patterns
        subj = item["subject"]
        for marker in ["[", "【"]:
            if marker in subj:
                end = subj.find("]" if marker == "[" else "】")
                if end > 0:
                    prefix = subj[:end + 1]
                    archive_subject_prefixes[prefix] += 1

    # --- Cross-reference: domains that appear in sent but not archive = reply domains ---
    # --- Domains that appear in archive but rarely in sent = archive domains ---
    reply_domains = set()
    archive_only_domains = set()

    all_domains = set(sent_domain_counter.keys()) | set(archive_domain_counter.keys())
    for d in all_domains:
        sent_count = sent_domain_counter.get(d, 0)
        archive_count = archive_domain_counter.get(d, 0)
        if sent_count >= 3 and archive_count == 0:
            reply_domains.add(d)
        elif archive_count >= 5 and sent_count == 0:
            archive_only_domains.add(d)

    return {
        "sent_summary": {
            "total": len(sent_items),
            "top_recipients": sent_to_counter.most_common(20),
            "top_domains": sent_domain_counter.most_common(20),
        },
        "archive_summary": {
            "total": len(archive_items),
            "top_senders": archive_sender_counter.most_common(30),
            "top_domains": archive_domain_counter.most_common(20),
            "my_role_distribution": dict(archive_my_role),
            "common_subject_prefixes": archive_subject_prefixes.most_common(20),
        },
        "suggested_rules": {
            "reply_domains": sorted(reply_domains),
            "archive_only_domains": sorted(archive_only_domains),
            "frequent_archive_senders": [
                s for s, c in archive_sender_counter.most_common(30) if c >= 5
            ],
        },
    }


def main():
    args = parse_args()
    namespace = connect_outlook()

    # Resolve user email identifier
    if args.my_email:
        my_email_id = args.my_email.split("@")[0].lower()
        my_email_full = args.my_email.lower()
    else:
        detected = _detect_my_email(namespace)
        if detected:
            my_email_id = detected.split("@")[0]
            my_email_full = detected
            print(f"Auto-detected email: {detected}", file=sys.stderr)
        else:
            print("WARNING: Could not auto-detect email. Use --my-email.", file=sys.stderr)
            my_email_id = None
            my_email_full = None

    since = datetime.now() - timedelta(days=args.months * 30)
    sent_limit = args.sent_limit if args.sent_limit is not None else args.limit

    # Sent Items: folder constant 5 = olFolderSentMail
    print("Fetching Sent Items...", file=sys.stderr)
    sent_folder = namespace.GetDefaultFolder(5)
    sent_items = fetch_folder_items(
        sent_folder, since, sent_limit, my_email_id,
        include_body=args.include_body, body_length=args.body_length,
    )

    # Archive folder
    print("Fetching Archive...", file=sys.stderr)
    archive_folder = _find_archive_folder(namespace)
    archive_items = []
    if archive_folder:
        archive_items = fetch_folder_items(
            archive_folder, since, args.limit, my_email_id,
        )
    else:
        print("Archive folder not found, skipping.", file=sys.stderr)

    print("Analyzing patterns...", file=sys.stderr)
    result = analyze(sent_items, archive_items)
    result["period"] = {
        "since": since.strftime("%Y-%m-%d"),
        "until": datetime.now().strftime("%Y-%m-%d"),
    }
    if my_email_full:
        result["my_email"] = my_email_full

    # Include raw sent items when --include-body is used (for style analysis)
    if args.include_body:
        result["sent_items_with_body"] = sent_items

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
