"""
Shared Verse Lookup & Translation Numbering Helpers.

Import these functions into any page that looks up Bible verses across
translations so numbering rules and safe type conversions live in one place.
"""

import pandas as pd


# ==========================================
# 1. BOOK NAME NORMALIZATION
# ==========================================
def is_psalm_book(book_name: str) -> bool:
    """Return True if the book name refers to Psalm or Psalms."""
    cleaned = str(book_name).strip().lower()
    return cleaned in {"psalm", "psalms"}


def book_name_candidates(book_name: str) -> set[str]:
    """
    Build lowercase spelling variations for matching book names in CSVs.
    - Matches both "Psalm" and "Psalms".
    - Adds singular/plural forms for other books longer than 3 letters.
    """
    cleaned = str(book_name).strip().lower()
    if not cleaned:
        return set()

    candidates = {cleaned}
    if is_psalm_book(cleaned):
        candidates.update({"psalm", "psalms"})
    elif cleaned.endswith("s") and len(cleaned) > 3:
        candidates.add(cleaned[:-1])
    else:
        candidates.add(cleaned + "s")

    return candidates


# ==========================================
# 2. TRANSLATION CHAPTER ADJUSTMENT (DRC)
# ==========================================
def map_psalm_chapter(book_name: str, chapter_num: int, ver_code: str) -> int:
    """
    Adjust Psalm chapter numbers for Douay-Rheims ("DRC"), where chapters 10–146
    are numbered 1 lower than KJV/ASV/BSB (e.g., Psalm 143 -> DRC Psalm 142).
    """
    try:
        chap = int(str(chapter_num).strip())
    except (TypeError, ValueError):
        return 0

    if str(ver_code).strip().upper() == "DRC" and is_psalm_book(book_name):
        if 10 <= chap <= 146:
            return chap - 1
    return chap


# ==========================================
# 3. SAFE INTEGER CONVERSION
# ==========================================
def _to_int_or_none(value) -> int | None:
    """Safely convert a user input or cell value to an integer without crashing."""
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


# ==========================================
# 4. VERSE ROW LOOKUP ACROSS DATAFRAMES
# ==========================================
def lookup_verse_row(
    df,
    book_name: str,
    chapter_num: int,
    verse_num: int,
    ver_code: str = "",
):
    """
    Look up a single verse row from a translation DataFrame.

    Returns:
        tuple: (matched_row, query_chap) where matched_row is a pandas Series
               (or None if not found / invalid input) and query_chap is the
               chapter number queried in the translation.
    """
    chap = _to_int_or_none(chapter_num)
    verse = _to_int_or_none(verse_num)
    if chap is None or verse is None:
        return None, 0

    query_chap = map_psalm_chapter(book_name, chap, ver_code)

    if df is None or df.empty:
        return None, query_chap

    # Support both capitalized ("Book", "Chapter", "Verse") and lowercase columns
    book_col = "Book" if "Book" in df.columns else ("book" if "book" in df.columns else None)
    chap_col = "Chapter" if "Chapter" in df.columns else ("chapter" if "chapter" in df.columns else None)
    verse_col = "Verse" if "Verse" in df.columns else ("verse" if "verse" in df.columns else None)

    if not (book_col and chap_col and verse_col):
        return None, query_chap

    candidates = book_name_candidates(book_name)
    if not candidates:
        return None, query_chap

    # Safely convert DataFrame columns without crashing on unexpected text/blanks
    book_series = df[book_col].astype(str).str.strip().str.lower()
    chap_series = pd.to_numeric(df[chap_col], errors="coerce")
    verse_series = pd.to_numeric(df[verse_col], errors="coerce")

    matched = df[
        book_series.isin(candidates)
        & (chap_series == query_chap)
        & (verse_series == verse)
    ]

    if matched.empty:
        return None, query_chap

    return matched.iloc[0], query_chap
