"""jdmatch rank --jd JD.md RESUME_DIR_OR_FILES... [--top N] [--format md|csv|json] [--min-score S]"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .report import to_csv, to_json, to_markdown
from .score import rank

TEXT_SUFFIXES = {".txt", ".md"}


def _collect(paths: list[str]) -> dict[str, str]:
    files: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            files += sorted(f for f in p.iterdir() if f.suffix.lower() in TEXT_SUFFIXES)
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(p)
    return {f.stem: f.read_text(encoding="utf-8", errors="replace") for f in files}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="jdmatch", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rank", help="rank resumes against a job description")
    r.add_argument("--jd", required=True)
    r.add_argument("resumes", nargs="+")
    r.add_argument("--top", type=int)
    r.add_argument("--format", choices=["md", "csv", "json"], default="md")
    r.add_argument("--out")
    r.add_argument("--today", help="YYYY-MM-DD, for reproducible experience totals")
    args = ap.parse_args(argv)

    try:
        jd = Path(args.jd).read_text(encoding="utf-8")
        resumes = _collect(args.resumes)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not resumes:
        print("error: no .txt or .md resumes found", file=sys.stderr)
        return 2
    today = date.fromisoformat(args.today) if args.today else None
    results = rank(jd, resumes, today)
    text = {"md": lambda: to_markdown(results, jd.splitlines()[0].strip("# "), args.top),
            "csv": lambda: to_csv(results[: args.top] if args.top else results),
            "json": lambda: to_json(results[: args.top] if args.top else results)}[args.format]()
    if args.out:
        Path(args.out).write_text(text + ("" if text.endswith("\n") else "\n"), encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
