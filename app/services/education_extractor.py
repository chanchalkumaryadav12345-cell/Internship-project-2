from dataclasses import dataclass
import re

DEGREE_PATTERNS: list[tuple[re.Pattern, str]] = [
    (
        re.compile(
            r"\b(?:Ph\.?D\.?|Doctor\s+of\s+Philosophy)(?:\s+(?:in|of)\s+[A-Za-z &,-]{2,50})?\b",
            re.IGNORECASE,
        ),
        "Doctorate",
    ),
    (
        re.compile(
            r"\b(?:M\.?\s*Tech\.?|M\.?\s*E\.?|M\.?\s*Sc\.?|M\.?\s*S\.?|M\.?\s*C\.?\s*A\.?|M\.?\s*B\.?\s*A\.?|"
            r"Master\s+of\s+(?:Technology|Engineering|Science|Computer\s+Applications|Business\s+Administration|Arts))"
            r"(?:\s+(?:in|of)\s+[A-Za-z &,-]{2,50})?\b",
            re.IGNORECASE,
        ),
        "Master's",
    ),
    (
        re.compile(
            r"\b(?:B\.?\s*Tech\.?|B\.?\s*E\.?|B\.?\s*Sc\.?|B\.?\s*S\.?|B\.?\s*C\.?\s*A\.?|B\.?\s*B\.?\s*A\.?|B\.?\s*A\.?|"
            r"Bachelor\s+of\s+(?:Technology|Engineering|Science|Computer\s+Applications|Business\s+Administration|Arts))"
            r"(?:\s+(?:in|of)\s+[A-Za-z &,-]{2,50})?\b",
            re.IGNORECASE,
        ),
        "Bachelor's",
    ),
    (
        re.compile(
            r"\b((?:Post\s+Graduate\s+)?Diploma\s+in\s+[A-Za-z &,-]{2,50}|Polytechnic\s+Diploma)\b",
            re.IGNORECASE,
        ),
        "Diploma",
    ),
]

INSTITUTION_PATTERN = re.compile(
    r"([A-Z][A-Za-z0-9&.,'() -]{2,75}?"
    r"(?:Institute\s+of\s+Technology(?:\s+[A-Z][A-Za-z]+){0,3}|"
    r"University(?:\s+of\s+[A-Z][A-Za-z]+){0,3}|"
    r"College\s+of\s+[A-Za-z &]+(?:\s+[A-Z][A-Za-z]+){0,2}|"
    r"Institute(?:\s+[A-Z][A-Za-z]+){0,2}|"
    r"College(?:\s+[A-Z][A-Za-z]+){0,2}|"
    r"IIT\s+[A-Za-z]+|NIT\s+[A-Za-z]+|IIIT\s+[A-Za-z]+|BITS\s+[A-Za-z]+|Polytechnic|Academy|School))",
)

YEAR_PATTERN = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")
YEAR_RANGE_PATTERN = re.compile(r"\b(19[89]\d|20[0-3]\d)\s*[-–—to]+\s*(19[89]\d|20[0-3]\d|present|current)\b", re.IGNORECASE)


@dataclass
class EducationInfo:
    education: str | None = None
    degree: str | None = None
    college: str | None = None
    education_level: str | None = None
    graduation_year: int | None = None


def _clean_line_fragment(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" ,.;:-•|")


def extract_education(
    text: str,
    sections: dict[str, str] | None = None,
    nlp_result=None,
) -> EducationInfo:
    """Extract degree, institution, graduation year, and summary from education section or text."""
    if not text or not text.strip():
        return EducationInfo()

    edu_text = (sections or {}).get("education") or ""
    search_scope = edu_text if edu_text else text

    degree_found: str | None = None
    edu_level: str | None = None

    for line in search_scope.splitlines():
        for pattern, level in DEGREE_PATTERNS:
            match = pattern.search(line)
            if match:
                # Try to keep full specialization if present on the same line
                deg_text = _clean_line_fragment(match.group(0))
                # Trim trailing dates or CGPA noise
                deg_text = re.split(r"\s*(?:\||CGPA|GPA|\b(?:19|20)\d{2}\b)", deg_text, maxsplit=1)[0].strip(" ,;-")
                if len(deg_text) >= 2:
                    degree_found = deg_text
                    edu_level = level
                    break
        if degree_found:
            break

    college_found: str | None = None
    for line in search_scope.splitlines():
        inst_match = INSTITUTION_PATTERN.search(line)
        if inst_match:
            cand = _clean_line_fragment(inst_match.group(1))
            # Avoid accidentally capturing the degree string before a comma/dash
            if "," in cand and not any(k in cand.split(",")[0].lower() for k in ("university", "institute", "college", "iit", "nit", "iiit", "school")):
                cand = cand.split(",")[-1].strip()
            if len(cand) >= 4:
                college_found = cand
                break

    if not college_found and nlp_result and getattr(nlp_result, "orgs", None):
        for org in nlp_result.orgs:
            if any(k in org.lower() for k in ("university", "institute", "college", "academy", "school", "iit", "nit")):
                college_found = _clean_line_fragment(org)
                break

    grad_year: int | None = None
    # Prefer the end year of a range inside the education section
    range_matches = YEAR_RANGE_PATTERN.findall(search_scope)
    if range_matches:
        end_val = range_matches[0][1]
        if end_val.isdigit():
            grad_year = int(end_val)
    if grad_year is None:
        years = [int(y) for y in YEAR_PATTERN.findall(search_scope)]
        if years:
            # Graduation year is typically the latest year mentioned in the primary education block
            grad_year = max(years)

    if edu_text:
        edu_lines = [_clean_line_fragment(l) for l in edu_text.splitlines() if l.strip()]
        summary = "\n".join(edu_lines[:4]).strip() or None
    elif degree_found or college_found:
        parts = [p for p in (degree_found, college_found, str(grad_year) if grad_year else None) if p]
        summary = " | ".join(parts) if parts else None
    else:
        summary = None

    return EducationInfo(
        education=summary,
        degree=degree_found,
        college=college_found,
        education_level=edu_level,
        graduation_year=grad_year,
    )
