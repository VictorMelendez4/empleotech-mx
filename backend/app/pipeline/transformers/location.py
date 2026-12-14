import re
import unicodedata

# Canonical Mexican tech hubs: (pattern, canonical_city, state_mx)
_MX_CITY_RULES: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(r"\b(cdmx|ciudad de mexico|mexico city|distrito federal|polanco|santa fe)\b"),
        "CDMX",
        "Ciudad de México",
    ),
    (
        re.compile(r"\b(guadalajara|zapopan|tlaquepaque|jalisco|gdl)\b"),
        "Guadalajara",
        "Jalisco",
    ),
    (
        re.compile(r"\b(monterrey|san pedro garza|nuevo leon|mty)\b"),
        "Monterrey",
        "Nuevo León",
    ),
    (re.compile(r"\b(queretaro|santiago de queretaro)\b"), "Querétaro", "Querétaro"),
    (re.compile(r"\b(puebla|cholula)\b"), "Puebla", "Puebla"),
    (re.compile(r"\b(merida|yucatan)\b"), "Mérida", "Yucatán"),
    (re.compile(r"\b(tijuana|mexicali|baja california)\b"), "Tijuana", "Baja California"),
    (re.compile(r"\b(leon|guanajuato)\b"), "León", "Guanajuato"),
    (re.compile(r"\b(chihuahua|ciudad juarez)\b"), "Chihuahua", "Chihuahua"),
    (re.compile(r"\b(aguascalientes)\b"), "Aguascalientes", "Aguascalientes"),
    (re.compile(r"\b(cancun|playa del carmen|quintana roo)\b"), "Cancún", "Quintana Roo"),
    (re.compile(r"\b(san luis potosi)\b"), "San Luis Potosí", "San Luis Potosí"),
    (re.compile(r"\b(hermosillo|sonora)\b"), "Hermosillo", "Sonora"),
    (re.compile(r"\b(saltillo|torreon|coahuila)\b"), "Saltillo", "Coahuila"),
    (
        re.compile(r"\b(toluca|estado de mexico|edomex|naucalpan)\b"),
        "Estado de México",
        "Estado de México",
    ),
]

_MX_OR_LATAM_RE = re.compile(
    r"\b(mexico|mex|mx|cdmx|guadalajara|monterrey|queretaro|puebla|merida|tijuana|"
    r"latam|latin america|america latina|anywhere|worldwide|global)\b"
)


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return stripped.lower().strip()


def is_mexico_relevant(location_raw: str, modality_raw: str = "") -> bool:
    """Return True if a job is located in Mexico or open remotely to Mexico/LATAM."""
    combined = _fold(f"{location_raw} {modality_raw}")
    if not combined:
        return False
    return bool(_MX_OR_LATAM_RE.search(combined))


def normalize_modality(modality_raw: str, location_raw: str = "", title: str = "") -> str:
    """Normalize work modality into remote | hybrid | onsite | unknown."""
    text = _fold(f"{modality_raw} {location_raw} {title}")
    if any(k in text for k in ("hybrid", "hibrido", "semi-presencial", "semipresencial")):
        return "hybrid"
    if any(
        k in text
        for k in (
            "remote",
            "remoto",
            "fully_remote",
            "remote_local",
            "work from home",
            "wfh",
            "home office",
            "anywhere",
        )
    ):
        return "remote"
    if any(
        k in text for k in ("onsite", "on-site", "on site", "presencial", "in-office", "office")
    ):
        return "onsite"
    return "unknown"


def normalize_location(location_raw: str, modality: str) -> tuple[str, str | None, str]:
    """Map raw location string to (canonical_city, state_mx, country)."""
    folded = _fold(location_raw)
    for pattern, city, state in _MX_CITY_RULES:
        if pattern.search(folded):
            return city, state, "Mexico"

    if "mexico" in folded or re.search(r"\bmx\b", folded):
        if modality == "remote":
            return "Remoto MX", None, "Mexico"
        return "México (Otra)", None, "Mexico"

    if any(k in folded for k in ("latam", "latin america", "america latina")):
        return "Remoto LATAM", None, "LATAM"

    if modality == "remote":
        return "Remoto Global (MX)", None, "Global"

    return "México (Otra)", None, "Mexico"


def normalize_seniority(seniority_raw: str, title: str = "") -> str:
    """Normalize seniority level into intern | junior | mid | senior | lead | unspecified."""
    text = _fold(f"{seniority_raw} {title}")
    if any(k in text for k in ("intern", "practicante", "becario", "trainee", "no experience")):
        return "intern"
    if any(
        k in text
        for k in (
            "principal",
            "staff",
            "tech lead",
            "engineering manager",
            "lead",
            "architect",
            "arquitecto",
            "head of",
            "expert",
        )
    ):
        return "lead"
    if any(
        k in text
        for k in (
            "semi senior",
            "semi-senior",
            "semisenior",
            "ssr",
            "mid-level",
            "mid level",
            "pleno",
        )
    ):
        return "mid"
    if any(k in text for k in ("senior", "sr.", "sr ", "ssr/sr")):
        return "senior"
    if any(k in text for k in ("junior", "jr.", "jr ", "entry level", "entry-level")):
        return "junior"
    return "unspecified"
