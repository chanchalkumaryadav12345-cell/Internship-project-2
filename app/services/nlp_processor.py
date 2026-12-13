from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
import logging
import os
import re

logger = logging.getLogger(__name__)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "by", "for", "from",
    "has", "have", "he", "in", "is", "it", "its", "of", "on", "or", "that",
    "the", "their", "this", "to", "was", "were", "will", "with", "using",
    "used", "worked", "work", "built", "developed", "designed", "implemented",
    "created", "managed", "led", "team", "project", "projects", "experience",
    "education", "skills", "resume", "curriculum", "vitae", "summary", "profile",
    "email", "phone", "mobile", "address", "github", "linkedin", "present",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "jan", "feb", "mar", "apr",
    "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
}


@dataclass
class NLPAnalysisResult:
    """Normalized NLP output produced from resume text."""

    spacy_active: bool
    engine_note: str
    persons: list[str] = field(default_factory=list)
    orgs: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)


@lru_cache(maxsize=1)
def load_spacy_model():
    """Attempt to load the configured spaCy model; return (nlp, note)."""
    model_name = os.environ.get("SPACY_MODEL", "en_core_web_sm")
    try:
        import spacy  # type: ignore

        try:
            nlp = spacy.load(model_name)
            return nlp, f"spaCy ({model_name})"
        except OSError:
            nlp = spacy.blank("en")
            return nlp, "spaCy (blank 'en' tokenizer; run python -m spacy download en_core_web_sm for statistical NER)"
    except Exception as exc:
        logger.warning("spaCy unavailable in runtime environment: %s", exc)
        return None, f"Rule-based NLP fallback (spaCy load blocked or unavailable: {exc.__class__.__name__})"


def _extract_keywords_rule_based(text: str, limit: int = 12) -> list[str]:
    tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.-]{1,28}\b", text)
    counts: Counter[str] = Counter()
    display_map: dict[str, str] = {}

    for tok in tokens:
        cleaned = tok.strip(".,;:-")
        low = cleaned.lower()
        if len(low) < 3 or low in STOPWORDS or low.isdigit():
            continue
        counts[low] += 1
        if low not in display_map or (cleaned[0].isupper() and not display_map[low][0].isupper()):
            display_map[low] = cleaned

    return [display_map[k] for k, _ in counts.most_common(limit)]


def _extract_orgs_rule_based(text: str) -> list[str]:
    org_pattern = re.compile(
        r"\b([A-Z][A-Za-z0-9&.,' -]{2,60}?\s+"
        r"(?:University|Institute of Technology|Institute|College|Academy|School|"
        r"Technologies|Solutions|Systems|Labs|Laboratories|Software|Corp|Corporation|"
        r"Inc\.?|Ltd\.?|Pvt\.?\s*Ltd\.?|LLP))\b"
    )
    seen = set()
    results = []
    for match in org_pattern.finditer(text):
        val = re.sub(r"\s+", " ", match.group(1)).strip(" ,.")
        if val.lower() not in seen:
            seen.add(val.lower())
            results.append(val)
    return results


def analyze_text(text: str) -> NLPAnalysisResult:
    """Run NLP preprocessing, entity recognition, and keyword extraction on resume text."""
    if not text or not text.strip():
        return NLPAnalysisResult(spacy_active=False, engine_note="Empty text")

    nlp, note = load_spacy_model()
    if nlp is not None:
        doc = nlp(text[:100_000])
        persons: list[str] = []
        orgs: list[str] = []
        dates: list[str] = []

        if doc.ents:
            for ent in doc.ents:
                val = re.sub(r"\s+", " ", ent.text).strip()
                if not val:
                    continue
                if ent.label_ == "PERSON" and val not in persons:
                    persons.append(val)
                elif ent.label_ == "ORG" and val not in orgs:
                    orgs.append(val)
                elif ent.label_ == "DATE" and val not in dates:
                    dates.append(val)
        else:
            orgs = _extract_orgs_rule_based(text)

        # Extract meaningful lemmatized keywords if pipeline supports POS/lemma
        if nlp.has_pipe("tagger") or nlp.has_pipe("lemmatizer"):
            kw_counts: Counter[str] = Counter()
            display: dict[str, str] = {}
            for token in doc:
                if token.is_stop or token.is_punct or token.is_space or token.like_num:
                    continue
                if token.pos_ and token.pos_ not in {"NOUN", "PROPN"}:
                    continue
                lemma = (token.lemma_ or token.text).strip()
                low = lemma.lower()
                if len(low) < 3 or low in STOPWORDS:
                    continue
                kw_counts[low] += 1
                display.setdefault(low, token.text)
            keywords = [display[k] for k, _ in kw_counts.most_common(12)]
        else:
            keywords = _extract_keywords_rule_based(text)

        return NLPAnalysisResult(
            spacy_active=True,
            engine_note=note,
            persons=persons,
            orgs=orgs or _extract_orgs_rule_based(text),
            dates=dates,
            keywords=keywords,
        )

    # Pure-Python NLP fallback when spaCy Cython runtime cannot be loaded
    orgs = _extract_orgs_rule_based(text)
    dates = re.findall(r"\b(?:19|20)\d{2}\b", text)
    keywords = _extract_keywords_rule_based(text)
    return NLPAnalysisResult(
        spacy_active=False,
        engine_note=note,
        persons=[],
        orgs=orgs,
        dates=list(dict.fromkeys(dates)),
        keywords=keywords,
    )
