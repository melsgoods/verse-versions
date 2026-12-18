# ==========================================
# IMPORTS & DEPENDENCIES
# ==========================================
import re
from pathlib import Path
import pandas as pd
import streamlit as st
from styles import apply_global_styles

# Import shared verse lookup and DRC Psalm numbering helpers so Psalm/Psalms
# spellings and shifted Douay-Rheims (DRC) Psalm chapters stay aligned across versions
from bible_helpers import lookup_verse_row


# ==========================================
# PAGE CONFIGURATION & STYLING
# ==========================================
st.set_page_config(
    page_title="Verse Versions | Mel's Bible Apps",
    page_icon="⚖️",
    layout="centered",
    initial_sidebar_state="collapsed",
)
apply_global_styles()

st.markdown(
    """
    <style>
    /* Hide sidebar completely so the app runs standalone without a side menu */
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"] {
        display: none !important;
    }

    /* Keep 2-column card rows and 4-arrow button rows side-by-side on mobile & web */
    [data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        gap: 0.45rem !important;
    }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        min-width: 0 !important;
        flex: 1 1 0% !important;
    }

    /* Compact arrow buttons so all 4 fit cleanly under narrow mobile cards */
    [data-testid="stHorizontalBlock"] [data-testid="stBaseButton-secondary"] {
        padding: 0.25rem 0.1rem !important;
        min-height: 2rem !important;
        font-size: 0.85rem !important;
    }

    /* Notepad Card Styling */
    .notepad-card {
        background-color: #FFFFFF;
        border: 1px solid #E2D9C8;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 8px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.04);
        min-height: 185px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .card-title {
        margin: 0 0 8px 0;
        font-weight: bold;
        color: #5C4B37;
        font-size: 1.0em;
        line-height: 1.25;
    }
    .card-verse {
        margin: 0;
        font-size: 0.98em;
        font-style: italic;
        line-height: 1.45;
    }

    @media (max-width: 480px) {
        .notepad-card {
            padding: 11px;
            min-height: 200px;
        }
        .card-title {
            font-size: 0.88em;
        }
        .card-verse {
            font-size: 0.86em;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# TRANSLATION DATA & PROFILES
# ==========================================
TRANSLATIONS = {
    "KJV": "KJV.csv",
    "ASV": "ASV.csv",
    "BSB": "BSB.csv",
    "YLT": "YLT.csv",
    "BBE": "BBE.csv",
    "DRC": "DRC.csv",
}

FULL_NAMES = {
    "KJV": "King James Version (KJV)",
    "ASV": "American Standard Version (ASV)",
    "BSB": "Berean Standard Bible (BSB)",
    "YLT": "Young's Literal Translation (YLT)",
    "BBE": "Bible in Basic English (BBE)",
    "DRC": "Douay-Rheims Catholic Bible (DRC)",
}

PROFILES = {
    "KJV": {
        "full": "King James Version (KJV)",
        "style": "Word-for-Word / Formal Equivalence",
        "desc": "The classic English translation known for its poetic rhythm, reverence, and historic influence. Uses traditional pronouns and translates from the Textus Receptus.",
    },
    "ASV": {
        "full": "American Standard Version (ASV)",
        "style": "Strict Word-for-Word",
        "desc": "Prized by Bible students for extreme literal accuracy. Famous for rendering God's covenant name as 'Jehovah' throughout the Old Testament.",
    },
    "BSB": {
        "full": "Berean Standard Bible (BSB)",
        "style": "Balanced Word-for-Word & Readability",
        "desc": "A clean, modern English translation blending accuracy to the original Hebrew and Greek with smooth phrasing for everyday reading.",
    },
    "YLT": {
        "full": "Young's Literal Translation (YLT)",
        "style": "Ultra-Literal (Preserves Original Verb Tenses)",
        "desc": "Translated by Robert Young to mirror exact grammar and verb tenses of original texts, making it a powerful tool for deep word study.",
    },
    "BBE": {
        "full": "Bible in Basic English (BBE)",
        "style": "Simple, Clear English (1,000-Word Vocabulary)",
        "desc": "Created using a focused vocabulary of 1,000 basic English words so Scripture is accessible and easy to grasp for readers of all ages.",
    },
    "DRC": {
        "full": "Douay-Rheims Catholic Bible (DRC)",
        "style": "Translated from the Latin Vulgate (73 Books)",
        "desc": "The historic English Catholic Bible translated from St. Jerome's Latin Vulgate, including the 7 Deuterocanonical books.",
    },
}


def _resolve_data_path(csv_filename):
    local_path = Path(csv_filename)
    if local_path.exists():
        return local_path
    root_path = Path(__file__).resolve().parent.parent / csv_filename
    return root_path if root_path.exists() else local_path


@st.cache_data
def load_bible_data(csv_filename):
    try:
        resolved = _resolve_data_path(csv_filename)
        df = pd.read_csv(resolved)
        df.columns = [col.strip() for col in df.columns]
        return df
    except Exception:
        return None


# Initialize Session State for Active Translations Order
if "active_order" not in st.session_state:
    st.session_state.active_order = ["KJV", "ASV", "BSB"]

# Include translation chosen on Home page when arriving via "Go Deeper"
if "selected_version" in st.session_state and "home_synced_ver" not in st.session_state:
    home_code = st.session_state.selected_version.split(" ")[0]
    if home_code in TRANSLATIONS and home_code not in st.session_state.active_order:
        st.session_state.active_order.insert(0, home_code)
    st.session_state.home_synced_ver = True


# ==========================================
# HEADER
# ==========================================
st.markdown(
    """
    <div class="header-box">
        <h1 style="margin:0;">Verse Versions</h1>
        <p style="margin-top:5px;">Compare and study your favorite verse across multiple translations.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# 1. VERSE SEARCH (CLEAN INPUT)
# ==========================================
st.subheader("⚖️ Look Up a Verse")
verse_query = st.text_input(
    "Enter Verse Reference:",
    value="John 3:16",
    placeholder="e.g., John 3:16, Romans 8:28...",
)


# ==========================================
# 2. TRANSLATION CHECKBOXES SELECTOR
# ==========================================
st.write("Select which translations to display:")
chk_cols = st.columns(len(TRANSLATIONS))

if st.session_state.get("sync_checkboxes_from_order", False):
    for code_key in TRANSLATIONS.keys():
        st.session_state[f"chk_{code_key}"] = code_key in st.session_state.active_order
    st.session_state.sync_checkboxes_from_order = False


def toggle_translation(code):
    if st.session_state[f"chk_{code}"]:
        if code not in st.session_state.active_order:
            st.session_state.active_order.append(code)
    else:
        if code in st.session_state.active_order:
            st.session_state.active_order.remove(code)


for idx, code in enumerate(TRANSLATIONS.keys()):
    is_currently_active = code in st.session_state.active_order
    with chk_cols[idx]:
        st.checkbox(
            code,
            value=is_currently_active,
            key=f"chk_{code}",
            on_change=toggle_translation,
            args=(code,),
        )


# ==========================================
# 3. TWO-COLUMN NOTEPAD GRID (WITH CONTROLS)
# ==========================================
# Copy the active translation order from session state so arrows can reorder cards safely
active_codes = list(st.session_state.active_order)

# Only render the card grid when both a verse reference and active translations exist
if verse_query and active_codes:
    # Parse "Book Chapter:Verse" (for example, "John 3:16" or "1 John 4:8")
    match = re.match(r"^\s*([1-3]?\s*[A-Za-z]+)\s+(\d+):(\d+)\s*$", verse_query)
    if match:
        b_name, c_num, v_num = match.group(1).strip(), int(match.group(2)), int(match.group(3))

        # Add a small vertical buffer before the first card row
        st.write("")

        # Loop through active translations two per row for a 2-column grid
        for i in range(0, len(active_codes), 2):
            grid_cols = st.columns(2)
            for j in range(2):
                idx = i + j
                if idx < len(active_codes):
                    code = active_codes[idx]
                    csv_file = TRANSLATIONS[code]
                    full_title = FULL_NAMES[code]

                    with grid_cols[j]:
                        # Load the translation CSV and set default fallback text/reference
                        df = load_bible_data(csv_file)
                        verse_text = "Verse not found in this translation."
                        formatted_book = b_name.title()
                        verse_ref_inline = f"{formatted_book} {c_num}:{v_num}"

                        # Look up the verse row and adjust Psalm numbering for DRC when needed
                        matched_row, queried_chap = lookup_verse_row(
                            df, b_name, c_num, v_num, code
                        )
                        if matched_row is not None:
                            t_col = "Text" if "Text" in matched_row.index else "text"
                            verse_text = matched_row[t_col]

                            # Note shifted DRC Psalm chapter inline when different from input chapter
                            if queried_chap != c_num:
                                verse_ref_inline = (
                                    f"{formatted_book} {queried_chap}:{v_num} "
                                    f"(KJV/ASV {formatted_book} {c_num}:{v_num})"
                                )

                        # Render the styled translation card
                        st.markdown(
                            f"""
                            <div class="notepad-card">
                                <div>
                                    <p class="card-title">{full_title}</p>
                                    <p class="card-verse">
                                        "{verse_text}"
                                        <span style="font-style: italic; font-weight: normal; color: #5C4B37;"> — {verse_ref_inline}</span>
                                    </p>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                        # Render directional reorder buttons (Left, Right, Up, Down) under each card
                        c_l, c_r, c_u, c_d = st.columns(4)
                        with c_l:
                            # Swap with left neighbor in the same row
                            if idx > 0 and idx % 2 == 1 and st.button(
                                "◀", key=f"left_{code}_{idx}", use_container_width=True, help="Move Left"
                            ):
                                active_codes[idx], active_codes[idx - 1] = active_codes[idx - 1], active_codes[idx]
                                st.session_state.active_order = active_codes
                                st.rerun()
                        with c_r:
                            # Swap with right neighbor in the same row
                            if idx < len(active_codes) - 1 and idx % 2 == 0 and st.button(
                                "▶", key=f"right_{code}_{idx}", use_container_width=True, help="Move Right"
                            ):
                                active_codes[idx], active_codes[idx + 1] = active_codes[idx + 1], active_codes[idx]
                                st.session_state.active_order = active_codes
                                st.rerun()
                        with c_u:
                            # Move card up one row (two slots earlier)
                            if idx >= 2 and st.button(
                                "▲", key=f"up_{code}_{idx}", use_container_width=True, help="Move Up"
                            ):
                                active_codes[idx], active_codes[idx - 2] = active_codes[idx - 2], active_codes[idx]
                                st.session_state.active_order = active_codes
                                st.rerun()
                        with c_d:
                            # Move card down one row (two slots later)
                            if idx < len(active_codes) - 2 and st.button(
                                "▼", key=f"down_{code}_{idx}", use_container_width=True, help="Move Down"
                            ):
                                active_codes[idx], active_codes[idx + 2] = active_codes[idx + 2], active_codes[idx]
                                st.session_state.active_order = active_codes
                                st.rerun()

        # Trim extra space below the bottom card buttons without altering arrow button rows
        st.markdown(
            """
            <style>
            .stElementContainer:has(.grid-bottom-space-trim) {
                display: none !important;
            }
            .stElementContainer:has(.grid-bottom-space-trim) + .stElementContainer {
                margin-top: -1.5rem !important;
            }
            </style>
            <div class="grid-bottom-space-trim"></div>
            """,
            unsafe_allow_html=True,
        )
    else:
        # Prompt user when the verse reference does not match "Book Chapter:Verse"
        st.info("Enter a verse reference in `Book Chapter:Verse` format (for example, `John 3:16`).")
else:
    # Prompt user when no verse reference or no active translations are selected
    st.info("Select at least one translation above and enter a verse reference to display cards.")

# ==========================================
# END SECTION 3
# ==========================================


# ==========================================
# 4. PERSONAL STUDY NOTES & EXPANDED THEME TAGS
# ==========================================

# ==========================================
# 4. PERSONAL STUDY NOTES & EXPANDED THEME TAGS
# ==========================================

# ------------------------------------------
# 4A: STATE, TAGS & SUPABASE EMAIL HELPERS
# ------------------------------------------
DEFAULT_TAGS = [
    "Faith", "Grace", "Mercy", "Salvation", "Love", "Prayer", "Righteousness",
    "Truth", "Glory", "Wisdom", "Guidance", "Patience", "Humility",
    "Discernment", "Peace", "Comfort", "Hope", "Joy", "Strength", "Courage",
    "Rest", "Refuge", "Healing", "Provision",
]

# Initialize session state keys used for tags, saved entries, notes, and scroll actions
if "available_tags" not in st.session_state:
    st.session_state.available_tags = list(DEFAULT_TAGS)
if "selected_tags" not in st.session_state:
    st.session_state.selected_tags = []
if "saved_translation_entries" not in st.session_state:
    st.session_state.saved_translation_entries = []
if "study_notes_area" not in st.session_state:
    st.session_state.study_notes_area = ""
if "scroll_trigger_count" not in st.session_state:
    st.session_state.scroll_trigger_count = 0
if "pills_widget_nonce" not in st.session_state:
    st.session_state.pills_widget_nonce = 0
if "remove_tag_nonce" not in st.session_state:
    st.session_state.remove_tag_nonce = 0

# Initialize session state for active email, email-keyed history, sign-out confirmation, and input messages
if "user_email" not in st.session_state:
    st.session_state.user_email = ""
if "saved_entries_by_email" not in st.session_state:
    st.session_state.saved_entries_by_email = {}
if "confirm_clear_email" not in st.session_state:
    st.session_state.confirm_clear_email = False
if "email_feedback_msg" not in st.session_state:
    st.session_state.email_feedback_msg = ""
if "supabase_error_msg" not in st.session_state:
    st.session_state.supabase_error_msg = ""


def _normalize_email(raw_email: str) -> str:
    return (raw_email or "").strip().lower()


def _is_valid_email(email: str) -> bool:
    parts = email.split("@")
    return len(parts) == 2 and bool(parts[0]) and "." in parts[1]


def _get_supabase_client():
    try:
        sb_url = st.secrets.get("SUPABASE_URL", "")
        sb_key = st.secrets.get("SUPABASE_KEY", "")
        if not sb_url or not sb_key:
            return None
        from supabase import create_client
        return create_client(sb_url, sb_key)
    except Exception:
        return None


def _restore_tags_from_list(raw_tags):
    if not isinstance(raw_tags, list):
        return
    default_lower = {t.lower() for t in DEFAULT_TAGS}
    existing_lower = {t.lower() for t in st.session_state.available_tags}
    selected_clean = []
    for raw in raw_tags:
        cleaned = " ".join(str(raw).strip().split()).title()
        if not cleaned:
            continue
        low = cleaned.lower()
        if low not in default_lower and low not in existing_lower:
            st.session_state.available_tags.append(cleaned)
            existing_lower.add(low)
        matched = next((t for t in st.session_state.available_tags if t.lower() == low), None)
        if matched and matched not in selected_clean:
            selected_clean.append(matched)
    st.session_state.selected_tags = selected_clean
    st.session_state.pills_widget_nonce = st.session_state.get("pills_widget_nonce", 0) + 1


def _normalize_entry_item(item: dict) -> dict:
    entry = dict(item or {})
    entry["verse"] = (entry.get("verse") or "").strip()
    entry["notes"] = (entry.get("notes") or "").strip()
    entry["tags"] = list(entry.get("tags") or [])
    entry["card_order"] = list(entry.get("card_order") or TRANSLATIONS.keys())
    if not entry.get("saved_id"):
        entry["saved_id"] = (
            f"{entry['verse']}|{entry['notes']}|{','.join(entry['tags'])}|{','.join(entry['card_order'])}"
        )
    return entry


def _merge_entry_lists(primary_list, secondary_list):
    merged = []
    seen_ids = set()
    for raw_list in (primary_list or [], secondary_list or []):
        for raw_item in raw_list:
            norm = _normalize_entry_item(raw_item)
            key = norm["saved_id"]
            if key in seen_ids:
                continue
            seen_ids.add(key)
            merged.append(norm)
    return merged


def _load_entries_for_email(email: str):
    clean_email = _normalize_email(email)
    if not clean_email:
        return []
    local_cache = [_normalize_entry_item(item) for item in st.session_state.saved_entries_by_email.get(clean_email, [])]
    sb = _get_supabase_client()
    if sb is not None:
        try:
            res = (
                sb.table("user_progress")
                .select("saved_entries, study_notes")
                .eq("email", clean_email)
                .limit(1)
                .execute()
            )
            rows = getattr(res, "data", None) or []
            if rows:
                row = rows[0]
                if "study_notes" in row and row["study_notes"] is not None:
                    remote_notes = str(row["study_notes"])
                    if remote_notes.strip() or not st.session_state.get("study_notes_area", "").strip():
                        st.session_state.study_notes_area = remote_notes
                remote_entries = []
                if isinstance(row.get("saved_entries"), list):
                    remote_entries = [_normalize_entry_item(item) for item in row["saved_entries"]]
                st.session_state.saved_entries_by_email[clean_email] = remote_entries
                latest_tags = []
                if remote_entries and isinstance(remote_entries[0].get("tags"), list):
                    latest_tags = list(remote_entries[0]["tags"])
                if latest_tags:
                    _restore_tags_from_list(latest_tags)
                return [dict(item) for item in remote_entries]
        except Exception as exc:
            st.session_state.supabase_error_msg = f"Could not load saved entries from database: {exc}"
    if local_cache and isinstance(local_cache[0].get("tags"), list):
        _restore_tags_from_list(local_cache[0]["tags"])
    return local_cache


def _sync_active_email_entries():
    active_email = _normalize_email(st.session_state.user_email)
    if not active_email:
        return
    snapshot = [_normalize_entry_item(item) for item in st.session_state.saved_translation_entries]
    st.session_state.saved_translation_entries = snapshot
    notes_snapshot = st.session_state.get("study_notes_area", "")
    if not notes_snapshot.strip() and snapshot:
        notes_snapshot = snapshot[0].get("notes", "")
    st.session_state.saved_entries_by_email[active_email] = [dict(item) for item in snapshot]
    sb = _get_supabase_client()
    if sb is not None:
        try:
            sb.table("user_progress").upsert(
                {
                    "email": active_email,
                    "saved_entries": snapshot,
                    "study_notes": notes_snapshot,
                },
                on_conflict="email",
            ).execute()
            st.session_state.supabase_error_msg = ""
        except Exception as exc:
            st.session_state.supabase_error_msg = f"Supabase write failed: {exc}"


def _build_entry_payload(verse_text: str, notes_text: str, tags_list: list, order_list: list) -> dict:
    clean_verse = (verse_text or "").strip()
    clean_notes = (notes_text or "").strip()
    clean_tags = list(tags_list or [])
    clean_order = list(order_list or TRANSLATIONS.keys())
    stamp = str(st.session_state.get("scroll_trigger_count", 0))
    return _normalize_entry_item(
        {
            "saved_id": f"{clean_verse}|{clean_notes}|{','.join(clean_tags)}|{','.join(clean_order)}|n{len(st.session_state.saved_translation_entries) + 1}|t{stamp}",
            "verse": clean_verse,
            "notes": clean_notes,
            "tags": clean_tags,
            "card_order": clean_order,
        }
    )


def _save_entry_for_visit_only(entry_payload: dict):
    norm = _normalize_entry_item(entry_payload)
    remaining = [
        _normalize_entry_item(item)
        for item in st.session_state.saved_translation_entries
        if not (
            (item.get("verse") or "").strip() == norm["verse"]
            and (item.get("notes") or "").strip() == norm["notes"]
            and list(item.get("tags") or []) == norm["tags"]
            and list(item.get("card_order") or []) == norm["card_order"]
        )
    ]
    st.session_state.saved_translation_entries = [norm] + remaining


def _apply_email_from_input(raw_value: str):
    cleaned = _normalize_email(raw_value)
    if not cleaned:
        st.session_state.email_feedback_msg = "Enter an email address to save progress."
        return
    if not _is_valid_email(cleaned):
        st.session_state.email_feedback_msg = "Please enter a valid email address."
        return
    st.session_state.user_email = cleaned
    st.session_state.confirm_clear_email = False
    st.session_state.email_feedback_msg = ""
    st.session_state.supabase_error_msg = ""
    restored = _load_entries_for_email(cleaned)
    st.session_state.saved_translation_entries = restored


def _on_inline_email_enter():
    _apply_email_from_input(st.session_state.get("inline_save_email_input", ""))


def _switch_or_clear_email_session():
    st.session_state.user_email = ""
    st.session_state.saved_translation_entries = []
    st.session_state.confirm_clear_email = False
    st.session_state.email_feedback_msg = ""
    st.session_state.supabase_error_msg = ""


def _get_custom_tags():
    default_lower = {t.lower() for t in DEFAULT_TAGS}
    return [t for t in st.session_state.available_tags if t.lower() not in default_lower]


def _add_custom_tag():
    raw_val = st.session_state.get("custom_tag_input", "")
    cleaned_tag = " ".join(str(raw_val).strip().split()).title()
    if cleaned_tag:
        existing_map = {t.lower(): t for t in st.session_state.available_tags}
        final_tag = existing_map.get(cleaned_tag.lower(), cleaned_tag)
        if final_tag not in st.session_state.available_tags:
            st.session_state.available_tags.append(final_tag)
        if final_tag not in st.session_state.selected_tags:
            st.session_state.selected_tags.append(final_tag)
        st.session_state.pills_widget_nonce = st.session_state.get("pills_widget_nonce", 0) + 1
        st.session_state.custom_tag_input = ""


def _delete_specific_custom_tag(target_tag: str):
    default_lower = {t.lower() for t in DEFAULT_TAGS}
    if not target_tag or target_tag.lower() in default_lower:
        return
    st.session_state.available_tags = [
        t for t in st.session_state.available_tags if t.lower() != target_tag.lower()
    ]
    st.session_state.selected_tags = [
        t for t in st.session_state.selected_tags if t.lower() != target_tag.lower()
    ]
    st.session_state.pills_widget_nonce = st.session_state.get("pills_widget_nonce", 0) + 1
    st.session_state.remove_tag_nonce = st.session_state.get("remove_tag_nonce", 0) + 1


def _restore_saved_entry(entry_data):
    restored_order = list(entry_data.get("card_order") or TRANSLATIONS.keys())
    st.session_state.active_order = restored_order
    st.session_state.sync_checkboxes_from_order = True
    st.session_state.pending_restore_note = entry_data.get("notes", "")
    st.session_state.pending_restore_tags = list(entry_data.get("tags") or [])
    if "pending_restore_note" in st.session_state:
        st.session_state.study_notes_area = st.session_state.pop("pending_restore_note")
    if "pending_restore_tags" in st.session_state:
        restored_tags = st.session_state.pop("pending_restore_tags")
        active_map = {t.lower(): t for t in st.session_state.available_tags}
        active_restored_tags = []
        for raw_tag in restored_tags:
            cleaned = " ".join(str(raw_tag).strip().split()).title()
            if not cleaned:
                continue
            matched_active = active_map.get(cleaned.lower())
            if matched_active and matched_active not in active_restored_tags:
                active_restored_tags.append(matched_active)
        st.session_state.selected_tags = active_restored_tags
        st.session_state.pills_widget_nonce = st.session_state.get("pills_widget_nonce", 0) + 1
    st.session_state.scroll_trigger_count = st.session_state.get("scroll_trigger_count", 0) + 1


# Place an invisible anchor right below the verse reference input so scrolling lands under Look Up a Verse
st.markdown('<div id="below-look-up-verse-anchor"></div>', unsafe_allow_html=True)

# Run a real iframe script when Apply This Card Order to Top Grid is clicked
scroll_seq = st.session_state.get("scroll_trigger_count", 0)
if scroll_seq > 0:
    st.components.v1.html(
        f"""
        <!-- trigger: {scroll_seq} -->
        <script>
        (function() {{
            const jumpToAnchor = () => {{
                const docs = [document];
                try {{
                    if (window.parent && window.parent.document) {{
                        docs.push(window.parent.document);
                    }}
                }} catch (e) {{}}

                for (const d of docs) {{
                    const anchor = d.getElementById("below-look-up-verse-anchor");
                    if (anchor) {{
                        anchor.scrollIntoView({{ behavior: "smooth", block: "start" }});
                    }}
                    const mainView = d.querySelector('[data-testid="stMain"]');
                    if (mainView) {{
                        mainView.scrollTop = 0;
                    }}
                    const appViewContainer = d.querySelector('[data-testid="stAppViewContainer"]');
                    if (appViewContainer) {{
                        appViewContainer.scrollTop = 0;
                    }}
                }}

                window.scrollTo({{ top: 0, behavior: "smooth" }});
                try {{
                    if (window.parent && window.parent.scrollTo) {{
                        window.parent.scrollTo({{ top: 0, behavior: "smooth" }});
                    }}
                }} catch (e) {{}}
            }};

            jumpToAnchor();
            setTimeout(jumpToAnchor, 90);
            setTimeout(jumpToAnchor, 260);
        }})();
        </script>
        """,
        height=0,
    )
# ------------------------------------------
# END 4A: STATE, TAGS & SUPABASE EMAIL HELPERS
# ------------------------------------------

# ------------------------------------------
# 4B: PERSONAL STUDY NOTES UI
# ------------------------------------------
st.markdown(
    """
    <style>
    .stElementContainer:has(.study-notes-top-marker) {
        display: none !important;
    }
    .stElementContainer:has(.study-notes-top-marker) + .stElementContainer hr {
        margin-top: 0.1rem !important;
        margin-bottom: 0.25rem !important;
    }
    .stElementContainer:has(.study-notes-top-marker) + .stElementContainer + .stElementContainer [data-testid="stHeading"] h2 {
        margin-top: 0 !important;
        padding-top: 0 !important;
        margin-bottom: 0.2rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="study-notes-top-marker"></div>', unsafe_allow_html=True)
st.markdown("---")
st.subheader("📝 Personal Study Notes")
st.write(f"Jot down your thoughts and takeaways for **{verse_query}**:")

user_notes = st.text_area(
    "Study Notes:",
    placeholder="Type your personal insights or observations here...",
    label_visibility="collapsed",
    key="study_notes_area",
)
# ------------------------------------------
# END 4B: PERSONAL STUDY NOTES UI
# ------------------------------------------

# ------------------------------------------
# 4C: TAGS UI (PILLS, ADD & REMOVE)
# ------------------------------------------
st.markdown(
    """
    <style>
    .stElementContainer:has(.compact-remove-tag-marker) {
        margin: 0 !important;
        padding: 0 !important;
        height: 0 !important;
        min-height: 0 !important;
        overflow: hidden !important;
    }
    .stElementContainer:has(.compact-remove-tag-marker) + .stElementContainer {
        margin-top: -0.75rem !important;
        padding-top: 0 !important;
        margin-bottom: 0.15rem !important;
        max-width: 190px !important;
    }
    .stElementContainer:has(.compact-remove-tag-marker) + .stElementContainer [data-testid="stSelectbox"] {
        margin-top: 0 !important;
        padding-top: 0 !important;
    }
    .stElementContainer:has(.compact-remove-tag-marker) + .stElementContainer [data-testid="stSelectbox"] [data-baseweb="select"] > div {
        min-height: 32px !important;
        height: 32px !important;
        font-size: 0.78rem !important;
        border-radius: 7px !important;
    }
    .stElementContainer:has(.compact-remove-tag-marker) + .stElementContainer [data-testid="stSelectbox"] [data-baseweb="select"] span,
    .stElementContainer:has(.compact-remove-tag-marker) + .stElementContainer [data-testid="stSelectbox"] [data-baseweb="select"] div {
        font-size: 0.78rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.components.v1.html(
    """
    <script>
    (function() {
        const disableTagAutocomplete = () => {
            const docs = [document];
            try {
                if (window.parent && window.parent.document) {
                    docs.push(window.parent.document);
                }
            } catch (e) {}

            for (const d of docs) {
                const inputs = d.querySelectorAll('input[aria-label="Add a tag name:"]');
                inputs.forEach((inp) => {
                    inp.setAttribute("autocomplete", "off");
                    inp.setAttribute("autocorrect", "off");
                    inp.setAttribute("autocapitalize", "words");
                    inp.setAttribute("spellcheck", "false");
                    inp.setAttribute("data-lpignore", "true");
                });
            }
        };
        disableTagAutocomplete();
        setTimeout(disableTagAutocomplete, 150);
    })();
    </script>
    """,
    height=0,
)

valid_selected = [
    t for t in st.session_state.selected_tags if t in st.session_state.available_tags
]
pills_key = f"note_theme_pills_{st.session_state.pills_widget_nonce}"
selected_themes = st.pills(
    "Tag Note Theme:",
    st.session_state.available_tags,
    default=valid_selected,
    selection_mode="multi",
    key=pills_key,
)
st.session_state.selected_tags = list(selected_themes) if selected_themes else []

st.text_input(
    "Add a tag name:",
    placeholder="Type a tag name and press Enter or click Add Tag",
    key="custom_tag_input",
    on_change=_add_custom_tag,
)
st.button("Add Tag", key="add_tag_btn", use_container_width=True, on_click=_add_custom_tag)

custom_tags_list = _get_custom_tags()
if custom_tags_list:
    st.markdown('<div class="compact-remove-tag-marker"></div>', unsafe_allow_html=True)
    picked_tag_to_remove = st.selectbox(
        "Remove Tags",
        options=[""] + custom_tags_list,
        format_func=lambda val: "Remove Tags" if val == "" else val,
        label_visibility="collapsed",
        key=f"remove_custom_tag_select_{st.session_state.remove_tag_nonce}",
    )
    if picked_tag_to_remove:
        _delete_specific_custom_tag(picked_tag_to_remove)
        st.rerun()
# ------------------------------------------
# END 4C: TAGS UI (PILLS, ADD & REMOVE)
# ------------------------------------------

# ------------------------------------------
# 4D: EMAIL SAVE, SIGN-OUT & SUPABASE UPSERT
# ------------------------------------------
st.markdown("---")
if st.button("Save Verse Layouts, Notes & Tags", key="save_verse_layout_notes_tags_btn", use_container_width=True):
    if user_notes.strip():
        entry = _build_entry_payload(
            verse_query,
            user_notes,
            list(st.session_state.selected_tags),
            list(active_codes),
        )
        _save_entry_for_visit_only(entry)
        st.caption("Saved for this visit.")
    else:
        st.warning("Please add some notes before saving.")

active_email = _normalize_email(st.session_state.user_email)

if not active_email:
    st.caption(
        "The button above only saves your verse layouts, notes and tags below for this visit. "
        "Don't lose your work. Enter your email below to retrieve your progress everytime you visit. Plus get notified "
        "when new features launch."
    )
    st.text_input(
        "Email address",
        placeholder="you@example.com",
        label_visibility="collapsed",
        key="inline_save_email_input",
        on_change=_on_inline_email_enter,
    )
    if st.session_state.email_feedback_msg:
        st.caption(st.session_state.email_feedback_msg)
    if st.session_state.supabase_error_msg:
        st.error(st.session_state.supabase_error_msg)
    if st.button("Save & Stay Updated", key="inline_save_email_btn", use_container_width=True):
        _draft_notes = (st.session_state.get("study_notes_area", "") or "").strip()
        _draft_tags = list(st.session_state.selected_tags)
        _draft_order = list(active_codes)
        _raw_email = _normalize_email(st.session_state.get("inline_save_email_input", ""))

        if not _raw_email:
            st.error("Enter an email address first.")
        elif not _is_valid_email(_raw_email):
            st.error("Please enter a valid email address.")
        else:
            st.session_state.user_email = _raw_email
            st.session_state.confirm_clear_email = False
            st.session_state.supabase_error_msg = ""

            restored = _load_entries_for_email(_raw_email)
            entries = list(restored)

            if _draft_notes:
                draft_entry = _build_entry_payload(verse_query, _draft_notes, _draft_tags, _draft_order)
                entries = [draft_entry] + [
                    item for item in entries
                    if not (
                        (item.get("verse") or "").strip() == draft_entry["verse"]
                        and (item.get("notes") or "").strip() == draft_entry["notes"]
                        and list(item.get("tags") or []) == draft_entry["tags"]
                        and list(item.get("card_order") or []) == draft_entry["card_order"]
                    )
                ]

            st.session_state.saved_translation_entries = entries
            st.session_state.saved_entries_by_email[_raw_email] = entries

            sb = _get_supabase_client()
            if sb is None:
                st.warning("Saved for this visit, but Supabase secrets are missing.")
            else:
                try:
                    sb.table("users").upsert(
                        {"email": _raw_email, "site_updates": True},
                        on_conflict="email",
                    ).execute()
                    sb.table("user_progress").upsert(
                        {
                            "email": _raw_email,
                            "saved_entries": entries,
                            "study_notes": _draft_notes or (entries[0]["notes"] if entries else ""),
                        },
                        on_conflict="email",
                    ).execute()
                    st.session_state.email_feedback_msg = (
                        f"Saved layout, notes, and {_raw_email} for updates."
                    )
                    st.rerun()
                except Exception as _sb_err:
                    st.session_state.supabase_error_msg = f"Supabase write failed: {_sb_err}"
                    st.error(st.session_state.supabase_error_msg)
    st.markdown(
        '<div style="margin-top: 0.25rem; font-size: 0.85rem;">'
        '<a href="/privacy" target="_self" style="text-decoration: none; color: inherit;">'
        "🔒 Privacy Policy</a></div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <style>
        .stButton > button[kind="primary"] {
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.caption(f"Saved under **{active_email}**")
    if st.session_state.supabase_error_msg:
        st.error(st.session_state.supabase_error_msg)
    if st.button("Sign Out", key="change_email_btn", type="primary", use_container_width=True):
        st.session_state.confirm_clear_email = True

    if st.session_state.confirm_clear_email:
        st.warning(
            "Signing out removes the active email and clears saved items shown on this screen "
            "so someone else on a shared device won't see them. Once database saving is connected, "
            "entering this email again will bring your saved data back."
        )
        c_yes, c_no = st.columns(2)
        with c_yes:
            if st.button("Clear & Sign Out", key="confirm_clear_email_yes", type="primary", use_container_width=True):
                _switch_or_clear_email_session()
                st.rerun()
        with c_no:
            if st.button("Cancel", key="confirm_clear_email_no", use_container_width=True):
                st.session_state.confirm_clear_email = False
                st.rerun()
# ------------------------------------------
# END 4D: EMAIL SAVE, SIGN-OUT & SUPABASE UPSERT
# ------------------------------------------

# ------------------------------------------
# 4E: SAVED VERSE CARDS & REORDERING
# ------------------------------------------
if st.session_state.saved_translation_entries:
    st.markdown("---")
    st.markdown("### 📌 Your Saved Verse Versions")
    pill_style = (
        "display:inline-block; background-color:#EFE9DC; color:#3B3228; "
        "border:1px solid #D6CBB7; border-radius:999px; padding:2px 10px; "
        "font-size:0.82rem; font-weight:500; margin:2px 4px 2px 0;"
    )
    for idx_entry, item in enumerate(st.session_state.saved_translation_entries):
        if idx_entry > 0:
            st.markdown("---")
        order_list = list(item["card_order"]) if item["card_order"] else list(TRANSLATIONS.keys())
        order_display = " → ".join(order_list)
        entry_uid = item.get("saved_id") or f"{idx_entry}_{item['verse']}"
        confirm_del_key = f"confirm_delete_entry_{entry_uid}"
        open_layout_key = f"saved_layout_open_{entry_uid}"
        if open_layout_key not in st.session_state:
            st.session_state[open_layout_key] = False

        st.markdown(f"**{item['verse']}** `{order_display}`")
        st.write(item["notes"])
        if item["tags"]:
            pills_html = "".join(f'<span style="{pill_style}">{tag_name}</span>' for tag_name in item["tags"])
            st.markdown(f"<div>{pills_html}</div>", unsafe_allow_html=True)
        st.write("")

        toggle_label = (
            "▴ Hide This Card Layout"
            if st.session_state[open_layout_key]
            else "↩ Load This Card Layout"
        )
        if st.button(toggle_label, key=f"toggle_saved_layout_{entry_uid}", use_container_width=True):
            st.session_state[open_layout_key] = not st.session_state[open_layout_key]
            st.rerun()

        if st.session_state[open_layout_key]:
            saved_match = re.match(r"^\s*([1-3]?\s*[A-Za-z]+)\s+(\d+):(\d+)\s*$", item["verse"])

            for row_start in range(0, len(order_list), 2):
                saved_cols = st.columns(2)
                for col_offset in range(2):
                    card_idx = row_start + col_offset
                    if card_idx >= len(order_list):
                        break
                    code_key = order_list[card_idx]
                    if code_key not in TRANSLATIONS:
                        continue
                    full_ver_title = FULL_NAMES[code_key]
                    card_verse_text = "Verse not found in this translation."
                    card_ref_inline = item["verse"]
                    if saved_match:
                        sb_name = saved_match.group(1).strip()
                        sc_num = int(saved_match.group(2))
                        sv_num = int(saved_match.group(3))
                        s_df = load_bible_data(TRANSLATIONS[code_key])
                        s_row, s_chap = lookup_verse_row(s_df, sb_name, sc_num, sv_num, code_key)
                        if s_row is not None:
                            st_col = "Text" if "Text" in s_row.index else "text"
                            card_verse_text = s_row[st_col]
                            fmt_book = sb_name.title()
                            card_ref_inline = f"{fmt_book} {s_chap}:{sv_num}"
                            if s_chap != sc_num:
                                card_ref_inline = (
                                    f"{fmt_book} {s_chap}:{sv_num} "
                                    f"(KJV/ASV {fmt_book} {sc_num}:{sv_num})"
                                )
                    with saved_cols[col_offset]:
                        st.markdown(
                            f"""
                            <div class="notepad-card">
                                <div>
                                    <p class="card-title">{full_ver_title}</p>
                                    <p class="card-verse">
                                        "{card_verse_text}"
                                        <span style="font-style: italic; font-weight: normal; color: #5C4B37;"> — {card_ref_inline}</span>
                                    </p>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                        s_l, s_r, s_u, s_d = st.columns(4)
                        with s_l:
                            if card_idx > 0 and card_idx % 2 == 1 and st.button(
                                "◀",
                                key=f"saved_left_{entry_uid}_{code_key}_{card_idx}",
                                use_container_width=True,
                                help="Move Left",
                            ):
                                order_list[card_idx], order_list[card_idx - 1] = (
                                    order_list[card_idx - 1],
                                    order_list[card_idx],
                                )
                                st.session_state.saved_translation_entries[idx_entry]["card_order"] = list(order_list)
                                st.session_state[open_layout_key] = True
                                _sync_active_email_entries()
                                st.rerun()
                        with s_r:
                            if card_idx < len(order_list) - 1 and card_idx % 2 == 0 and st.button(
                                "▶",
                                key=f"saved_right_{entry_uid}_{code_key}_{card_idx}",
                                use_container_width=True,
                                help="Move Right",
                            ):
                                order_list[card_idx], order_list[card_idx + 1] = (
                                    order_list[card_idx + 1],
                                    order_list[card_idx],
                                )
                                st.session_state.saved_translation_entries[idx_entry]["card_order"] = list(order_list)
                                st.session_state[open_layout_key] = True
                                _sync_active_email_entries()
                                st.rerun()
                        with s_u:
                            if card_idx >= 2 and st.button(
                                "▲",
                                key=f"saved_up_{entry_uid}_{code_key}_{card_idx}",
                                use_container_width=True,
                                help="Move Up",
                            ):
                                order_list[card_idx], order_list[card_idx - 2] = (
                                    order_list[card_idx - 2],
                                    order_list[card_idx],
                                )
                                st.session_state.saved_translation_entries[idx_entry]["card_order"] = list(order_list)
                                st.session_state[open_layout_key] = True
                                _sync_active_email_entries()
                                st.rerun()
                        with s_d:
                            if card_idx < len(order_list) - 2 and st.button(
                                "▼",
                                key=f"saved_down_{entry_uid}_{code_key}_{card_idx}",
                                use_container_width=True,
                                help="Move Down",
                            ):
                                order_list[card_idx], order_list[card_idx + 2] = (
                                    order_list[card_idx + 2],
                                    order_list[card_idx],
                                )
                                st.session_state.saved_translation_entries[idx_entry]["card_order"] = list(order_list)
                                st.session_state[open_layout_key] = True
                                _sync_active_email_entries()
                                st.rerun()

            apply_col, delete_col = st.columns([2, 1], vertical_alignment="center")
            with apply_col:
                st.button(
                    "Apply This Card Order to Top Grid",
                    key=f"apply_layout_{entry_uid}",
                    on_click=_restore_saved_entry,
                    args=(item,),
                    use_container_width=True,
                )
            with delete_col:
                if not st.session_state.get(confirm_del_key, False):
                    if st.button(
                        "🗑️ Delete",
                        key=f"btn_delete_saved_{entry_uid}",
                        use_container_width=True,
                    ):
                        st.session_state[confirm_del_key] = True
                        st.session_state[open_layout_key] = True
                        st.rerun()
                else:
                    del_yes, del_no = st.columns(2)
                    with del_yes:
                        if st.button(
                            "Confirm",
                            key=f"btn_confirm_delete_saved_{entry_uid}",
                            type="primary",
                            use_container_width=True,
                        ):
                            st.session_state.saved_translation_entries.pop(idx_entry)
                            st.session_state.pop(confirm_del_key, None)
                            st.session_state.pop(open_layout_key, None)
                            _sync_active_email_entries()
                            st.rerun()
                    with del_no:
                        if st.button(
                            "Cancel",
                            key=f"btn_cancel_delete_saved_{entry_uid}",
                            use_container_width=True,
                        ):
                            st.session_state[confirm_del_key] = False
                            st.session_state[open_layout_key] = True
                            st.rerun()
# ------------------------------------------
# END 4E: SAVED VERSE CARDS & REORDERING
# ------------------------------------------

# ==========================================
# END SECTION 4
# ==========================================
