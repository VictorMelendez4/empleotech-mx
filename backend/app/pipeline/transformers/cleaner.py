import hashlib
import html
import re

_TAG_RE = re.compile(r"<[^>]+>")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def clean_html_text(raw_text: str) -> str:
    """Strip HTML tags, unescape entities, and normalize whitespace."""
    if not raw_text:
        return ""
    text = html.unescape(raw_text)
    text = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>", "\n", text)
    text = _TAG_RE.sub(" ", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines).strip()
    return _MULTI_NEWLINE_RE.sub("\n\n", cleaned)


def _slug_part(value: str) -> str:
    return _NON_ALNUM_RE.sub("-", value.lower().strip()).strip("-")


def compute_content_hash(company: str, title: str, city: str) -> str:
    """Generate deterministic SHA-256 fingerprint for cross-source deduplication."""
    key = f"{_slug_part(company)}|{_slug_part(title)}|{_slug_part(city)}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()
