import sqlite3
from datetime import datetime

from config import DB_PATH


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gmail_id TEXT UNIQUE NOT NULL,
            thread_id TEXT NOT NULL,
            recipient TEXT NOT NULL,
            subject TEXT,
            body_snippet TEXT,
            sent_date TEXT NOT NULL,
            outreach_type TEXT,
            has_reply INTEGER DEFAULT 0,
            reply_date TEXT,
            classified_at TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_emails_gmail_id ON emails(gmail_id);
        CREATE INDEX IF NOT EXISTS idx_emails_thread_id ON emails(thread_id);
        CREATE INDEX IF NOT EXISTS idx_emails_outreach_type ON emails(outreach_type);
        CREATE INDEX IF NOT EXISTS idx_emails_sent_date ON emails(sent_date);

        CREATE TABLE IF NOT EXISTS sync_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            last_sync_date TEXT
        );
    """)
    conn.commit()
    conn.close()


def upsert_email(gmail_id, thread_id, recipient, subject, body_snippet, sent_date):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO emails (gmail_id, thread_id, recipient, subject, body_snippet, sent_date)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(gmail_id) DO UPDATE SET
            recipient = excluded.recipient,
            subject = excluded.subject,
            body_snippet = excluded.body_snippet
        """,
        (gmail_id, thread_id, recipient, subject, body_snippet, sent_date),
    )
    conn.commit()
    conn.close()


def set_outreach_type(gmail_id, outreach_type):
    conn = get_connection()
    conn.execute(
        "UPDATE emails SET outreach_type = ?, classified_at = ? WHERE gmail_id = ?",
        (outreach_type, datetime.now().isoformat(), gmail_id),
    )
    conn.commit()
    conn.close()


def mark_reply(thread_id, reply_date=None):
    conn = get_connection()
    conn.execute(
        "UPDATE emails SET has_reply = 1, reply_date = ? WHERE thread_id = ? AND has_reply = 0",
        (reply_date or datetime.now().isoformat(), thread_id),
    )
    conn.commit()
    conn.close()


def get_unclassified_emails():
    conn = get_connection()
    rows = conn.execute(
        "SELECT gmail_id, subject, body_snippet FROM emails WHERE outreach_type IS NULL"
    ).fetchall()
    conn.close()
    return rows


def get_unreplied_threads():
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT thread_id FROM emails WHERE has_reply = 0"
    ).fetchall()
    conn.close()
    return [row["thread_id"] for row in rows]


def get_stats():
    conn = get_connection()
    rows = conn.execute("""
        SELECT
            outreach_type,
            COUNT(*) as total,
            SUM(has_reply) as replies,
            ROUND(100.0 * SUM(has_reply) / COUNT(*), 1) as reply_rate
        FROM emails
        WHERE outreach_type IS NOT NULL
        GROUP BY outreach_type
        ORDER BY reply_rate DESC
    """).fetchall()
    conn.close()
    return rows


def get_overall_stats():
    conn = get_connection()
    row = conn.execute("""
        SELECT
            COUNT(*) as total,
            SUM(has_reply) as replies,
            ROUND(100.0 * SUM(has_reply) / MAX(COUNT(*), 1), 1) as reply_rate
        FROM emails
        WHERE outreach_type IS NOT NULL
    """).fetchone()
    conn.close()
    return row


def get_recent_emails(limit=50):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT gmail_id, recipient, subject, sent_date, outreach_type, has_reply, reply_date
        FROM emails
        ORDER BY sent_date DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return rows


def get_monthly_stats():
    conn = get_connection()
    rows = conn.execute("""
        SELECT
            strftime('%Y-%m', sent_date) as month,
            COUNT(*) as total,
            SUM(has_reply) as replies,
            ROUND(100.0 * SUM(has_reply) / COUNT(*), 1) as reply_rate
        FROM emails
        WHERE outreach_type IS NOT NULL
        GROUP BY month
        ORDER BY month
    """).fetchall()
    conn.close()
    return rows


def get_last_sync_date():
    conn = get_connection()
    row = conn.execute("SELECT last_sync_date FROM sync_state WHERE id = 1").fetchone()
    conn.close()
    return row["last_sync_date"] if row else None


def set_last_sync_date(date_str):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO sync_state (id, last_sync_date) VALUES (1, ?)
        ON CONFLICT(id) DO UPDATE SET last_sync_date = excluded.last_sync_date
        """,
        (date_str,),
    )
    conn.commit()
    conn.close()
