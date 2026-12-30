"""Opt-in US postings from the free daily feed."""

from collections.abc import AsyncGenerator
from datetime import datetime

import httpx

from scrapers.base import BaseScraper, ScrapedJob, ScraperError


class TheJobsApiScraper(BaseScraper):
    source_name = "thejobsapi.com"

    async def scrape(
        self, keyword: str, location: str, max_pages: int
    ) -> AsyncGenerator[ScrapedJob, None]:
        params = {"title": keyword, "limit": "100"}
        if location.strip():
            params["city"] = location.strip()

        yielded = 0
        for page in range(1, max_pages + 1):
            try:
                response = await self._fetch(
                    "https://api.thejobsapi.com/v1/demo/jobs", params=params.copy()
                )
                data = response.json()
                rows = data["jobs"]
                if not isinstance(rows, list):
                    raise TypeError("Expected a list of jobs")
                for row in rows:
                    labels = [loc["label"] for loc in row["locations"] if loc.get("label")]
                    yield ScrapedJob(
                        title=row["title"],
                        company=row["organization"],
                        location=", ".join(labels) or "US",
                        description=row.get("description_text") or "",
                        url=row["url"],
                        source=self.source_name,
                        source_job_id=str(row["id"]),
                        remote_ok=row.get("remote"),
                        posted_at=datetime.fromisoformat(row["posted_at"])
                        if row.get("posted_at")
                        else None,
                    )
                    yielded += 1
                cursor = data.get("next_cursor")
                if not cursor or cursor == params.get("cursor"):
                    break
                params["cursor"] = cursor
            except (httpx.HTTPError, ScraperError, KeyError, TypeError, ValueError) as exc:
                self._page_error(page, exc, yielded)
                break
