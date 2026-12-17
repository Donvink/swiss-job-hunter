"""
Exact deduplication — hash(title + company + location).
Fast, runs on every insert.
"""
from __future__ import annotations

import re

from sqlalchemy import func

from db.models import Job
from db.session import get_session
from dedup.company import same_company, same_town
from scrapers.base import ScrapedJob


def _normalize(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _same_posting(session, title: str, company: str, location: str) -> Job | None:
    """A stored job with this title in this town from the same employer under
    another spelling ("APG" / "APG | SGA AG", #40), or None.

    The fallback after the hash: the hash keys on the exact company string, so
    it cannot see a second spelling. Only rows with the same title (case aside)
    are compared, which keeps this to a handful of rows per call.
    """
    if not title or not company:
        return None
    candidates = (
        session.query(Job)
        .filter(func.lower(Job.title) == title.strip().lower())
        .all()
    )
    for job in candidates:
        if same_town(job.location, location) and same_company(job.company, company):
            return job
    return None


def is_exact_duplicate(title: str, company: str, location: str) -> bool:
    """Check if this job is already in the DB: same hash, or the same title in
    the same town from the same employer spelled another way."""
    h = Job.make_dedup_hash(
        _normalize(title), _normalize(company), _normalize(location)
    )
    with get_session() as session:
        if session.query(Job).filter(Job.dedup_hash == h).count() > 0:
            return True
        return _same_posting(session, title, company, location) is not None


def get_or_create_job(scraped: ScrapedJob, direction: str | None = None) -> tuple[Job, bool]:
    """
    Return (job, created).
    The returned Job is expunged from the session so it can be safely
    used after the session closes — no DetachedInstanceError.
    """
    h = Job.make_dedup_hash(
        _normalize(scraped.title),
        _normalize(scraped.company),
        _normalize(scraped.location),
    )

    with get_session() as session:
        existing = (
            session.query(Job).filter(Job.dedup_hash == h).first()
            or _same_posting(session, scraped.title, scraped.company, scraped.location)
        )
        if existing:
            session.expunge(existing)   # detach cleanly before session closes
            return existing, False

        job = Job(
            dedup_hash=h,
            title=scraped.title,
            company=scraped.company,
            location=scraped.location,
            description=scraped.description,
            url=scraped.url,
            source=scraped.source,
            source_job_id=scraped.source_job_id,
            salary_raw=scraped.salary_raw,
            employment_type=scraped.employment_type,
            remote_ok=scraped.remote_ok,
            language_required=scraped.language_required,
            posted_at=scraped.posted_at,
            direction=direction,
        )
        session.add(job)
        session.flush()         # get DB-assigned id
        session.refresh(job)    # ensure all columns are loaded into memory
        session.expunge(job)    # detach cleanly before session closes
        return job, True
