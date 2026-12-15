from datetime import date

from jdmatch.parse import experience_years, parse_jd, redact

TODAY = date(2026, 12, 1)


def test_jd_sections_split_must_and_nice(jd_text):
    jd = parse_jd(jd_text)
    assert {"Python", "SQL", "PySpark", "Apache Airflow", "Snowflake", "Docker"} <= set(jd.must)
    assert {"dbt", "AWS", "Apache Kafka", "Data quality"} <= set(jd.nice)
    assert not set(jd.must) & set(jd.nice)
    assert jd.min_years == 3


def test_inline_a_plus_moves_a_requirement_to_nice():
    jd = parse_jd("Requirements:\n- Python\n- Terraform is a plus\n")
    assert "Python" in jd.must and "Terraform" in jd.nice


def test_skills_only_in_duties_are_never_must_haves():
    jd = parse_jd("Responsibilities:\n- Maintain Kafka topics\nRequirements:\n- Python\n")
    assert set(jd.must) == {"Python"} and "Apache Kafka" in jd.nice


def test_overlapping_jobs_are_not_double_counted():
    text = "A (Jan 2018 - Dec 2019)\nB (Jun 2019 - Jun 2020)\nC (2022 - Present)"
    years, periods = experience_years(text, TODAY)
    # 2018-01..2020-06 = 29 months, 2022-01..2026-12 = 59 months
    assert years == round(88 / 12, 1)
    assert len(periods) == 2


def test_numeric_month_ranges_and_fallback_to_stated_years():
    assert experience_years("Analyst 03/2020 - 03/2023", TODAY)[0] == 3.0
    assert experience_years("Over 6+ years of experience in data", TODAY)[0] == 6.0
    assert experience_years("no dates here", TODAY)[0] == 0.0


def test_redaction_removes_contact_and_demographics_but_keeps_years():
    text = "Sara N.\nsara@example.com +44 20 7946 0958\nGender: female, married\n2017 - 2023 at Acme"
    clean, n = redact(text)
    for gone in ("Sara", "sara@", "7946", "female", "married"):
        assert gone not in clean
    assert "2017 - 2023" in clean and n >= 5
