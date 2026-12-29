"""Vietnamese-friendly text normalization helpers."""

import re
import unicodedata


def normalize_text(value):
    value = str(value).strip().lower()
    if not value.isascii():
        value = unicodedata.normalize("NFD", value)
        value = "".join(char for char in value if unicodedata.category(char) != "Mn")
        value = value.replace("đ", "d")
    return re.sub(r"\s+", " ", value).strip()
