"""Shortlist reports: Markdown for people, CSV for spreadsheets, JSON for tools."""

from __future__ import annotations

import csv
import io
import json

from .score import WEIGHTS, Match


def to_markdown(results: list[Match], title: str = "", top: int | None = None) -> str:
    rows = results[:top] if top else results
    out = [f"# Shortlist{': ' + title if title else ''}", "",
           f"Score = {WEIGHTS['must']} must-haves + {WEIGHTS['nice']} nice-to-haves + "
           f"{WEIGHTS['similarity']} text similarity + {WEIGHTS['experience']} experience.", "",
           "| # | Candidate | Score | Verdict | Must-haves | Missing | Years |",
           "|---|---|---|---|---|---|---|"]
    for i, m in enumerate(rows, 1):
        total = len(m.must_matched) + len(m.must_missing)
        yrs = f"{m.years:g}" + (f" / {m.years_required:g}+" if m.years_required else "")
        out.append(f"| {i} | {m.name} | {m.score:g} | {m.verdict} | {len(m.must_matched)}/{total} | "
                   f"{', '.join(m.must_missing) or '-'} | {yrs} |")
    out.append("")
    for m in rows:
        out.append(f"## {m.name}: {m.score:g} ({m.verdict})")
        out.append("")
        out.append(f"- Score parts: " + ", ".join(f"{k} {v:g}" for k, v in m.parts.items()))
        if m.nice_matched:
            out.append(f"- Nice-to-haves: {', '.join(m.nice_matched)}")
        for skill, snippet in list(m.evidence.items())[:5]:
            out.append(f"- {skill}: \"{snippet}\"")
        out.append("")
    return "\n".join(out)


def to_csv(results: list[Match]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["rank", "candidate", "score", "verdict", "must_matched", "must_missing",
                "nice_matched", "years", "years_required", "similarity"])
    for i, m in enumerate(results, 1):
        w.writerow([i, m.name, m.score, m.verdict, ";".join(m.must_matched), ";".join(m.must_missing),
                    ";".join(m.nice_matched), m.years, m.years_required or "", m.similarity])
    return buf.getvalue()


def to_json(results: list[Match]) -> str:
    return json.dumps([m.to_dict() for m in results], indent=2)
