"""
Scraper registry — add new scrapers here to make them auto-discoverable.
"""
from scrapers.base import BaseScraper, ScrapedJob
from scrapers.efinancialcareers import EFinancialCareersScraper
from scrapers.indeed_ch import IndeedChScraper
from scrapers.jobs_ch import JobsChScraper
from scrapers.jobscout24 import JobScout24Scraper
from scrapers.jobup_ch import JobupChScraper
from scrapers.linkedin_rss import LinkedInRssScraper
from scrapers.michael_page import MichaelPageScraper
from scrapers.swissdevjobs import SwissDevJobsScraper
from scrapers.thejobsapi import TheJobsApiScraper
from scrapers.zuri_jobs import ZuriJobsScraper

# Map source name → scraper class
SCRAPER_REGISTRY: dict[str, type[BaseScraper]] = {
    "thejobsapi.com": TheJobsApiScraper,
    "jobs.ch": JobsChScraper,
    "jobscout24.ch": JobScout24Scraper,
    "swissdevjobs.ch": SwissDevJobsScraper,
    "indeed.ch": IndeedChScraper,
    "jobup.ch": JobupChScraper,
    "züri.jobs": ZuriJobsScraper,
    "efinancialcareers.ch": EFinancialCareersScraper,
    "linkedin.com": LinkedInRssScraper,
    "michael-page.ch": MichaelPageScraper,
}

# Keep the default search Swiss. Other countries require an explicit --source.
ALL_SOURCES = [name for name in SCRAPER_REGISTRY if name != "thejobsapi.com"]

__all__ = [
    "ALL_SOURCES",
    "SCRAPER_REGISTRY",
    "BaseScraper",
    "EFinancialCareersScraper",
    "IndeedChScraper",
    "JobScout24Scraper",
    "JobsChScraper",
    "JobupChScraper",
    "LinkedInRssScraper",
    "MichaelPageScraper",
    "ScrapedJob",
    "SwissDevJobsScraper",
    "TheJobsApiScraper",
    "ZuriJobsScraper",
]
