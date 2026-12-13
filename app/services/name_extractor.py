import re

NON_NAME_WORDS = {
    "resume", "curriculum", "vitae", "cv", "profile", "summary", "objective",
    "skills", "technical", "education", "experience", "projects", "certifications",
    "contact", "details", "email", "phone", "mobile", "address", "github",
    "linkedin", "portfolio", "developer", "engineer", "intern", "student",
    "bachelor", "master", "btech", "mtech", "computer", "science", "software",
    "data", "analyst", "scientist", "full", "stack", "backend", "frontend",
    "python", "java", "react", "node", "sql", "page", "confidential",
}

EXPLICIT_NAME_PATTERN = re.compile(
    r"^(?:candidate\s+name|full\s+name|name)\s*[:\-]\s*(.+)$",
    re.IGNORECASE,
)


def _is_plausible_name(candidate: str) -> bool:
    """Validate that a string looks like a human full name."""
    if not candidate:
        return False

    cleaned = re.sub(r"\s+", " ", candidate).strip(" |•-:,.")
    if not (3 <= len(cleaned) <= 55):
        return False

    # Reject emails, URLs, digits, or pipe-delimited metadata lines
    if any(sym in cleaned for sym in ("@", "http", "www.", "|", "/", "+")):
        return False
    if any(ch.isdigit() for ch in cleaned):
        return False

    words = cleaned.split()
    if not (2 <= len(words) <= 4):
        return False

    for word in words:
        bare = word.strip(".'-")
        if not bare or not bare.isalpha():
            return False
        if bare.lower() in NON_NAME_WORDS:
            return False
        # Require proper capitalization or uppercase header style
        if not (bare[0].isupper() or bare.isupper()):
            return False

    return True


def _normalize_name(name: str) -> str:
    cleaned = re.sub(r"\s+", " ", name).strip(" |•-:,.")
    if cleaned.isupper():
        return cleaned.title()
    return cleaned


def extract_name(
    text: str,
    nlp_result=None,
    email: str | None = None,
) -> str | None:
    """Extract candidate full name using explicit headings, spaCy NER, and header context."""
    if not text or not text.strip():
        return None

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    top_lines = lines[:12]

    # 1. Explicit "Name: ..." pattern
    for line in top_lines:
        match = EXPLICIT_NAME_PATTERN.match(line.lstrip("- "))
        if match:
            cand = match.group(1).strip()
            if _is_plausible_name(cand):
                return _normalize_name(cand)

    # 2. Context boost from email local-part against top header lines
    email_tokens: set[str] = set()
    if email and "@" in email:
        local = email.split("@", 1)[0].lower()
        email_tokens = {tok for tok in re.split(r"[._\-0-9]+", local) if len(tok) >= 3}

    header_candidates: list[str] = []
    for line in top_lines[:6]:
        # Handle headers like "Aarav Mehta | Software Engineer"
        left_part = re.split(r"\s*[|•—–]\s*", line.lstrip("- "))[0].strip()
        if _is_plausible_name(left_part):
            norm = _normalize_name(left_part)
            if email_tokens and any(tok in norm.lower() for tok in email_tokens):
                return norm
            header_candidates.append(norm)

    # 3. spaCy NER PERSON entities validated against plausible-name rules
    if nlp_result and getattr(nlp_result, "persons", None):
        top_text = "\n".join(top_lines)
        for person in nlp_result.persons:
            if person in top_text and _is_plausible_name(person):
                return _normalize_name(person)

    # 4. Fallback to first strong header candidate
    if header_candidates:
        return header_candidates[0]

    # 5. Last check on remaining spaCy PERSON entities
    if nlp_result and getattr(nlp_result, "persons", None):
        for person in nlp_result.persons:
            if _is_plausible_name(person):
                return _normalize_name(person)

    return None
