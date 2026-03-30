#!/usr/bin/env python3
"""
Sync sent emails from Gmail, classify them, and check for replies.

Usage: python sync.py [--days N]
"""

import argparse
import sys
from datetime import datetime, timedelta

from config import DEFAULT_SYNC_DAYS, MAX_EMAILS_PER_SYNC
from db import (
    get_last_sync_date,
    get_overall_stats,
    get_stats,
    get_unclassified_emails,
    get_unreplied_threads,
    init_db,
    mark_reply,
    set_last_sync_date,
    set_outreach_type,
    upsert_email,
)
from gmail_client import check_for_replies, fetch_sent_emails, get_gmail_service, get_user_email


def sync(days_back=None):
    init_db()

    print("Connecting to Gmail...")
    service = get_gmail_service()
    user_email = get_user_email(service)
    print(f"Authenticated as: {user_email}")

    # Determine sync start date
    last_sync = get_last_sync_date()
    if days_back:
        since = (datetime.now() - timedelta(days=days_back)).strftime("%Y/%m/%d")
    elif last_sync:
        since = last_sync
    else:
        since = (datetime.now() - timedelta(days=DEFAULT_SYNC_DAYS)).strftime("%Y/%m/%d")

    # Step 1: Fetch sent emails
    print(f"Fetching sent emails since {since}...")
    emails = fetch_sent_emails(service, since, max_results=MAX_EMAILS_PER_SYNC)
    print(f"  Found {len(emails)} sent emails")

    new_count = 0
    for email in emails:
        upsert_email(
            email["gmail_id"],
            email["thread_id"],
            email["recipient"],
            email["subject"],
            email["body_snippet"],
            email["sent_date"],
        )
        new_count += 1

    # Step 2: Classify unclassified emails
    unclassified = get_unclassified_emails()
    if unclassified:
        print(f"Classifying {len(unclassified)} emails...")
        from classifier import classify_email

        for row in unclassified:
            outreach_type = classify_email(row["subject"], row["body_snippet"])
            set_outreach_type(row["gmail_id"], outreach_type)
            print(f"  [{outreach_type}] {row['subject'][:60]}")
    else:
        print("No new emails to classify.")

    # Step 3: Check for replies on unreplied threads
    unreplied = get_unreplied_threads()
    if unreplied:
        print(f"Checking {len(unreplied)} threads for replies...")
        reply_count = 0
        for thread_id in unreplied:
            reply_date = check_for_replies(service, thread_id, user_email)
            if reply_date:
                mark_reply(thread_id, reply_date)
                reply_count += 1
        print(f"  Found {reply_count} new replies")
    else:
        print("No threads to check for replies.")

    # Update sync date
    set_last_sync_date(datetime.now().strftime("%Y/%m/%d"))

    # Print summary
    print("\n--- Stats ---")
    overall = get_overall_stats()
    print(f"Total outreach: {overall['total']}  |  Replies: {overall['replies']}  |  Rate: {overall['reply_rate']}%")
    print()

    stats = get_stats()
    if stats:
        print(f"{'Type':<20} {'Sent':>6} {'Replies':>8} {'Rate':>8}")
        print("-" * 44)
        for row in stats:
            print(f"{row['outreach_type']:<20} {row['total']:>6} {row['replies']:>8} {row['reply_rate']:>7}%")

    print("\nSync complete! Run 'python server.py' to view the dashboard.")


def main():
    parser = argparse.ArgumentParser(description="Sync cold outreach emails from Gmail")
    parser.add_argument("--days", type=int, help="How many days back to sync")
    args = parser.parse_args()
    sync(days_back=args.days)


if __name__ == "__main__":
    main()
