"""Scoring and ranking with a plain-English explanation for every number.

score (0-100) = 50 x must-have coverage
              + 15 x nice-to-have coverage
              + 25 x text similarity (TF-IDF cosine, scaled so 0.3 or more counts as full)
              + 10 x experience fit (years / required, capped at 1)

Anyone missing a must-have is flagged, never silently dropped, so a recruiter
can still decide. Contact details and demographic words are removed before the
text similarity step.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .parse import JobDescription, Resume, parse_jd, parse_resume, redact

WEIGHTS = {"must": 50, "nice": 15, "similarity": 25, "experience": 10}
SIM_FULL = 0.3


@dataclass
class Match:
    name: str
    score: float
    verdict: str
    must_matched: list[str]
    must_missing: list[str]
    nice_matched: list[str]
    nice_missing: list[str]
    similarity: float
    years: float
    years_required: float | None
    parts: dict[str, float]
    evidence: dict[str, str]
    redacted: int

    def to_dict(self) -> dict:
        return dict(self.__dict__)

    def summary(self) -> str:
        bits = [f"{len(self.must_matched)}/{len(self.must_matched) + len(self.must_missing)} must-haves"]
        if self.must_missing:
            bits.append("missing " + ", ".join(self.must_missing))
        if self.years_required:
            bits.append(f"{self.years:g} of {self.years_required:g}+ years")
        return "; ".join(bits)


def _verdict(score: float, missing: list[str]) -> str:
    if missing:
        return "missing must-haves"
    if score >= 75:
        return "strong"
    if score >= 55:
        return "possible"
    return "weak"


def _similarities(jd: JobDescription, resumes: list[Resume]) -> tuple[list[float], list[int]]:
    jd_clean, _ = redact(jd.text)
    cleaned = [redact(r.text) for r in resumes]
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english", min_df=1)
    m = vec.fit_transform([jd_clean] + [c for c, _ in cleaned])
    sims = cosine_similarity(m[0], m[1:]).ravel().tolist()
    return sims, [n for _, n in cleaned]


def _score_one(jd: JobDescription, r: Resume, sim: float, redacted: int) -> Match:
    must = sorted(jd.must)
    nice = sorted(jd.nice)
    mm = [s for s in must if s in r.skills]
    nm = [s for s in nice if s in r.skills]
    must_cov = len(mm) / len(must) if must else 1.0
    nice_cov = len(nm) / len(nice) if nice else 1.0
    sim_part = min(1.0, sim / SIM_FULL)
    exp = min(1.0, r.years / jd.min_years) if jd.min_years else 1.0
    parts = {
        "must": round(WEIGHTS["must"] * must_cov, 1),
        "nice": round(WEIGHTS["nice"] * nice_cov, 1),
        "similarity": round(WEIGHTS["similarity"] * sim_part, 1),
        "experience": round(WEIGHTS["experience"] * exp, 1),
    }
    score = round(sum(parts.values()), 1)
    missing = [s for s in must if s not in r.skills]
    return Match(
        name=r.name, score=score, verdict=_verdict(score, missing),
        must_matched=mm, must_missing=missing,
        nice_matched=nm, nice_missing=[s for s in nice if s not in r.skills],
        similarity=round(sim, 3), years=r.years, years_required=jd.min_years,
        parts=parts, evidence={s: r.skills[s][0] for s in mm + nm}, redacted=redacted,
    )


def rank(jd_text: str, resumes: dict[str, str], today: date | None = None) -> list[Match]:
    """Score every resume against one job description, best first.

    Ties are broken by must-have count, then by name so the order is stable.
    """
    if not resumes:
        return []
    jd = parse_jd(jd_text)
    parsed = [parse_resume(text, name, today) for name, text in resumes.items()]
    sims, redacted = _similarities(jd, parsed)
    results = [_score_one(jd, r, s, n) for r, s, n in zip(parsed, sims, redacted)]
    results.sort(key=lambda m: (-m.score, -len(m.must_matched), m.name))
    return results


def match(jd_text: str, resume_text: str, today: date | None = None) -> Match:
    return rank(jd_text, {"resume": resume_text}, today)[0]
