from datetime import date
from pathlib import Path

import pytest

EX = Path(__file__).resolve().parents[1] / "examples"
TODAY = date(2026, 12, 1)


@pytest.fixture
def jd_text():
    return (EX / "jd_data_engineer.md").read_text()


@pytest.fixture
def resumes():
    return {p.stem: p.read_text() for p in sorted((EX / "resumes").glob("*.txt"))}
