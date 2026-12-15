"""FastAPI endpoint: POST /rank with a job description and resumes as text."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .score import rank

MAX_RESUMES = 200
MAX_CHARS = 50_000


class RankRequest(BaseModel):
    job_description: str = Field(min_length=20, max_length=MAX_CHARS)
    resumes: dict[str, str] = Field(description="candidate id -> resume text")
    top: int | None = Field(default=None, ge=1, le=MAX_RESUMES)


def create_app() -> FastAPI:
    app = FastAPI(title="jdmatch", version="0.1.0")

    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    @app.post("/rank")
    def rank_endpoint(req: RankRequest):
        if not req.resumes:
            raise HTTPException(400, "send at least one resume")
        if len(req.resumes) > MAX_RESUMES:
            raise HTTPException(413, f"at most {MAX_RESUMES} resumes per request")
        if any(len(t) > MAX_CHARS for t in req.resumes.values()):
            raise HTTPException(413, f"each resume must be under {MAX_CHARS} characters")
        results = rank(req.job_description, req.resumes)
        results = results[: req.top] if req.top else results
        return {"results": [m.to_dict() for m in results]}

    return app


app = create_app()
