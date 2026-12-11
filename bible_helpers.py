"""
Shared Verse Lookup & Translation Numbering Helpers for BibleApp.

Put this file in a shared spot (such as `pages/bible_helpers.py`) and import its
functions at the top of pages that look up verses across translations so you do
not have to repeat numbering or matching rules in every file.
"""


# ==========================================
# 1. BOOK NAME NORMALIZATION
# ==========================================
def is_psalm_book(book_name: str) -> bool:
    """
    Check whether a book name refers to Psalms (singular or plural).

    Why this exists: Some CSVs or searches use "Psalm" while others use "Psalms".
    """
    cleaned = str(book_name).strip().lower()
    return cleaned in {"psalm", "psalms"}


def book_name_candidates(book_name: str) -> set[str]:
    """
    Build a small set of lowercase book name variations to match against CSV rows.

    What this does:
    - Normalizes "Psalm" and "Psalms" together so both match cleanly.
    - Adds singular or plural spelling variants for other book names without
      changing very short names (3 letters or fewer).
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
    Adjust the chapter number queried inside a translation CSV for Psalms.

    What this does:
    - Douay-Rheims ("DRC") follows Latin Vulgate/Septuagint Psalm numbering, which
      shifts chapters 10–146 by -1 compared to KJV/ASV (for example, KJV/ASV
      Psalm 143 corresponds to DRC Psalm 142).
    - Leaves non-DRC translations, other books, and non-shifted chapters unchanged.
    """
    chap = int(chapter_num)
    if str(ver_code).strip().upper() == "DRC" and is_psalm_book(book_name):
        if 10 <= chap <= 146:
            return chap - 1
    return chap


# ==========================================
# 3. VERSE ROW LOOKUP ACROSS DATAFRAMES
# ==========================================
def lookup_verse_row(
    df,
    book_name: str,
    chapter_num: int,
    verse_num: int,
    ver_code: str = "",
):
    """
    Find and return a matching verse row from a translation DataFrame.

    What this does:
    1. Converts `book_name` through `map_psalm_chapter` to get `query_chap`
       (the chapter number that should actually be queried in `df`).
    2. Handles either capitalized ("Book", "Chapter", "Verse") or lowercase
       ("book", "chapter", "verse") column names in the CSV DataFrame.
    3. Filters for matching book spelling, `query_chap`, and `verse_num`.
    4. Returns `(matched_row, query_chap)`, or `(None, query_chap)` if no match
       is found or `df` is empty.
    """
    chap = int(chapter_num)
    verse = int(verse_num)
    query_chap = map_psalm_chapter(book_name, chap, ver_code)

    if df is None or df.empty:
        return None, query_chap

    book_col = "Book" if "Book" in df.columns else ("book" if "book" in df.columns else None)
    chap_col = (
        "Chapter" if "Chapter" in df.columns else ("chapter" if "chapter" in df.columns else None)
    )
    verse_col = "Verse" if "Verse" in df.columns else ("verse" if "verse" in df.columns else None)

    if not (book_col and chap_col and verse_col):
        return None, query_chap

    candidates = book_name_candidates(book_name)
    if not candidates:
        return None, query_chap

    book_series = df[book_col].astype(str).str.strip().str.lower()
    chap_series = df[chap_col].astype(int)
    verse_series = df[verse_col].astype(int)

    matched = df[
        book_series.isin(candidates)
        & (chap_series == query_chap)
        & (verse_series == verse)
    ]

    if matched.empty:
        return None, query_chap

    return matched.iloc[0], query_chap
