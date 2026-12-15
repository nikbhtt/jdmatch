from jdmatch.skills import extract_skills


def names(text):
    return set(extract_skills(text))


def test_aliases_map_to_one_canonical_skill():
    assert {"Kubernetes", "PostgreSQL", "scikit-learn", "Go"} <= names("k8s, Postgres, sklearn, golang")


def test_symbol_heavy_names_match_exactly():
    found = names("C++ and C# services, some .NET")
    assert {"C++", "C#", ".NET"} <= found
    assert "R" not in found


def test_java_is_not_found_inside_javascript():
    assert names("JavaScript and TypeScript apps") == {"JavaScript", "TypeScript"}


def test_short_names_need_the_right_case():
    assert "Go" not in names("happy to go the extra mile")
    assert "R" not in names("r&d team, regression")
    assert {"Go", "R"} <= names("Wrote services in Go and models in R.")


def test_pyspark_alone_does_not_also_count_as_spark():
    assert "Apache Spark" not in names("Batch jobs in PySpark")
    assert "Apache Spark" in names("Spark streaming and PySpark")


def test_evidence_snippets_show_where_the_skill_was_found():
    ev = extract_skills("Five years building Airflow DAGs for finance teams")
    assert "Airflow" in ev["Apache Airflow"][0]
