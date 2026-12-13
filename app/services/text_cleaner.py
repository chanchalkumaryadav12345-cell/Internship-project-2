import re
import unicodedata

SECTION_PATTERNS: dict[str, re.Pattern] = {
    "summary": re.compile(
        r"^(?:professional\s+summary|career\s+summary|summary|profile|objective|about\s+me)\s*:?$",
        re.IGNORECASE,
    ),
    "skills": re.compile(
        r"^(?:technical\s+skills|skills|core\s+competencies|technologies|tech\s+stack|key\s+skills|programming\s+skills)\s*:?$",
        re.IGNORECASE,
    ),
    "education": re.compile(
        r"^(?:education|academic\s+background|academic\s+qualifications|educational\s+qualifications|academics)\s*:?$",
        re.IGNORECASE,
    ),
    "experience": re.compile(
        r"^(?:work\s+experience|professional\s+experience|experience|employment\s+history|internships|internship\s+experience|work\s+history)\s*:?$",
        re.IGNORECASE,
    ),
    "projects": re.compile(
        r"^(?:projects|academic\s+projects|personal\s+projects|key\s+projects|selected\s+projects|notable\s+projects)\s*:?$",
        re.IGNORECASE,
    ),
    "certifications": re.compile(
        r"^(?:certifications|certificates|licenses\s*(?:&|and)\s*certifications|certifications\s*(?:&|and)\s*training|achievements\s*(?:&|and)\s*certifications|courses\s*(?:&|and)\s*certifications)\s*:?$",
        re.IGNORECASE,
    ),
}


def clean_text(raw_text: str) -> str:
    """Clean and normalize raw extracted resume text while preserving line structure."""
    if not raw_text:
        return ""

    text = unicodedata.normalize("NFKC", raw_text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Strip control characters except newline and tab
    text = "".join(
        ch for ch in text if ch in ("\n", "\t") or unicodedata.category(ch)[0] != "C"
    )

    cleaned_lines: list[str] = []
    for raw_line in text.split("\n"):
        line = raw_line.replace("\t", " ")
        # Normalize common bullet glyphs at line start
        line = re.sub(r"^\s*[•●▪◦‣❖➢➤\-–—*]+\s*", "- ", line)
        # Collapse multiple spaces within a line
        line = re.sub(r"[ ]{2,}", " ", line).strip()
        cleaned_lines.append(line)

    # Collapse 3+ consecutive blank lines into at most 2 newlines
    joined = "\n".join(cleaned_lines)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()


def normalize_for_matching(text: str) -> str:
    """Return lowercase whitespace-normalized text for phrase matching."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text.lower()).strip()


def split_sections(cleaned_text: str) -> dict[str, str]:
    """Segment resume text into logical sections based on detected headings.

    Lines appearing before any recognized section heading are placed in 'header'.
    """
    sections: dict[str, list[str]] = {
        "header": [],
        "summary": [],
        "skills": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
        "other": [],
    }

    current_section = "header"
    for line in cleaned_text.splitlines():
        stripped = line.strip()
        if not stripped:
            sections[current_section].append("")
            continue

        # Check for "Heading: inline content" on a single line
        matched_section = None
        inline_remainder = ""

        candidate_heading = stripped.lstrip("- ").strip()
        if len(candidate_heading) <= 60:
            for section_name, pattern in SECTION_PATTERNS.items():
                if pattern.match(candidate_heading):
                    matched_section = section_name
                    break

            if not matched_section and ":" in candidate_heading:
                prefix, rest = candidate_heading.split(":", 1)
                for section_name, pattern in SECTION_PATTERNS.items():
                    if pattern.match(prefix.strip()):
                        matched_section = section_name
                        inline_remainder = rest.strip()
                        break

        if matched_section:
            current_section = matched_section
            if inline_remainder:
                sections[current_section].append(inline_remainder)
        else:
            sections[current_section].append(stripped)

    return {
        key: "\n".join(lines).strip()
        for key, lines in sections.items()
        if "\n".join(lines).strip()
    }
