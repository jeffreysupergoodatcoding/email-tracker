#!/usr/bin/env python3
"""
One-time setup for Gmail API OAuth credentials.

Steps:
1. Go to https://console.cloud.google.com/
2. Create a new project (or select existing)
3. Enable the Gmail API
4. Go to Credentials → Create Credentials → OAuth client ID
5. Choose "Desktop app" as application type
6. Download the JSON and save it as credentials.json in this directory
7. Run this script: python setup_gmail.py
"""

import os
import sys

from config import CREDENTIALS_FILE, TOKEN_FILE

def main():
    if not os.path.exists(CREDENTIALS_FILE):
        print("ERROR: credentials.json not found.")
        print()
        print("To set up Gmail API access:")
        print("  1. Go to https://console.cloud.google.com/")
        print("  2. Create a project and enable the Gmail API")
        print("  3. Create OAuth 2.0 credentials (Desktop app)")
        print("  4. Download the JSON file")
        print(f"  5. Save it as: {CREDENTIALS_FILE}")
        print("  6. Run this script again")
        sys.exit(1)

    from gmail_client import get_gmail_service, get_user_email

    print("Starting OAuth flow — a browser window will open...")
    service = get_gmail_service()
    email = get_user_email(service)
    print(f"Authenticated as: {email}")
    print(f"Token saved to: {TOKEN_FILE}")
    print()
    print("Setup complete! You can now run: python sync.py")


if __name__ == "__main__":
    main()
