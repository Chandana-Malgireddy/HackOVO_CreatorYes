import sys
import sqlite3
import os
import json

from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

import streamlit as st


ROOT_DIR = Path(__file__).resolve().parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agents.creator_graph import creator_graph
from agents.schemas import BrandRequirements
from agents.email_agent import generate_email
from agents.email_sender import send_email


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CreatorYes",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #faf8ff;
}

.hero {
    background: linear-gradient(
        120deg,
        #7c3aed,
        #a855f7,
        #ec4899
    );
    padding: 32px;
    border-radius: 20px;
    color: white;
    margin-bottom: 24px;
}

.hero h1 {
    color: white !important;
    font-size: 42px;
    margin-bottom: 8px;
}

.hero p {
    color: #f5e9ff;
    font-size: 17px;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #ede9fe;
    border-radius: 16px;
    padding: 15px;
}

div.stButton > button {
    border-radius: 10px;
}

[data-testid="stSidebar"] {
    background-color: #f3e8ff;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# DATABASE STATISTICS
# ==========================================

@st.cache_data(ttl=60)
def database_stats():

    db_path = ROOT_DIR / "data" / "creators.db"

    with sqlite3.connect(db_path) as conn:

        total = conn.execute(
            "SELECT COUNT(*) FROM creators"
        ).fetchone()[0]

        contacts = conn.execute("""
            SELECT COUNT(*)
            FROM creators
            WHERE email_status IN (
                'pending_review',
                'verified'
            )
        """).fetchone()[0]

    return total, contacts


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "search_result": None,
    "selected_creators": [],
    "outreach_drafts": []
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


DRAFTS_DIR = ROOT_DIR / "data" / "drafts"

DRAFTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

DEMO_RECIPIENT = os.getenv(
    "DEMO_RECIPIENT", ""
).strip()


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("✨ CreatorYes")

    st.caption("Creator collaboration workspace")

    st.divider()

    total, contacts = database_stats()

    st.metric(
        "Creator profiles",
        f"{total:,}"
    )

    st.metric(
        "Contact candidates",
        f"{contacts:,}"
    )

    st.divider()

    st.success("Local AI workspace")

    st.caption(
        "Email delivery is restricted to "
        "authorized demo recipients."
    )


# ==========================================
# HERO SECTION
# ==========================================

st.markdown("""
<div class="hero">
    <h1>Find your next creator partnership.</h1>
    <p>
        Discover relevant creators and start
        meaningful brand collaborations.
    </p>
</div>
""", unsafe_allow_html=True)


# ==========================================
# 1. CREATOR DISCOVERY
# ==========================================

st.subheader("🔎 Discover creators")

with st.form("creator_search"):

    user_prompt = st.text_area(
        "What creators are you looking for?",
        placeholder=(
            "Find five beauty creators who focus "
            "on makeup tutorials and skincare..."
        ),
        height=110
    )

    search_button = st.form_submit_button(
        "✨ Find creators",
        type="primary"
    )


if search_button:

    if not user_prompt.strip():

        st.warning(
            "Please enter your campaign requirements."
        )

    else:

        st.session_state.selected_creators = []

        st.session_state.pop(
            "creator_selection",
            None
        )

        with st.spinner("Finding relevant creators..."):

            st.session_state.search_result = (
                creator_graph.invoke({
                    "user_prompt": user_prompt
                })
            )


# ==========================================
# 2. DISPLAY RECOMMENDATIONS
# ==========================================

result = st.session_state.search_result

if result:

    if result.get("error"):

        st.warning(result["error"])

    else:

        creators = result.get(
            "recommendations", []
        )

        st.divider()

        col1, col2 = st.columns(2)

        with col1:

            st.metric(
                "Matching candidates",
                len(result.get("candidates", []))
            )

        with col2:

            st.metric(
                "Recommended creators",
                len(creators)
            )

        with st.expander(
            "Understood campaign requirements"
        ):

            requirements = {
                key: value
                for key, value
                in result["requirements"].items()
                if value is not None and value != []
            }

            st.json(requirements)

        st.subheader("Recommended creators")

        if not creators:
            st.info("No matching creators found.")

        for creator in creators:

            with st.container(border=True):

                c1, c2, c3 = st.columns([2, 1, 1])

                with c1:

                    st.markdown(
                        f"### {creator['name']}"
                    )

                    st.caption(
                        f"@{creator['username']}"
                    )

                    st.write(
                        creator.get("niche")
                        or "Uncategorized"
                    )

                with c2:

                    followers = creator.get("followers")

                    st.metric(
                        "Followers",
                        f"{int(followers):,}"
                        if followers is not None
                        else "Unknown"
                    )

                with c3:

                    st.metric(
                        "Text relevance",
                        f"{creator['similarity_score']:.3f}"
                    )

                st.caption(
                    "📩 Email candidate available"
                )

                url = creator.get("profile_url")

                if (
                    url
                    and url.startswith(
                        "https://www.instagram.com/"
                    )
                ):

                    st.link_button(
                        "View Instagram profile",
                        url
                    )

        # ==================================
        # 3. CREATOR SELECTION
        # ==================================

        st.divider()

        creator_map = {
            creator["username"]: creator
            for creator in creators
        }

        selected = st.multiselect(
            "Select creators for outreach",
            options=list(creator_map.keys()),
            format_func=lambda username:
                creator_map[username]["name"],
            key="creator_selection"
        )

        st.session_state.selected_creators = [
            creator_map[username]
            for username in selected
        ]

        if selected:

            st.success(
                f"{len(selected)} creators selected. "
                "Prepare your collaboration offer below."
            )


# ==========================================
# 4. INLINE COLLABORATION FORM
# ==========================================

selected_creators = (
    st.session_state.selected_creators
)

if selected_creators:

    st.divider()

    st.header("💌 Prepare collaboration offer")

    st.subheader("Selected creators")

    for creator in selected_creators:

        st.write(
            f"✅ {creator['name']} "
            f"— {creator.get('niche') or 'Unknown'}"
        )

    with st.form("campaign_details"):

        brand_name = st.text_input(
            "Brand name",
            placeholder="GlowPure"
        )

        campaign_details = st.text_area(
            "Collaboration offer",
            placeholder=(
                "We are offering $800 for one "
                "Instagram Reel promoting our "
                "new moisturizer."
            ),
            height=120
        )

        st.info(
            f"Demo recipient: "
            f"{DEMO_RECIPIENT or 'Not configured'}"
        )

        generate_button = st.form_submit_button(
            "✨ Generate personalized emails",
            type="primary"
        )

    if generate_button:

        if not brand_name.strip():

            st.warning("Enter the brand name.")

        elif not campaign_details.strip():

            st.warning(
                "Enter the collaboration details."
            )

        elif not DEMO_RECIPIENT:

            st.warning(
                "Configure DEMO_RECIPIENT in .env."
            )

        else:

            requirements = (
                BrandRequirements.model_validate(
                    st.session_state.search_result[
                        "requirements"
                    ]
                )
            )

            generated_drafts = []

            for creator in selected_creators:

                with st.spinner(
                    f"Preparing email for "
                    f"{creator['name']}..."
                ):

                    try:

                        draft = generate_email(
                            creator,
                            requirements,
                            brand_name,
                            campaign_details
                        )

                        generated_drafts.append({

                            "draft_id": str(uuid4()),

                            "creator": creator["name"],

                            "username": creator["username"],

                            "recipient": DEMO_RECIPIENT,

                            "delivery_mode": "demo",

                            "brand_name": brand_name,

                            "campaign_details":
                                campaign_details,

                            "subject":
                                "[DEMO] " + draft.subject,

                            "body": (
                                "OVO Hackathon demonstration. "
                                "This is not a real "
                                "collaboration offer.\n\n"
                                + draft.body
                            ),

                            "status": "pending_review"
                        })

                    except Exception as error:

                        st.error(
                            f"Generation failed for "
                            f"{creator['name']}: "
                            f"{type(error).__name__}"
                        )

            st.session_state.outreach_drafts = (
                generated_drafts
            )


# ==========================================
# 5. INLINE EMAIL REVIEW
# ==========================================

if st.session_state.outreach_drafts:

    st.divider()

    st.header("📨 Review and send emails")


for draft in st.session_state.outreach_drafts:

    draft_id = draft["draft_id"]

    file_path = (
        DRAFTS_DIR / f"{draft_id}.json"
    )

    if file_path.exists():

        saved_record = json.loads(
            file_path.read_text(
                encoding="utf-8"
            )
        )

        status = saved_record["status"]

    else:

        status = "pending_review"
        saved_record = None

    display_record = saved_record or draft

    with st.container(border=True):

        st.subheader(
            f"Email for {draft['creator']}"
        )

        editable = status == "pending_review"

        subject = st.text_input(
            "Subject",
            value=display_record["subject"],
            key=f"subject_{draft_id}",
            disabled=not editable
        )

        body = st.text_area(
            "Email message",
            value=display_record["body"],
            height=320,
            key=f"body_{draft_id}",
            disabled=not editable
        )

        # ==================================
        # 6. HUMAN APPROVAL
        # ==================================

        if status == "pending_review":

            st.warning("Awaiting human approval")

            if st.button(
                "Approve draft",
                key=f"approve_{draft_id}"
            ):

                if draft["campaign_details"] not in body:

                    st.error(
                        "Preserve the original "
                        "collaboration offer."
                    )

                elif not subject.startswith("[DEMO]"):

                    st.error(
                        "Keep the demo subject label."
                    )

                elif (
                    "This is not a real collaboration offer."
                    not in body
                ):

                    st.error(
                        "Keep the demo disclosure."
                    )

                else:

                    record = {
                        **draft,

                        "subject": subject,

                        "body": body,

                        "status": "approved_draft",

                        "created_at": datetime.now(
                            timezone.utc
                        ).isoformat()
                    }

                    file_path.write_text(
                        json.dumps(
                            record,
                            indent=2
                        ),
                        encoding="utf-8"
                    )

                    st.rerun()

        # ==================================
        # 7. SEND APPROVED EMAIL
        # ==================================

        elif status == "approved_draft":

            st.success("Draft approved")

            st.write(
                f"**Actual recipient:** "
                f"{DEMO_RECIPIENT}"
            )

            confirmed = st.checkbox(
                "I authorize sending this email "
                "to the displayed test inbox.",
                key=f"confirm_{draft_id}"
            )

            if st.button(
                "📨 Send email",
                key=f"send_{draft_id}",
                type="primary",
                disabled=(
                    not confirmed
                    or not DEMO_RECIPIENT
                )
            ):

                with st.spinner("Sending email..."):

                    send_email(
                        file_path,
                        confirmed=True
                    )

                st.rerun()

        # ==================================
        # 8. DELIVERY CONFIRMATION
        # ==================================

        elif status == "sent":

            st.success(
                "Email sent successfully!"
            )

            st.caption(
                f"Sent to: "
                f"{saved_record['recipient']}"
            )

        else:

            st.warning(
                f"Delivery status: {status}. "
                "Check Gmail Sent before retrying."
            )