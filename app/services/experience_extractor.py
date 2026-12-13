from dataclasses import dataclass
import re

EXPERIENCE_INDICATORS = re.compile(
    r"\b(intern|engineer|developer|analyst|scientist|architect|consultant|manager|"
    r"associate|trainee|lead|specialist|coordinator|administrator)\b",
    re.IGNORECASE,
)

DATE_SPAN_PATTERN = re.compile(
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec|\d{4})\b.{0,20}"
    r"(?:-|–|to|present|current)",
    re.IGNORECASE,
)


@dataclass
class ExtractedProject:
    title: str
    description: str | None = None


def extract_experience(
    text: str,
    sections: dict[str, str] | None = None,
    nlp_result=None,
) -> str | None:
    """Extract work and internship experience summary if available."""
    exp_text = (sections or {}).get("experience", "").strip()
    if exp_text:
        lines = [line.strip() for line in exp_text.splitlines() if line.strip()]
        if lines:
            return "\n".join(lines[:18])

    # Fallback: scan for explicit role + date span lines outside header/education
    if not text:
        return None

    matched_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if len(stripped) < 12 or len(stripped) > 160:
            continue
        if EXPERIENCE_INDICATORS.search(stripped) and DATE_SPAN_PATTERN.search(stripped):
            matched_lines.append(stripped)

    if matched_lines:
        return "\n".join(dict.fromkeys(matched_lines))
    return None


def extract_projects(
    text: str,
    sections: dict[str, str] | None = None,
) -> list[ExtractedProject]:
    """Extract project titles and descriptions from the projects section."""
    proj_text = (sections or {}).get("projects", "").strip()
    if not proj_text:
        return []

    projects: list[ExtractedProject] = []
    current_title: str | None = None
    current_desc: list[str] = []

    def _flush():
        nonlocal current_title, current_desc
        if current_title:
            title_clean = re.sub(r"\s+", " ", current_title).strip(" -•|:")[:250]
            desc_clean = "\n".join(current_desc).strip() or None
            if title_clean:
                projects.append(ExtractedProject(title=title_clean, description=desc_clean))
        current_title = None
        current_desc = []

    for raw_line in proj_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        is_bullet = line.startswith("- ")
        content = line[2:].strip() if is_bullet else line

        # Inline "Project Title: description" or "Project Title — description"
        inline_split = re.match(r"^([^:]{3,85}?)\s*(?::|—|–|\s-\s)\s+(.+)$", content)
        if not is_bullet and inline_split and len(content.split()) >= 4:
            left, right = inline_split.group(1).strip(), inline_split.group(2).strip()
            # If left looks like a title (not starting with lowercase verb)
            if left and left[0].isupper() and len(left.split()) <= 10:
                _flush()
                current_title = left
                current_desc.append(right)
                continue

        # Short title line (non-bullet, title-like, doesn't end with period)
        if (
            not is_bullet
            and len(content) <= 95
            and not content.endswith(".")
            and len(content.split()) <= 12
        ):
            _flush()
            current_title = content.split("|")[0].strip()
            if "|" in content:
                tech_hint = content.split("|", 1)[1].strip()
                if tech_hint:
                    current_desc.append(f"Technologies: {tech_hint}")
            continue

        if current_title is None:
            # First bullet in a flat list becomes a project title
            current_title = content[:100]
        else:
            current_desc.append(content)

    _flush()

    # Deduplicate by lowercased title
    seen: set[str] = set()
    unique: list[ExtractedProject] = []
    for proj in projects:
        key = proj.title.lower()
        if key not in seen:
            seen.add(key)
            unique.append(proj)
    return unique


def extract_certifications(
    text: str,
    sections: dict[str, str] | None = None,
) -> list[str]:
    """Extract certification names from the certifications section."""
    cert_text = (sections or {}).get("certifications", "").strip()
    if not cert_text:
        return []

    certs: list[str] = []
    seen: set[str] = set()
    for raw_line in cert_text.splitlines():
        cleaned = raw_line.strip().lstrip("-•* ").strip()
        if len(cleaned) < 4 or len(cleaned) > 240:
            continue
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            certs.append(cleaned)
    return certs
