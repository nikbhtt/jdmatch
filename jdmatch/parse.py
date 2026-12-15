"""Parse job descriptions and resumes into structured facts.

Job description: which skills are must-haves, which are nice-to-haves, and the
minimum years of experience. Resume: skills with evidence, and total years of
experience worked out from the date ranges of each role (overlaps merged, so
two jobs at once are not counted twice).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .skills import extract_skills

MUST_HEADINGS = ("requirement", "must have", "must-have", "required", "what you'll need",
                 "what you will need", "qualifications", "you have", "essential")
NICE_HEADINGS = ("nice to have", "nice-to-have", "preferred", "bonus", "plus", "desirable",
                 "good to have")
OTHER_HEADINGS = ("responsibilit", "what you'll do", "what you will do", "about", "role",
                  "benefits", "we offer", "the job", "duties")
NICE_INLINE = re.compile(r"\b(nice to have|a plus|is a plus|preferred|bonus|desirable|good to have)\b", re.I)

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_POINT = rf"(?:{_MON}\s+(\d{{4}})|(\d{{1,2}})/(\d{{4}})|(\d{{4}}))"
RANGE = re.compile(rf"{_POINT}\s*(?:-|–|—|to)\s*(?:{_POINT}|(present|current|now|today))", re.I)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:years|yrs)", re.I)

REDACT = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), " "),
    # phone numbers: 10+ digits, so year ranges like "2017 - 2023" are left alone
    (re.compile(r"\+?\d[\d\s().-]{8,}\d"), lambda m: " " if sum(c.isdigit() for c in m.group()) >= 10 else m.group()),
    (re.compile(r"https?://\S+|www\.\S+"), " "),
    (re.compile(r"\b(?:date of birth|dob|born)\W*\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}", re.I), " "),
    (re.compile(r"\b(he|she|him|her|his|hers|they|them|pronouns|male|female|married|single|"
                r"age|aged|dob|date of birth|nationality|religion|gender|marital status)\b", re.I), " "),
]


def _name_line(text: str) -> tuple[str, int]:
    """Blank out the first line when it looks like a name (short, no digits)."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if ln.strip():
            words = ln.split()
            if len(words) <= 4 and not any(ch.isdigit() for ch in ln) and "@" not in ln:
                lines[i] = ""
                return "\n".join(lines), 1
            break
    return text, 0


def redact(text: str) -> tuple[str, int]:
    """Remove contact details and demographic words before any text similarity.

    These carry no information about whether someone can do the job, and leaving
    them in lets the model pick up on them. Returns (clean text, items removed).
    """
    text, n = _name_line(text)
    for rx, repl in REDACT:
        new, k = rx.subn(repl, text)
        n += k if not callable(repl) else sum(1 for m in rx.finditer(text) if repl(m) != m.group())
        text = new
    return text, n


def _heading_kind(line: str) -> str | None:
    if line.lstrip().startswith(("-", "\u2022", "* ", "+ ")) or re.match(r"\s*\d+[.)]\s", line):
        return None  # list items are content, not headings
    s = line.strip().strip("#*:").strip().lower()
    if not s or len(s) > 60:
        return None
    if not (line.rstrip().endswith(":") or line.lstrip().startswith("#") or len(s.split()) <= 5):
        return None
    if any(h in s for h in NICE_HEADINGS):
        return "nice"
    if any(h in s for h in MUST_HEADINGS):
        return "must"
    if any(h in s for h in OTHER_HEADINGS):
        return "other"
    return None


@dataclass
class JobDescription:
    text: str
    must: dict[str, list[str]]
    nice: dict[str, list[str]]
    min_years: float | None
    title: str = ""


def parse_jd(text: str) -> JobDescription:
    section = "other"
    must: dict[str, list[str]] = {}
    nice: dict[str, list[str]] = {}
    mentioned: dict[str, list[str]] = {}
    min_years = None
    for line in text.splitlines():
        kind = _heading_kind(line)
        if kind:
            section = kind
            continue
        skills = extract_skills(line)
        if not skills and not YEARS.search(line):
            continue
        bucket = section
        if bucket == "must" and NICE_INLINE.search(line):
            bucket = "nice"
        target = {"must": must, "nice": nice}.get(bucket, mentioned)
        for k, v in skills.items():
            target.setdefault(k, []).extend(v)
        if section == "must" and min_years is None:
            m = YEARS.search(line)
            if m:
                min_years = float(m.group(1))
    # skills named only in the duties count as nice-to-have, never as must-have
    for k, v in mentioned.items():
        if k not in must:
            nice.setdefault(k, v)
    for k in list(nice):
        if k in must:
            del nice[k]
    title = next((ln.strip("# ").strip() for ln in text.splitlines() if ln.strip()), "")
    return JobDescription(text=text, must=must, nice=nice, min_years=min_years, title=title[:80])


@dataclass
class Resume:
    name: str
    text: str
    skills: dict[str, list[str]]
    years: float
    periods: list[tuple[str, str]] = field(default_factory=list)


def _point(groups: tuple, today: date) -> date | None:
    mon, yr, mm, yr2, yr3 = groups
    if yr:
        return date(int(yr), MONTHS[mon[:3].lower()], 1)
    if yr2:
        return date(int(yr2), max(1, min(12, int(mm))), 1)
    if yr3:
        return date(int(yr3), 1, 1)
    return None


def experience_years(text: str, today: date | None = None) -> tuple[float, list[tuple[str, str]]]:
    today = today or date.today()
    spans = []
    for m in RANGE.finditer(text):
        g = m.groups()
        start = _point(g[0:5], today)
        end = today if g[10] else _point(g[5:10], today)
        if start and end and start <= end <= today and start.year >= 1970:
            spans.append((start, end))
    if not spans:
        m = YEARS.search(text)
        return (float(m.group(1)) if m else 0.0), []
    spans.sort()
    merged = [list(spans[0])]
    for s, e in spans[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    months = sum((e.year - s.year) * 12 + e.month - s.month for s, e in merged)
    return round(months / 12, 1), [(s.isoformat()[:7], e.isoformat()[:7]) for s, e in merged]


def parse_resume(text: str, name: str = "resume", today: date | None = None) -> Resume:
    years, periods = experience_years(text, today)
    return Resume(name=name, text=text, skills=extract_skills(text), years=years, periods=periods)
