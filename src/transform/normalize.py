"""
Text normalization
"""
import re
import unicodedata


def normalize_text(value: str) -> str:
    if not value:
        return ""
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = value.lower()
    value = re.sub(
        r"\(.*?(ver(sion)?|acoustic|live|remix|instrumental|remaster(ed)?).*?\)",
        "",
        value,
    )
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    return re.sub(r"\s+", " ", value).strip()
