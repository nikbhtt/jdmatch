from jdmatch.score import match, rank

from .conftest import TODAY


def test_example_ranking_puts_qualified_candidates_first(jd_text, resumes):
    results = rank(jd_text, resumes, TODAY)
    order = [m.name for m in results]
    assert set(order[:2]) == {"asha_k", "sara_n"}
    assert order[-2:] == ["john_d", "omar_f"]
    top = results[0]
    assert top.verdict == "strong" and top.must_missing == []


def test_demographic_details_do_not_change_the_score(jd_text, resumes):
    # sara_n is asha_k's resume with a different name, no contact details and a
    # line of gender, marital status and date of birth
    by = {m.name: m for m in rank(jd_text, resumes, TODAY)}
    assert by["sara_n"].score == by["asha_k"].score


def test_missing_must_haves_are_flagged_not_hidden(jd_text, resumes):
    by = {m.name: m for m in rank(jd_text, resumes, TODAY)}
    assert by["meera_s"].verdict == "missing must-haves"
    assert set(by["meera_s"].must_missing) == {"Apache Airflow", "Snowflake"}
    assert "meera_s" in by


def test_score_parts_add_up_and_stay_in_range(jd_text, resumes):
    for m in rank(jd_text, resumes, TODAY):
        assert 0 <= m.score <= 100
        assert abs(sum(m.parts.values()) - m.score) < 0.2


def test_experience_below_the_bar_lowers_only_that_part():
    jd = "Requirements:\n- 5+ years of Python\n"
    junior = match(jd, "Python developer (Jan 2025 - Present)", TODAY)
    senior = match(jd, "Python developer (Jan 2015 - Present)", TODAY)
    assert junior.parts["must"] == senior.parts["must"] == 50
    assert junior.parts["experience"] < senior.parts["experience"] == 10


def test_every_matched_skill_has_evidence(jd_text, resumes):
    for m in rank(jd_text, resumes, TODAY):
        assert set(m.evidence) == set(m.must_matched) | set(m.nice_matched)


def test_ranking_is_stable_and_empty_input_is_safe(jd_text, resumes):
    a = [m.name for m in rank(jd_text, resumes, TODAY)]
    b = [m.name for m in rank(jd_text, dict(reversed(list(resumes.items()))), TODAY)]
    assert a == b
    assert rank(jd_text, {}, TODAY) == []
