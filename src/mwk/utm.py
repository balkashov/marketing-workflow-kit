"""Build and check UTM links."""
import re
from urllib.parse import parse_qsl, quote, urlsplit, urlunsplit

REQUIRED = ("utm_source", "utm_medium", "utm_campaign")
MACRO = re.compile(r"\{\{[a-z_.]+\}\}")


def slug(value):
    """Lowercase and replace spaces with underscores; Meta {{macros}} stay intact."""
    return re.sub(r"\s+", "_", value.strip().lower())


def _encode(value):
    # Meta only substitutes macros when the braces are not percent-encoded.
    return quote(value, safe="{}" if MACRO.search(value) else "")


def build(url, source, medium, campaign, content=None, term=None):
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError(f"not a full http(s) URL: {url!r}")
    values = {
        "utm_source": source,
        "utm_medium": medium,
        "utm_campaign": campaign,
        "utm_content": content,
        "utm_term": term,
    }
    for key in REQUIRED:
        if not (values[key] or "").strip():
            raise ValueError(f"{key} is empty")
    new = [f"{k}={_encode(slug(v))}" for k, v in values.items() if v and v.strip()]
    # Keep other parameters exactly as they were; replace old UTM ones.
    old = [p for p in parts.query.split("&") if p and p.split("=")[0].lower() not in values]
    return urlunsplit(parts._replace(query="&".join(old + new)))


def check(url):
    """Return a list of problems found in one tagged URL."""
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return ["not a full http(s) URL"]
    problems = []
    if "utm_" in parts.fragment.lower():
        problems.append("UTM parameters are after '#', analytics will not see them")
    if "?" in parts.query:
        problems.append("second '?' in the URL, use '&' between parameters")
    pairs = [p for p in parse_qsl(parts.query, keep_blank_values=True)
             if p[0].lower().startswith("utm_")]
    keys = [k for k, _ in pairs]
    for key in REQUIRED:
        if key not in keys:
            problems.append(f"{key} is missing")
    for key in sorted({k for k in keys if keys.count(k) > 1}):
        problems.append(f"{key} is repeated")
    for key, value in pairs:
        if key != key.lower():
            problems.append(f"{key} should be lowercase")
        if not value.strip():
            problems.append(f"{key} is empty")
        plain = MACRO.sub("", value)
        if plain != plain.lower():
            problems.append(f"{key} has uppercase letters: {value}")
        if re.search(r"\s", plain):
            problems.append(f"{key} has spaces: {value}")
    if re.search(r"%7B%7B", parts.query, re.I):
        problems.append("macro braces are percent-encoded, Meta may not replace them")
    return problems
