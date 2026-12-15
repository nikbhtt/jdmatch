"""Skill taxonomy and extraction.

Each canonical skill has aliases, so "k8s", "kubernetes" and "K8S" all count as
Kubernetes, and "Postgres" counts as PostgreSQL. Matching is on word boundaries
and handles names with symbols such as C++, C#, .NET and Node.js.
"""

from __future__ import annotations

import re

# canonical name -> aliases (lower case). The canonical name itself always matches.
TAXONOMY: dict[str, list[str]] = {
    # languages
    "Python": ["python3", "py"],
    "SQL": ["t-sql", "tsql", "pl/sql", "plsql", "ansi sql"],
    "Java": [],
    "Scala": [],
    "Go": ["golang"],
    "JavaScript": ["js", "ecmascript"],
    "TypeScript": ["ts"],
    "C++": ["cpp"],
    "C#": ["csharp", "c sharp"],
    ".NET": ["dotnet", "asp.net"],
    "R": [],
    "Bash": ["shell scripting", "shell script"],
    # data
    "pandas": [],
    "NumPy": ["numpy"],
    "PySpark": ["spark sql"],
    "Apache Spark": ["spark"],
    "Apache Kafka": ["kafka"],
    "Apache Airflow": ["airflow"],
    "dbt": ["data build tool"],
    "Snowflake": [],
    "Databricks": [],
    "BigQuery": ["big query"],
    "Redshift": [],
    "PostgreSQL": ["postgres", "psql"],
    "MySQL": [],
    "MongoDB": ["mongo"],
    "Redis": [],
    "DuckDB": [],
    "ETL": ["elt", "data pipelines", "data pipeline", "pipelines", "pipeline", "data loads", "daily loads"],
    "Data modeling": ["data modelling", "dimensional modeling", "star schema"],
    "Data quality": ["data validation"],
    "Power BI": ["powerbi"],
    "Tableau": [],
    "Excel": ["ms excel", "microsoft excel"],
    # ML / AI
    "Machine learning": ["ml"],
    "scikit-learn": ["sklearn", "scikit learn"],
    "PyTorch": ["torch"],
    "TensorFlow": ["keras"],
    "NLP": ["natural language processing"],
    "LLM": ["llms", "large language models", "large language model", "gpt", "openai api"],
    "RAG": ["retrieval augmented generation", "retrieval-augmented generation"],
    "LangChain": [],
    "Vector databases": ["vector database", "pinecone", "faiss", "pgvector", "chroma"],
    "MLOps": ["mlflow"],
    "Computer vision": ["opencv"],
    "Time series forecasting": ["forecasting", "time series"],
    "Statistics": ["statistical analysis", "a/b testing"],
    # engineering
    "FastAPI": [],
    "Django": [],
    "Flask": [],
    "REST APIs": ["rest api", "restful", "rest", "api development"],
    "GraphQL": [],
    "Docker": ["containers", "containerization"],
    "Kubernetes": ["k8s"],
    "Terraform": ["infrastructure as code", "iac"],
    "CI/CD": ["github actions", "gitlab ci", "jenkins", "continuous integration"],
    "Git": ["github", "gitlab"],
    "Linux": ["unix"],
    "pytest": ["unit testing", "unit tests"],
    # cloud
    "AWS": ["amazon web services", "s3", "lambda", "glue", "ec2"],
    "Azure": ["microsoft azure", "adls", "azure data factory"],
    "GCP": ["google cloud", "google cloud platform"],
    # security
    "Application security": ["appsec", "owasp"],
    "IAM": ["identity and access management"],
    "SIEM": ["splunk", "sentinel"],
    # ways of working
    "Agile": ["scrum", "kanban"],
    "Stakeholder management": ["stakeholder communication", "client communication"],
}

# Single letters and two-letter aliases are matched case-sensitively, so the
# word "go" in "go-to person" or "r" in a bullet does not count as a skill.
_CASE_SENSITIVE = {"R": ["R"], "Go": ["Go", "Golang", "golang"], "ts": [], "js": [], "py": [], "ml": ["ML"]}


def _pattern(term: str) -> str:
    # (?<![\w+#.]) and (?![\w+#]) act as word boundaries that also respect
    # symbol-heavy names like C++ and C#.
    return r"(?<![\w+#.])" + re.escape(term) + r"(?![\w+#]|\.\w)"


def _compile() -> list[tuple[str, re.Pattern]]:
    compiled = []
    for canon, aliases in TAXONOMY.items():
        if canon in ("R", "Go"):
            terms = _CASE_SENSITIVE[canon]
            compiled.append((canon, re.compile("|".join(_pattern(t) for t in terms))))
            continue
        terms = [canon.lower()] + [a for a in aliases if a not in ("ml", "py", "js", "ts")]
        rx = re.compile("|".join(_pattern(t) for t in sorted(terms, key=len, reverse=True)), re.I)
        compiled.append((canon, rx))
        short = [a for a in aliases if a in ("ml", "py", "js", "ts")]
        if short:
            compiled.append((canon, re.compile("|".join(_pattern(s.upper()) for s in short))))
    return compiled


_COMPILED = _compile()
# "Spark SQL" is listed under PySpark; plain "Spark" (not followed by SQL) is
# Apache Spark. "PySpark" never matches "spark" thanks to the boundaries above.
_COMPILED = [(c, re.compile(r"(?<![\w+#.])spark(?!\s+sql)(?![\w+#])", re.I)) if c == "Apache Spark" else (c, rx)
             for c, rx in _COMPILED]


def extract_skills(text: str) -> dict[str, list[str]]:
    """Return {canonical skill: [short evidence snippets]} found in ``text``."""
    found: dict[str, list[str]] = {}
    for canon, rx in _COMPILED:
        for m in rx.finditer(text):
            start = max(0, m.start() - 40)
            end = min(len(text), m.end() + 40)
            snippet = " ".join(text[start:end].split())
            found.setdefault(canon, [])
            if len(found[canon]) < 3 and snippet not in found[canon]:
                found[canon].append(snippet)
    return found
