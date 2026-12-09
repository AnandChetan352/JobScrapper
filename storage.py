from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
import pandas as pd

DB_PATH = "jobs_history.db"
STATUS_OPTIONS = ["New", "Saved", "Applied", "Interview", "Offer", "Rejected", "Ignored"]


def init_db(db_path: str = DB_PATH) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS job_tracker (
                job_id TEXT PRIMARY KEY,
                title TEXT,
                company TEXT,
                source TEXT,
                est_annual_inr REAL,
                apply_url TEXT,
                first_seen_utc TEXT,
                last_seen_utc TEXT,
                app_status TEXT DEFAULT 'New',
                notes TEXT DEFAULT ''
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_applications (
                user_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                app_status TEXT DEFAULT 'New',
                notes TEXT DEFAULT '',
                updated_at_utc TEXT,
                PRIMARY KEY (user_id, job_id)
            )
            """
        )
        conn.commit()


def _now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def sync_jobs_with_db(df: pd.DataFrame, user_id: str | None = None, db_path: str = DB_PATH) -> pd.DataFrame:
    """Upserts scraped jobs into the global registry and attaches per-user
    is_new / app_status / notes columns.

    - job_tracker is shared across all users: it tracks when a job was first
      and last seen (a property of the job, not the user).
    - user_applications holds each signed-in user's pipeline status and notes.
      Anonymous users (user_id=None) get default statuses and no rows are
      written to user_applications.
    """
    if df.empty:
        return df

    init_db(db_path)
    now = _now_utc()

    with sqlite3.connect(db_path) as conn:
        existing = pd.read_sql_query("SELECT job_id, first_seen_utc FROM job_tracker", conn)
        seen_ids = set(existing["job_id"].tolist())

        user_status_map: dict[str, dict[str, str]] = {}
        if user_id:
            user_rows = pd.read_sql_query(
                "SELECT job_id, app_status, notes FROM user_applications WHERE user_id = ?",
                conn,
                params=(user_id,),
            )
            user_status_map = {
                r["job_id"]: {"app_status": r["app_status"] or "New", "notes": r["notes"] or ""}
                for _, r in user_rows.iterrows()
            }

        is_new_flags = []
        statuses = []
        notes_list = []

        for _, row in df.iterrows():
            jid = row["job_id"]
            est_annual = row["est_annual_inr"] if pd.notna(row["est_annual_inr"]) else None

            if jid in seen_ids:
                is_new_flags.append(False)
                conn.execute(
                    "UPDATE job_tracker SET last_seen_utc = ?, est_annual_inr = ? WHERE job_id = ?",
                    (now, est_annual, jid),
                )
            else:
                is_new_flags.append(True)
                conn.execute(
                    """
                    INSERT INTO job_tracker (job_id, title, company, source, est_annual_inr, apply_url, first_seen_utc, last_seen_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (jid, row["title"], row["company"], row["source"], est_annual, row["apply_url"], now, now),
                )

            saved = user_status_map.get(jid)
            statuses.append(saved["app_status"] if saved else "New")
            notes_list.append(saved["notes"] if saved else "")

        conn.commit()

    out = df.copy()
    out["is_new"] = is_new_flags
    out["app_status"] = statuses
    out["notes"] = notes_list
    return out


def update_job_status(user_id: str, job_id: str, app_status: str, notes: str, db_path: str = DB_PATH) -> None:
    """Upsert a user's pipeline status and notes for a job."""
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO user_applications (user_id, job_id, app_status, notes, updated_at_utc)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, job_id) DO UPDATE SET
                app_status = excluded.app_status,
                notes = excluded.notes,
                updated_at_utc = excluded.updated_at_utc
            """,
            (user_id, job_id, app_status, notes, _now_utc()),
        )
        conn.commit()
