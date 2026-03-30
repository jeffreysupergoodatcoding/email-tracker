import base64
import os
import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import CREDENTIALS_FILE, GMAIL_SCOPES, TOKEN_FILE


def get_gmail_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, GMAIL_SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, GMAIL_SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def get_user_email(service):
    profile = service.users().getProfile(userId="me").execute()
    return profile["emailAddress"]


def _extract_header(headers, name):
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def _extract_body_text(payload):
    if payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")

    parts = payload.get("parts", [])
    for part in parts:
        mime = part.get("mimeType", "")
        if mime == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")

    for part in parts:
        nested = _extract_body_text(part)
        if nested:
            return nested

    return ""


def _extract_recipient(to_header):
    match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", to_header)
    return match.group(0) if match else to_header


def fetch_sent_emails(service, since_date, max_results=500):
    query = f"in:sent after:{since_date}"
    emails = []
    page_token = None

    while len(emails) < max_results:
        result = (
            service.users()
            .messages()
            .list(
                userId="me",
                q=query,
                maxResults=min(100, max_results - len(emails)),
                pageToken=page_token,
            )
            .execute()
        )

        messages = result.get("messages", [])
        if not messages:
            break

        for msg_ref in messages:
            msg = (
                service.users()
                .messages()
                .get(userId="me", id=msg_ref["id"], format="full")
                .execute()
            )

            headers = msg.get("payload", {}).get("headers", [])
            subject = _extract_header(headers, "Subject")
            to = _extract_header(headers, "To")
            date_str = _extract_header(headers, "Date")

            try:
                sent_date = parsedate_to_datetime(date_str).isoformat()
            except Exception:
                sent_date = datetime.now().isoformat()

            body = _extract_body_text(msg.get("payload", {}))
            snippet = body[:500] if body else msg.get("snippet", "")

            emails.append(
                {
                    "gmail_id": msg["id"],
                    "thread_id": msg["threadId"],
                    "recipient": _extract_recipient(to),
                    "subject": subject,
                    "body_snippet": snippet,
                    "sent_date": sent_date,
                }
            )

        page_token = result.get("nextPageToken")
        if not page_token:
            break

    return emails


def check_for_replies(service, thread_id, user_email):
    thread = service.users().threads().get(userId="me", id=thread_id, format="metadata").execute()
    messages = thread.get("messages", [])

    if len(messages) <= 1:
        return None

    for msg in messages[1:]:
        headers = msg.get("payload", {}).get("headers", [])
        from_header = _extract_header(headers, "From")
        if user_email.lower() not in from_header.lower():
            date_str = _extract_header(headers, "Date")
            try:
                return parsedate_to_datetime(date_str).isoformat()
            except Exception:
                return datetime.now().isoformat()

    return None
