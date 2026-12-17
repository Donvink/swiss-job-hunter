"""#40: one employer under several spellings is one job, not two."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import db.session as db_session
from db.models import Base
from dedup.company import same_company, same_town
from dedup.exact import get_or_create_job, is_exact_duplicate
from scrapers.base import ScrapedJob


@pytest.mark.parametrize(("a", "b"), [
    ("APG|SGA", "APG | SGA AG"),
    ("APG", "APG|SGA"),
    ("APG", "Allgemeine Plakat Gesellschaft"),
    ("Allgemeine Plakat Gesellschaft AG", "APG"),
    ("APG|SGA AG", "Allgemeine Plakat Gesellschaft"),
    ("Nestlé S.A.", "Nestle"),
    ("Swiss Re Group", "Swiss Re"),
])
def test_spellings_of_one_employer_match(a, b):
    assert same_company(a, b)


@pytest.mark.parametrize(("a", "b"), [
    ("Swiss Re", "Swiss Life"),
    ("Google", "Microsoft"),
    ("AG", "GmbH"),
    ("", "APG"),
    ("A", "Allgemeine Bank"),
])
def test_different_employers_stay_apart(a, b):
    assert not same_company(a, b)


def test_towns_compare_on_the_first_part_without_accents():
    assert same_town("Zürich", "Zurich, Zurich, Switzerland")
    assert not same_town("Zürich", "Bern")
    assert not same_town("", "")


@pytest.fixture
def db(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(db_session, "engine", engine)
    monkeypatch.setattr(db_session, "SessionLocal", sessionmaker(bind=engine, autoflush=False, autocommit=False))


def _job(title, company, location, source="jobs.ch"):
    return ScrapedJob(title=title, company=company, location=location, description="x",
                      url=f"https://example.com/{source}/{company}", source=source)


def test_a_second_spelling_of_the_employer_is_the_same_job(db):
    first, created = get_or_create_job(_job("Media Sales Manager", "APG|SGA AG", "Zürich"))
    assert created
    again, created = get_or_create_job(_job("Media Sales Manager", "APG", "Zurich, Zurich, Switzerland", "linkedin"))
    assert not created and again.id == first.id
    assert is_exact_duplicate("Media Sales Manager", "Allgemeine Plakat Gesellschaft", "Zürich")


@pytest.mark.parametrize(("title", "company", "location"), [
    ("Media Sales Manager", "Swiss Life", "Zürich"),      # another employer
    ("Media Sales Manager", "APG", "Bern"),               # another town
    ("Senior Media Sales Manager", "APG", "Zürich"),      # another title
])
def test_a_real_second_job_is_kept(db, title, company, location):
    get_or_create_job(_job("Media Sales Manager", "APG|SGA AG", "Zürich"))
    assert not is_exact_duplicate(title, company, location)
    _, created = get_or_create_job(_job(title, company, location))
    assert created
