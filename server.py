#!/usr/bin/env python3
"""
Web dashboard for cold outreach email tracking.

Usage: python server.py [--port 5000]
"""

import argparse
import json

from flask import Flask, render_template

from db import get_monthly_stats, get_overall_stats, get_recent_emails, get_stats, init_db

app = Flask(__name__)


@app.route("/")
def dashboard():
    init_db()

    overall = get_overall_stats()
    by_type = get_stats()
    monthly = get_monthly_stats()
    recent = get_recent_emails(limit=100)

    type_labels = json.dumps([r["outreach_type"] for r in by_type])
    type_rates = json.dumps([r["reply_rate"] for r in by_type])
    type_totals = json.dumps([r["total"] for r in by_type])
    type_replies = json.dumps([r["replies"] for r in by_type])

    month_labels = json.dumps([r["month"] for r in monthly])
    month_rates = json.dumps([r["reply_rate"] for r in monthly])
    month_totals = json.dumps([r["total"] for r in monthly])

    return render_template(
        "dashboard.html",
        overall=overall,
        by_type=by_type,
        recent=recent,
        type_labels=type_labels,
        type_rates=type_rates,
        type_totals=type_totals,
        type_replies=type_replies,
        month_labels=month_labels,
        month_rates=month_rates,
        month_totals=month_totals,
    )


def main():
    parser = argparse.ArgumentParser(description="Cold outreach dashboard")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    init_db()
    print(f"Dashboard running at http://localhost:{args.port}")
    app.run(debug=True, port=args.port)


if __name__ == "__main__":
    main()
