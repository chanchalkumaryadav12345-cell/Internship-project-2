from dataclasses import dataclass
import re

# Easily extensible categorized skill catalog:
# Category -> {Canonical Skill Name: [match aliases]}
SKILL_DICTIONARY: dict[str, dict[str, list[str]]] = {
    "Programming Languages": {
        "Python": ["python", "python3"],
        "Java": ["java"],
        "C": ["c"],
        "C++": ["c++", "cpp"],
        "C#": ["c#", "c-sharp", "csharp"],
        "JavaScript": ["javascript", "js", "es6"],
        "TypeScript": ["typescript", "ts"],
        "Go": ["go", "golang"],
        "Rust": ["rust"],
        "Kotlin": ["kotlin"],
        "Swift": ["swift"],
        "PHP": ["php"],
        "Ruby": ["ruby"],
        "R": ["r"],
        "Scala": ["scala"],
        "SQL": ["sql"],
        "Bash": ["bash", "shell scripting"],
    },
    "Web Technologies": {
        "HTML": ["html", "html5"],
        "CSS": ["css", "css3"],
        "React": ["react", "react.js", "reactjs"],
        "Angular": ["angular", "angularjs"],
        "Vue.js": ["vue", "vue.js", "vuejs"],
        "Next.js": ["next.js", "nextjs"],
        "Node.js": ["node.js", "nodejs"],
        "Express.js": ["express", "express.js", "expressjs"],
        "Flask": ["flask"],
        "Django": ["django"],
        "FastAPI": ["fastapi"],
        "Bootstrap": ["bootstrap", "bootstrap 5"],
        "Tailwind CSS": ["tailwind", "tailwind css", "tailwindcss"],
        "REST API": ["rest api", "restful api", "rest apis"],
        "GraphQL": ["graphql"],
    },
    "Databases": {
        "MySQL": ["mysql"],
        "PostgreSQL": ["postgresql", "postgres"],
        "MongoDB": ["mongodb", "mongo"],
        "SQLite": ["sqlite", "sqlite3"],
        "Redis": ["redis"],
        "Oracle": ["oracle db", "oracle database", "pl/sql"],
        "Cassandra": ["cassandra"],
        "Firebase": ["firebase", "firestore"],
    },
    "Tools": {
        "Git": ["git"],
        "GitHub": ["github"],
        "GitLab": ["gitlab"],
        "Docker": ["docker"],
        "Kubernetes": ["kubernetes", "k8s"],
        "VS Code": ["vs code", "vscode", "visual studio code"],
        "Linux": ["linux", "ubuntu"],
        "Postman": ["postman"],
        "Jenkins": ["jenkins"],
        "AWS": ["aws", "amazon web services"],
        "Azure": ["azure", "microsoft azure"],
        "GCP": ["gcp", "google cloud", "google cloud platform"],
        "Jira": ["jira"],
        "CI/CD": ["ci/cd", "cicd"],
    },
    "AI / ML": {
        "Machine Learning": ["machine learning", "ml"],
        "Deep Learning": ["deep learning", "dl"],
        "NLP": ["nlp", "natural language processing"],
        "Computer Vision": ["computer vision"],
        "TensorFlow": ["tensorflow"],
        "PyTorch": ["pytorch"],
        "Keras": ["keras"],
        "Scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
        "spaCy": ["spacy"],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "OpenCV": ["opencv"],
        "LangChain": ["langchain"],
        "LLM": ["llm", "llms", "large language models"],
    },
}

# Short/ambiguous tokens that require strict case-sensitive matching
CASE_SENSITIVE_ALIASES = {"c", "r", "go"}


@dataclass(frozen=True)
class ExtractedSkill:
    name: str
    category: str


def _compile_alias_pattern(alias: str) -> re.Pattern:
    escaped = re.escape(alias)
    # Allow flexible whitespace inside multi-word phrases
    escaped = escaped.replace(r"\ ", r"\s+")
    flags = 0 if alias.lower() in CASE_SENSITIVE_ALIASES else re.IGNORECASE
    if alias.lower() in CASE_SENSITIVE_ALIASES:
        # Match exact uppercase token ("C", "R", "Go") bounded away from +, #, ., or letters
        token = alias.upper() if alias.lower() in {"c", "r"} else "Go"
        return re.compile(
            rf"(?<![A-Za-z0-9_+#./]){re.escape(token)}(?![A-Za-z0-9_+#./])",
            flags,
        )
    return re.compile(
        rf"(?<![A-Za-z0-9_+#]){escaped}(?![A-Za-z0-9_+#])",
        flags,
    )


_COMPILED_PATTERNS: list[tuple[str, str, list[re.Pattern]]] = [
    (
        category,
        canonical_name,
        [_compile_alias_pattern(alias) for alias in aliases],
    )
    for category, skills_map in SKILL_DICTIONARY.items()
    for canonical_name, aliases in skills_map.items()
]


def extract_skills(text: str) -> list[ExtractedSkill]:
    """Extract categorized technical skills using phrase-aware boundary matching."""
    if not text or not text.strip():
        return []

    found: list[ExtractedSkill] = []
    seen_names: set[str] = set()

    for category, canonical_name, patterns in _COMPILED_PATTERNS:
        if canonical_name in seen_names:
            continue
        if any(pattern.search(text) for pattern in patterns):
            seen_names.add(canonical_name)
            found.append(ExtractedSkill(name=canonical_name, category=category))

    return found
