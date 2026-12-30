from unittest.mock import AsyncMock

import httpx
import pytest

from scrapers import ALL_SOURCES, SCRAPER_REGISTRY, TheJobsApiScraper
from scrapers.base import ScraperError


@pytest.mark.asyncio
async def test_us_feed_is_opt_in_and_follows_cursor(monkeypatch):
    assert "thejobsapi.com" not in ALL_SOURCES
    scraper = SCRAPER_REGISTRY["thejobsapi.com"]()
    row = {
        "id": 123,
        "title": "Engineer",
        "organization": "Example",
        "locations": [{"label": "Chicago, IL"}],
        "url": "https://example.org/jobs/123",
        "remote": False,
        "description_text": "Build tools",
        "posted_at": "2026-01-01T00:00:00Z",
    }
    fetch = AsyncMock(
        side_effect=[
            httpx.Response(200, json={"jobs": [row], "next_cursor": "next"}),
            httpx.Response(200, json={"jobs": [], "next_cursor": None}),
        ]
    )
    monkeypatch.setattr(scraper, "_fetch", fetch)
    jobs = [job async for job in scraper.scrape("Engineer", "Chicago", 5)]
    assert len(jobs) == 1
    assert jobs[0].source_job_id == "123"
    assert jobs[0].location == "Chicago, IL"
    assert jobs[0].remote_ok is False
    assert jobs[0].url == row["url"]
    params = {"title": "Engineer", "city": "Chicago", "limit": "100"}
    assert fetch.await_args_list[0].kwargs["params"] == params
    assert fetch.await_args_list[1].kwargs["params"] == {**params, "cursor": "next"}


@pytest.mark.asyncio
async def test_invalid_feed_is_not_an_empty_search(monkeypatch):
    scraper = TheJobsApiScraper()
    fetch = AsyncMock(return_value=httpx.Response(200, json={"error": "unavailable"}))
    monkeypatch.setattr(scraper, "_fetch", fetch)
    with pytest.raises(ScraperError):
        await anext(scraper.scrape("Engineer", "", 1))
    assert "city" not in fetch.await_args.kwargs["params"]
