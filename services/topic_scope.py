"""Deterministic scope check for MyPadi consultation messages."""

import re


RICE_AND_FARMING_TERMS = {
    "padi", "sawah", "gabah", "beras", "petani", "pertanian", "tanam",
    "tanaman", "budidaya", "daun", "batang", "akar", "malai", "bulir",
    "panen", "benih", "bibit", "persemaian", "pupuk", "pemupukan",
    "irigasi", "pengairan", "hama", "penyakit", "blas", "blast", "hawar",
    "bakteri", "jamur", "virus", "gulma", "wereng", "pestisida",
    "fungisida", "varietas", "lahan", "tanah", "pht", "pertumbuhan",
    "vegetatif", "generatif", "anakan", "sekam", "jerami", "bibit",
}

MYPADI_FEATURE_TERMS = {
    "mypadi", "deteksi", "konsultasi", "riwayat", "fitur", "perintah",
    "akun", "login", "website", "admin",
}

POLITICAL_TERMS = {
    "presiden", "politik", "politikus", "partai", "pemilu", "kabinet",
    "dpr", "menteri", "pemerintahan", "pemerintah", "kepemimpinan",
    "infrastruktur", "kepala negara", "kepala pemerintahan",
}

GREETINGS = {
    "halo", "hai", "hello", "selamat pagi", "selamat siang",
    "selamat sore", "selamat malam", "terima kasih", "makasih",
}

FOLLOW_UP_TERMS = {
    "tadi", "tersebut", "begitu", "kenapa", "mengapa", "bagaimana",
    "bagaimanakah", "mengatasinya", "gejalanya", "penyebabnya",
    "penanganannya", "berapa lama",
}


def _latest_user_turn_is_agricultural(
    context_messages: list[dict[str, str]] | None,
) -> bool:
    for item in reversed(context_messages or []):
        if item.get("role") == "user":
            words = set(re.findall(r"\w+", (item.get("content") or "").lower()))
            return bool(words & RICE_AND_FARMING_TERMS)
    return False


def is_in_scope(
    message: str, *, context_messages: list[dict[str, str]] | None = None
) -> bool:
    """Allow rice/agriculture and MyPadi questions; reject unrelated topics."""
    normalized = re.sub(r"[^\w\s]", " ", (message or "").lower())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    if not normalized:
        return False
    if normalized in GREETINGS:
        return True

    words = set(normalized.split())
    has_agriculture_context = bool(words & RICE_AND_FARMING_TERMS)
    has_mypadi_context = bool(words & MYPADI_FEATURE_TERMS)
    has_political_context = any(
        term in normalized for term in POLITICAL_TERMS
    )

    # Political/current-office questions are outside the bot's scope unless
    # they are specifically about an agricultural matter such as farm policy.
    if has_political_context and not has_agriculture_context:
        return False
    if has_agriculture_context or has_mypadi_context:
        return True

    if any(term in normalized for term in FOLLOW_UP_TERMS):
        return _latest_user_turn_is_agricultural(context_messages)

    # Short replies can answer a follow-up question asked by the bot.
    words_in_message = normalized.split()
    if len(words_in_message) <= 2 and all(
        word.isdigit() or word in {"ya", "tidak", "belum", "sudah", "sini", "situ"}
        for word in words_in_message
    ):
        return _latest_user_turn_is_agricultural(context_messages)
    return False
