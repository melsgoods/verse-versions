import os
import pandas as pd
import streamlit as st

from auth_helper import render_sidebar_auth, require_email_to_save
from bible_helpers import lookup_verse_row
from styles import apply_global_styles

# ==========================================
# 1. APP CONSTANTS & PAGE CONFIG
# ==========================================
APP_TITLE = "Verse Versions"
APP_SUBTITLE = "Compare scripture translations side by side."
FOURTHWALL_HOME_URL = "https://your-melsgoods-fourthwall-url"

VERSIONS = ["ASV", "BBE", "BSB", "DRC", "KJV", "YLT"]

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📖",
    layout="wide",
)

apply_global_styles()


# ==========================================
# 2. DATA LOADING & VERSE HELPERS
# ==========================================
@st.cache_data
def load_translations() -> dict[str, pd.DataFrame]:
    """Load available translation CSV files from the repository."""
    loaded: dict[str, pd.DataFrame] = {}
    for code in VERSIONS:
        filename = f"{code}.csv"
        if os.path.exists(filename):
            loaded[code] = pd.read_csv(filename)
    return loaded


def get_book_options(data: dict[str, pd.DataFrame]) -> list[str]:
    """Collect a deduplicated, ordered list of Bible book names."""
    books: list[str] = []
    seen: set[str] = set()
    for df in data.values():
        book_col = next((c for c in df.columns if c.lower() == "book"), None)
        if book_col:
            for val in df[book_col].dropna().astype(str):
                cleaned = val.strip()
                if cleaned and cleaned not in seen:
                    seen.add(cleaned)
                    books.append(cleaned)
    return books


def extract_verse_text(row: pd.Series | None) -> str:
    """Safely pull the verse text string from a matched DataFrame row."""
    if row is None or not isinstance(row, pd.Series):
        return "Verse not found in this translation."
    for col in ["Text", "text", "VerseText", "verse_text", "Content", "content"]:
        if col in row.index and pd.notna(row[col]):
            return str(row[col]).strip()
    non_meta = [
        str(v).strip()
        for k, v in row.items()
        if str(k).lower() not in {"book", "chapter", "verse", "id"} and pd.notna(v)
    ]
    return non_meta[-1] if non_meta else "Verse not found in this translation."


# ==========================================
# 3. SIDEBAR & HEADER
# ==========================================
render_sidebar_auth()

top_left, top_right = st.columns([4, 1])
with top_left:
    st.markdown(
        f"""
        <div class="header-box">
            <h1>{APP_TITLE}</h1>
            <p>{APP_SUBTITLE}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with top_right:
    st.link_button("Store Home", FOURTHWALL_HOME_URL, use_container_width=True)


# ==========================================
# 4. VERSE SELECTION & COMPARISON DISPLAY
# ==========================================
translations = load_translations()
if not translations:
    st.error("No translation CSV files found in the repository.")
    st.stop()

book_options = get_book_options(translations)
if not book_options:
    st.error("Could not find a 'Book' column in the CSV files.")
    st.stop()

col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    selected_book = st.selectbox("Book", options=book_options, index=0)
with col2:
    selected_chapter = st.number_input("Chapter", min_value=1, max_value=150, value=1, step=1)
with col3:
    selected_verse = st.number_input("Verse", min_value=1, max_value=176, value=1, step=1)

selected_versions = st.multiselect(
    "Translations to compare",
    options=list(translations.keys()),
    default=[v for v in ["KJV", "BSB", "ASV"] if v in translations],
)

reference_label = f"{selected_book} {int(selected_chapter)}:{int(selected_verse)}"

if selected_versions:
    for version_code in selected_versions:
        row, query_chap = lookup_verse_row(
            translations[version_code],
            selected_book,
            int(selected_chapter),
            int(selected_verse),
            ver_code=version_code,
        )
        verse_text = extract_verse_text(row)
        display_ref = (
            f"{selected_book} {query_chap}:{int(selected_verse)} (KJV {reference_label})"
            if query_chap != int(selected_chapter)
            else reference_label
        )
        st.markdown(
            f"""
            <div class="card">
                <strong>{version_code} — {display_ref}</strong>
                <p>{verse_text}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    require_email_to_save(
        item_type="compared_verse",
        item_value=f"{reference_label} ({', '.join(selected_versions)})",
        button_label="Save Comparison",
    )
else:
    st.info("Select at least one translation above to view verses.")
