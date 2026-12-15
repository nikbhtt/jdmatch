import csv
import io
import json

from fastapi.testclient import TestClient

from jdmatch.app import create_app
from jdmatch.cli import main

from .conftest import EX


def test_cli_writes_markdown_csv_and_json(tmp_path, capsys):
    args = ["rank", "--jd", str(EX / "jd_data_engineer.md"), str(EX / "resumes"), "--today", "2026-12-01"]
    assert main(args + ["--format", "md", "--top", "3"]) == 0
    md = capsys.readouterr().out
    assert "| 1 |" in md and "| 4 |" not in md
    assert main(args + ["--format", "csv"]) == 0
    rows = list(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert len(rows) == 8 and rows[-1]["candidate"] == "omar_f"
    out = tmp_path / "r.json"
    assert main(args + ["--format", "json", "--out", str(out)]) == 0
    assert json.loads(out.read_text())[0]["verdict"] == "strong"


def test_cli_reports_missing_files():
    assert main(["rank", "--jd", "nope.md", "x"]) == 2


def test_api_ranks_and_validates(jd_text, resumes):
    client = TestClient(create_app())
    r = client.post("/rank", json={"job_description": jd_text, "resumes": resumes, "top": 2})
    assert r.status_code == 200
    assert len(r.json()["results"]) == 2
    assert client.post("/rank", json={"job_description": jd_text, "resumes": {}}).status_code == 400
    assert client.post("/rank", json={"job_description": "short", "resumes": resumes}).status_code == 422
