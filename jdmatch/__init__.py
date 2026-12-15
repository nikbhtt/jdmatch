"""jdmatch: explainable resume-to-job-description matching."""

from .skills import extract_skills
from .parse import parse_jd, parse_resume
from .score import match, rank

__all__ = ["extract_skills", "parse_jd", "parse_resume", "match", "rank"]
__version__ = "0.1.0"
