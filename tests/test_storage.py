from __future__ import annotations

import pandas as pd
import pytest

from storage import DB_PATH, init_db, sync_jobs_with_db, update_job_status


@pytest.fixture()
def db(tmp_path):
    path = str(tmp_path / "test_jobs.db")
    init_db(path)
    return path


def _make_df(job_id: str = "job1") -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "job_id": job_id,
                "title": "Backend Engineer",
                "company": "Acme",
                "source": "greenhouse",
                "est_annual_inr": 2_400_000.0,
                "apply_url": "https://example.com/job1",
            }
        ]
    )


def test_anonymous_sync_returns_defaults(db):
    out = sync_jobs_with_db(_make_df(), user_id=None, db_path=db)
    assert out.loc[0, "is_new"] is True or out.loc[0, "is_new"] == True  # noqa: E712
    assert out.loc[0, "app_status"] == "New"
    assert out.loc[0, "notes"] == ""


def test_second_sync_marks_not_new(db):
    sync_jobs_with_db(_make_df(), user_id=None, db_path=db)
    out = sync_jobs_with_db(_make_df(), user_id=None, db_path=db)
    assert bool(out.loc[0, "is_new"]) is False


def test_user_statuses_are_isolated(db):
    df = _make_df()
    sync_jobs_with_db(df, user_id="alice", db_path=db)
    update_job_status("alice", "job1", "Applied", "sent resume", db_path=db)
    update_job_status("bob", "job1", "Interview", "panel round", db_path=db)

    out_alice = sync_jobs_with_db(df, user_id="alice", db_path=db)
    out_bob = sync_jobs_with_db(df, user_id="bob", db_path=db)
    out_guest = sync_jobs_with_db(df, user_id=None, db_path=db)

    assert out_alice.loc[0, "app_status"] == "Applied"
    assert out_alice.loc[0, "notes"] == "sent resume"
    assert out_bob.loc[0, "app_status"] == "Interview"
    assert out_bob.loc[0, "notes"] == "panel round"
    assert out_guest.loc[0, "app_status"] == "New"
    assert out_guest.loc[0, "notes"] == ""


def test_update_job_status_upserts(db):
    update_job_status("alice", "job1", "Saved", "first", db_path=db)
    update_job_status("alice", "job1", "Offer", "second", db_path=db)

    out = sync_jobs_with_db(_make_df(), user_id="alice", db_path=db)
    assert out.loc[0, "app_status"] == "Offer"
    assert out.loc[0, "notes"] == "second"


def test_is_new_is_global_across_users(db):
    sync_jobs_with_db(_make_df(), user_id="alice", db_path=db)
    out = sync_jobs_with_db(_make_df(), user_id="bob", db_path=db)
    assert bool(out.loc[0, "is_new"]) is False
