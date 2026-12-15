# jdmatch

[![CI](https://github.com/nikbhtt/jdmatch/actions/workflows/ci.yml/badge.svg)](https://github.com/nikbhtt/jdmatch/actions/workflows/ci.yml)

Rank a pile of resumes against a job description and get a shortlist that
explains itself: which must-have skills each candidate has (with the line that
proves it), what is missing, years of experience against the bar, and how the
score was built. Names, contact details and demographic words are removed
before any text comparison.

## The problem

A small company or a recruiter posts one role and gets 150 resumes. Reading all
of them takes days, so people skim, and skimming is where good candidates get
lost and bias creeps in. Off-the-shelf "AI screening" tools usually give a
single number with no reason behind it, which nobody can check or defend.

## What jdmatch does

1. **Reads the job description.** Skills under *Requirements* / *Must have* become
   must-haves; skills under *Nice to have* / *Preferred*, or marked "is a plus",
   become nice-to-haves; skills only mentioned in the duties never become
   must-haves. It also picks up the minimum years ("3+ years").
2. **Reads each resume.** A taxonomy of about 70 skills with aliases
   (k8s = Kubernetes, Postgres = PostgreSQL, sklearn = scikit-learn) finds skills
   and keeps a short evidence snippet for each. Years of experience come from the
   date ranges of each role, with overlapping jobs merged so they are not counted
   twice.
3. **Scores, and shows the working:**

   | Part | Weight | How |
   |---|---|---|
   | Must-haves | 50 | share of must-have skills found |
   | Nice-to-haves | 15 | share of nice-to-have skills found |
   | Text similarity | 25 | TF-IDF cosine between JD and resume, full marks at 0.3 |
   | Experience | 10 | years / required years, capped at 1 |

4. **Flags, never hides.** Anyone missing a must-have is labelled
   `missing must-haves` and still listed, so a person makes the final call.

## Fairness by design

Before the text similarity step jdmatch removes the name line, emails, phone
numbers, links, dates of birth and words such as gender, pronouns, marital
status, age, nationality and religion. The example set includes `sara_n`, a copy
of `asha_k`'s resume with a different name, no contact details and a line of
gender, marital status and date of birth. Both get exactly the same score, and
CI fails if that ever changes.

This removes the obvious signals. It does not make any ranking tool unbiased on
its own (for example, career gaps still lower the years of experience), so the
output is a shortlist for a human, not a decision.

## Quick start

```bash
pip install -e ".[dev]"
pytest -q                                   # 22 tests
jdmatch rank --jd examples/jd_data_engineer.md examples/resumes --top 5
jdmatch rank --jd examples/jd_data_engineer.md examples/resumes --format csv > shortlist.csv
```

API:

```bash
pip install -e ".[api]"
uvicorn jdmatch.app:app
# POST /rank {"job_description": "...", "resumes": {"id": "text", ...}, "top": 10}
```

## Example output

From `examples/shortlist.md` (8 fictional resumes for a data engineer role):

| # | Candidate | Score | Verdict | Must-haves | Missing |
|---|---|---|---|---|---|
| 1 | asha_k | 84.3 | strong | 7/7 | - |
| 2 | sara_n | 84.3 | strong | 7/7 | - |
| 3 | li_w | 73.3 | possible | 7/7 | - |
| 4 | rahul_m | 70 | possible | 7/7 | - |
| 5 | priya_r | 51.7 | missing must-haves | 4/7 | ETL, PySpark, Snowflake |
| 6 | meera_s | 50.4 | missing must-haves | 5/7 | Apache Airflow, Snowflake |
| 7 | john_d | 25.6 | missing must-haves | 2/7 | 5 skills |
| 8 | omar_f | 18.5 | missing must-haves | 1/7 | 6 skills |

Each candidate then gets a section with the score parts and the resume lines
that show each skill.

## Design choices

- **Rules for skills, statistics for the rest.** A skill list with aliases is
  predictable and easy to correct; TF-IDF similarity catches the overall fit
  that a list misses. Both are fast, run offline and need no API key, so resumes
  never leave the machine.
- **Evidence for every skill.** A recruiter can check any claim in seconds.
- **Short names are case-sensitive.** "Go" and "R" only count when written that
  way, so "go the extra mile" does not make someone a Go developer, and "Java" is
  never found inside "JavaScript".
- **Deterministic.** Same input, same order; ties are broken by must-haves, then
  name. `--today` pins "Present" for reproducible experience totals.

## Layout

```
jdmatch/
  skills.py   taxonomy, aliases, extraction with evidence
  parse.py    JD sections, resume experience, redaction
  score.py    scoring, verdicts, ranking
  report.py   Markdown, CSV, JSON
  cli.py      jdmatch rank
  app.py      FastAPI /rank
examples/     job description, 8 fictional resumes, generated shortlist
tests/        skills, parsing, scoring, CLI and API
```

## Limits

- Text and Markdown resumes only; PDFs need converting first (for example with pdfplumber).
- English only, and the taxonomy leans towards data, software and AI roles. Adding a
  skill is one line in `skills.py`.

MIT licence. Built by Nikhil Bhatt as an open-source portfolio project. All names
and resumes in `examples/` are fictional.
