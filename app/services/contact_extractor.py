import re

EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9](?:[A-Za-z0-9._%+\-]{0,62}[A-Za-z0-9])?@"
    r"(?:[A-Za-z0-9\-]+\.)+[A-Za-z]{2,12}\b"
)

# Matches international and domestic phone formats such as:
# +91 98765 43210, +1 (415) 555-0192, 9876543210, (080) 2345-6789
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{2,5}\)?[\s.\-]?)?\d{3,5}[\s.\-]?\d{4,5}(?!\d)"
)

DATE_RANGE_PATTERN = re.compile(r"^\s*(?:19|20)\d{2}\s*[-–—]\s*(?:19|20)\d{2}\s*$")


def extract_email(text: str) -> str | None:
    """Extract and normalize the primary valid email address from resume text."""
    if not text:
        return None

    for match in EMAIL_PATTERN.finditer(text):
        email = match.group(0).strip().lower()
        # Filter accidental filename-like strings
        if email.endswith((".png", ".jpg", ".jpeg", ".pdf", ".docx")):
            continue
        return email
    return None


def extract_phone(text: str) -> str | None:
    """Extract a validated phone number while rejecting date ranges and short numbers."""
    if not text:
        return None

    # Search top lines first where contact details typically live, then full text
    lines = text.splitlines()
    prioritized_text = "\n".join(lines[:15]) + "\n" + text

    for match in PHONE_PATTERN.finditer(prioritized_text):
        raw = match.group(0).strip()
        if DATE_RANGE_PATTERN.match(raw):
            continue

        digits = re.sub(r"\D", "", raw)
        if not (10 <= len(digits) <= 15):
            continue

        # Reject strings that are just two concatenated years like 2020-2024 or 20212025
        if len(digits) == 8:
            continue
        if len(digits) == 10 and raw.count("-") == 1:
            parts = raw.split("-")
            if all(len(p.strip()) == 4 and p.strip().startswith(("19", "20")) for p in parts):
                continue

        # Normalize excessive spaces around separators
        cleaned = re.sub(r"\s+", " ", raw).strip(" .-/")
        return cleaned

    return None
