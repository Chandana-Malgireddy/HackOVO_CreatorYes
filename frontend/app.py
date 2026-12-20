import sys
import sqlite3
import os
import json

from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

import streamlit as st
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv(ROOT_DIR / ".env")

from agents.creator_graph import creator_graph
from agents.schemas import BrandRequirements
from agents.email_agent import generate_email
from agents.email_sender import send_email
from agents.email_receiver import fetch_replies
from agents.response_classifier import classify_reply


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CollabCue | Creator Partnership AI",
    page_icon="🤝",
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
        #4c1d95,
        #7c3aed,
        #9333ea
    );
    padding: 36px;
    border-radius: 24px;
    color: white;
    margin-bottom: 24px;
    box-shadow: 0 8px 24px rgba(124, 58, 237, 0.15);
}

.hero h1 {
    color: white !important;
    font-size: 48px;
    font-weight: 800;
    margin-bottom: 8px;
    letter-spacing: -1px;
}

.hero h2 {
    color: #f3e8ff !important;
    font-size: 26px;
    font-weight: 500;
    margin-bottom: 12px;
}

.hero p {
    color: #f5e9ff;
    font-size: 17px;
    line-height: 1.6;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #ede9fe;
    border-radius: 16px;
    padding: 15px;
    box-shadow: 0 4px 12px rgba(124, 58, 237, 0.05);
}

div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
}

[data-testid="stSidebar"] {
    background-color: #f3e8ff;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

DRAFTS_DIR = ROOT_DIR / "data" / "drafts"
REPLIES_DIR = ROOT_DIR / "data" / "replies"

DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
REPLIES_DIR.mkdir(parents=True, exist_ok=True)

DEMO_RECIPIENT = os.getenv(
    "DEMO_RECIPIENT", ""
).strip()

DEMO_DISCLOSURE = (
    "OVO Hackathon demonstration. "
    "This is not a real collaboration offer."
)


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
    "outreach_drafts": [],
    "draft_context": {}
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# FILE HELPERS
# ==========================================

def read_json_record(path):

    try:

        record = json.loads(
            path.read_text(encoding="utf-8")
        )

        return record if isinstance(record, dict) else None

    except (OSError, json.JSONDecodeError):

        return None


def save_json_record(path, record):

    temp_path = path.with_suffix(".tmp")

    temp_path.write_text(
        json.dumps(
            record,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temp_path.replace(path)


# ==========================================
# EMAIL DRAFT REGENERATION
# ==========================================

def regenerate_outreach_draft(draft, feedback):

    draft_id = draft["draft_id"]

    context = st.session_state.draft_context.get(
        draft_id
    )

    if context is None:

        raise ValueError(
            "Creator context unavailable. "
            "Generate a new email draft."
        )

    requirements = BrandRequirements.model_validate(
        context["requirements"]
    )

    regenerated = generate_email(
        creator=context["creator"],
        requirements=requirements,
        brand_name=draft["brand_name"],
        campaign_details=draft["campaign_details"],
        feedback=feedback
    )

    return {
        "subject": "[DEMO] " + regenerated.subject,
        "body": (
            DEMO_DISCLOSURE
            + "\n\n"
            + regenerated.body
        )
    }


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🤝 CollabCue")

    st.caption("Your AI creator partnership copilot")

    st.divider()

    try:

        total, contacts = database_stats()

        st.metric(
            "Creator profiles",
            f"{total:,}"
        )

        st.metric(
            "Contact candidates",
            f"{contacts:,}"
        )

    except sqlite3.Error:

        st.error("Creator database unavailable.")

    st.divider()

    st.success("Local AI workspace")

    st.caption("Find. Connect. Collaborate.")

    st.divider()

    st.caption(
        "Email delivery is restricted to "
        "authorized demo recipients."
    )


# ==========================================
# HERO SECTION
# ==========================================

# ==========================================
# HERO SECTION
# ==========================================

st.markdown("""
<div class="hero">
<h1>CollabCue</h1>
<h2>Great partnerships start with the right cue.</h2>
<p>Discover creators, personalize outreach, and turn conversations into collaborations.</p>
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

        try:

            with st.spinner("Finding relevant creators..."):

                st.session_state.search_result = (
                    creator_graph.invoke({
                        "user_prompt": user_prompt
                    })
                )

        except Exception as error:

            st.session_state.search_result = None

            st.error(
                f"Creator search failed: "
                f"{type(error).__name__}"
            )


# ==========================================
# 2. DISPLAY CREATOR RECOMMENDATIONS
# ==========================================

result = st.session_state.search_result

if result:

    if result.get("error"):

        st.warning(result["error"])

    else:

        creators = result.get("recommendations", [])

        st.divider()

        col1, col2 = st.columns(2)

        col1.metric(
            "Matching candidates",
            len(result.get("candidates", []))
        )

        col2.metric(
            "Recommended creators",
            len(creators)
        )

        with st.expander(
            "Understood campaign requirements"
        ):

            requirements_data = {
                key: value
                for key, value
                in result["requirements"].items()
                if value is not None and value != []
            }

            st.json(requirements_data)

        st.subheader("Recommended creators")

        if not creators:

            st.info("No matching creators found.")

        for creator in creators:

            with st.container(border=True):

                c1, c2, c3 = st.columns([2, 1, 1])

                with c1:

                    st.subheader(creator["name"])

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

                if url and url.startswith(
                    "https://www.instagram.com/"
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
                f"{len(selected)} creators selected."
            )


# ==========================================
# 4. COLLABORATION OFFER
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
            f"✅ {creator['name']} — "
            f"{creator.get('niche') or 'Unknown'}"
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

            st.warning("Enter your brand name.")

        elif not campaign_details.strip():

            st.warning(
                "Enter the collaboration details."
            )

        elif not DEMO_RECIPIENT:

            st.warning(
                "Configure DEMO_RECIPIENT in .env."
            )

        else:

            requirements = BrandRequirements.model_validate(
                st.session_state.search_result[
                    "requirements"
                ]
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
                            brand_name.strip(),
                            campaign_details
                        )

                        draft_id = str(uuid4())

                        st.session_state.draft_context[
                            draft_id
                        ] = {
                            "creator": creator.copy(),
                            "requirements":
                                requirements.model_dump()
                        }

                        generated_drafts.append({

                            "draft_id": draft_id,

                            "creator": creator["name"],

                            "username": creator["username"],

                            "recipient": DEMO_RECIPIENT,

                            "delivery_mode": "demo",

                            "brand_name": brand_name.strip(),

                            "campaign_details":
                                campaign_details,

                            "subject":
                                "[DEMO] " + draft.subject,

                            "body": (
                                DEMO_DISCLOSURE
                                + "\n\n"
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

            st.session_state.outreach_drafts.extend(
                generated_drafts
            )


# ==========================================
# 5. EMAIL DRAFT REVIEW
# ==========================================

if st.session_state.outreach_drafts:

    st.divider()

    st.header("📨 Review and send emails")

    st.caption(
        "Edit, regenerate, approve or reject "
        "each draft before delivery."
    )


for draft in st.session_state.outreach_drafts:

    draft_id = draft["draft_id"]

    file_path = DRAFTS_DIR / f"{draft_id}.json"

    saved_record = None

    if file_path.exists():

        saved_record = read_json_record(file_path)

        if saved_record is None:

            st.error(
                "Unable to read the saved email draft."
            )

            continue

    status = (
        saved_record.get("status", "pending_review")
        if saved_record
        else "pending_review"
    )

    # Apply regenerated content before widget creation

    revision = st.session_state.pop(
        f"regenerated_{draft_id}",
        None
    )

    if revision and status == "pending_review":

        draft["subject"] = revision["subject"]

        draft["body"] = revision["body"]

        st.session_state[
            f"subject_{draft_id}"
        ] = revision["subject"]

        st.session_state[
            f"body_{draft_id}"
        ] = revision["body"]

    display_record = saved_record or draft

    with st.container(border=True):

        st.subheader(
            f"Email for {draft['creator']}"
        )

        if status == "pending_review":

            st.warning("Awaiting user approval")

        elif status == "approved_draft":

            st.success("Draft approved")

        elif status == "rejected":

            st.error("Draft rejected")

        elif status == "sent":

            st.success("Email sent successfully!")

        else:

            st.warning(f"Delivery status: {status}")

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
        # 6. USER REVIEW
        # ==================================

        if status == "pending_review":

            st.caption(
                "✏️ You can edit the subject and "
                "message directly before approving."
            )

            with st.expander(
                "✨ Regeneration feedback"
            ):

                feedback = st.text_area(
                    "What would you like to improve?",
                    placeholder=(
                        "Make the personalization "
                        "more relevant to the product..."
                    ),
                    key=f"feedback_{draft_id}"
                )

            col1, col2, col3 = st.columns(3)

            with col1:

                approve_clicked = st.button(
                    "✅ Approve",
                    key=f"approve_{draft_id}",
                    type="primary"
                )

            with col2:

                regenerate_clicked = st.button(
                    "🔄 Regenerate",
                    key=f"regenerate_{draft_id}",
                    disabled=(
                        draft_id not in
                        st.session_state.draft_context
                    )
                )

            with col3:

                reject_clicked = st.button(
                    "❌ Reject",
                    key=f"reject_{draft_id}"
                )


            # APPROVE DRAFT

            if approve_clicked:

                if not subject.strip() or not body.strip():

                    st.error(
                        "Subject and message are required."
                    )

                elif "\n" in subject or "\r" in subject:

                    st.error(
                        "Subject must be a single line."
                    )

                elif draft["campaign_details"] not in body:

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

                    save_json_record(
                        file_path,
                        record
                    )

                    st.rerun()


            # REGENERATE DRAFT

            elif regenerate_clicked:

                try:

                    with st.spinner(
                        f"Regenerating email for "
                        f"{draft['creator']}..."
                    ):

                        regenerated = (
                            regenerate_outreach_draft(
                                draft,
                                feedback
                            )
                        )

                    st.session_state[
                        f"regenerated_{draft_id}"
                    ] = regenerated

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Regeneration failed: "
                        f"{type(error).__name__}"
                    )


            # REJECT DRAFT

            elif reject_clicked:

                record = {

                    **draft,

                    "subject": subject,

                    "body": body,

                    "status": "rejected",

                    "rejected_at": datetime.now(
                        timezone.utc
                    ).isoformat()

                }

                save_json_record(
                    file_path,
                    record
                )

                st.rerun()


        # ==================================
        # 7. SEND APPROVED EMAIL
        # ==================================

        elif status == "approved_draft":

            st.write(
                f"**Actual recipient:** "
                f"{DEMO_RECIPIENT}"
            )

            authorized_recipient = bool(

                DEMO_RECIPIENT

                and str(
                    saved_record.get("recipient") or ""
                ).strip().lower()
                == DEMO_RECIPIENT.lower()

                and saved_record.get("delivery_mode") == "demo"

            )

            if not authorized_recipient:

                st.error(
                    "Recipient does not match the "
                    "authorized demo inbox."
                )

            confirmed = st.checkbox(
                "I authorize sending this email "
                "to the displayed test inbox.",
                key=f"confirm_{draft_id}"
            )

            col1, col2 = st.columns(2)

            with col1:

                send_clicked = st.button(
                    "📨 Send email",
                    key=f"send_{draft_id}",
                    type="primary",
                    disabled=(
                        not confirmed
                        or not authorized_recipient
                    )
                )

            with col2:

                revoke_clicked = st.button(
                    "Cancel approval",
                    key=f"revoke_{draft_id}"
                )

            if send_clicked:

                try:

                    with st.spinner("Sending email..."):

                        send_email(
                            file_path,
                            confirmed=True
                        )

                except Exception as error:

                    st.error(
                        f"Sending failed: "
                        f"{type(error).__name__}. "
                        "Check Gmail Sent before retrying."
                    )

                else:

                    st.rerun()

            elif revoke_clicked:

                saved_record["status"] = "rejected"

                saved_record["rejected_at"] = (
                    datetime.now(
                        timezone.utc
                    ).isoformat()
                )

                save_json_record(
                    file_path,
                    saved_record
                )

                st.rerun()


        # ==================================
        # 8. FINAL DRAFT STATUS
        # ==================================

        elif status == "rejected":

            st.info(
                "This draft has been rejected and "
                "cannot be sent. Generate a new "
                "draft if you wish to reconsider."
            )

        elif status == "sent":

            st.caption(
                f"Sent to: "
                f"{saved_record.get('recipient', '')}"
            )

        else:

            st.warning(
                "Check Gmail Sent before retrying."
            )


# ==========================================
# 9. CREATOR REPLY MONITORING
# ==========================================

def load_sent_campaigns():

    campaigns = {}

    for path in DRAFTS_DIR.glob("*.json"):

        record = read_json_record(path)

        if not record:
            continue

        if record.get("status") != "sent":
            continue

        if record.get("delivery_mode") != "demo":
            continue

        recipient = str(
            record.get("recipient") or ""
        ).strip().lower()

        if (
            not DEMO_RECIPIENT
            or recipient != DEMO_RECIPIENT.lower()
        ):
            continue

        draft_id = record.get("draft_id")

        if draft_id:

            campaigns[draft_id] = record

    return campaigns


def load_campaign_replies(sent_campaigns):

    replies = []

    for path in REPLIES_DIR.glob("*.json"):

        record = read_json_record(path)

        if not record:
            continue

        if record.get("draft_id") not in sent_campaigns:
            continue

        replies.append((path, record))

    replies.sort(
        key=lambda item: item[0].stat().st_mtime,
        reverse=True
    )

    return replies


st.divider()

st.header("📬 Creator conversations")

st.caption(
    "Monitor creator replies, understand their intent "
    "and review proposed collaboration terms."
)

sent_campaigns = load_sent_campaigns()

replies = load_campaign_replies(
    sent_campaigns
)


# ==========================================
# 10. REFRESH INBOX
# ==========================================

col1, col2 = st.columns(2)

with col1:

    refresh_inbox = st.button(
        "🔄 Check for new replies",
        type="primary",
        disabled=not sent_campaigns,
        key="refresh_creator_inbox"
    )


if refresh_inbox:

    before = {
        path.name
        for path, _ in replies
    }

    try:

        with st.spinner(
            "Checking your authorized demo inbox..."
        ):

            fetch_replies()

        replies = load_campaign_replies(
            sent_campaigns
        )

        after = {
            path.name
            for path, _ in replies
        }

        new_count = len(after - before)

        if new_count:

            st.success(
                f"{new_count} new replies retrieved."
            )

        else:

            st.info(
                "No additional matching replies were saved."
            )

    except Exception as error:

        st.error(
            f"Inbox check failed: "
            f"{type(error).__name__}"
        )


# ==========================================
# 11. AUTOMATIC AI INTERPRETATION
# ==========================================

with col2:

    analyze_pending = st.button(
        "✨ Analyze pending replies",
        disabled=not any(
            record.get("status") == "unclassified"
            for _, record in replies
        ),
        key="analyze_pending_replies"
    )


if analyze_pending or refresh_inbox:

    analyzed_count = 0

    for path, record in replies:

        if record.get("status") != "unclassified":

            continue

        try:

            with st.spinner(
                f"Analyzing reply from "
                f"{record.get('creator', 'Creator')}..."
            ):

                interpretation = classify_reply(
                    record,
                    strategy="llm_only"
                )

                record["interpretation"] = interpretation

                record["status"] = "classified"

                record["classified_at"] = (
                    datetime.now(
                        timezone.utc
                    ).isoformat()
                )

                save_json_record(
                    path,
                    record
                )

                analyzed_count += 1

        except Exception as error:

            st.error(
                f"Classification failed: {error}"
            )

            st.exception(error)

    replies = load_campaign_replies(
        sent_campaigns
    )

    st.success(
        f"{analyzed_count} replies analyzed."
    )


# ==========================================
# 12. CAMPAIGN SUMMARY
# ==========================================

interpreted_replies = [

    record

    for _, record in replies

    if record.get("status") == "classified"

    and isinstance(
        record.get("interpretation"),
        dict
    )

]

accepted_count = sum(

    record["interpretation"].get("category")
    == "accepted"

    for record in interpreted_replies

)

counteroffer_count = sum(

    record["interpretation"].get("category")
    == "counteroffer"

    for record in interpreted_replies

)

pending_count = sum(

    record.get("status") == "unclassified"

    for _, record in replies

)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Emails sent",
    len(sent_campaigns)
)

col2.metric(
    "Replies received",
    len(replies)
)

col3.metric(
    "Acceptance replies",
    accepted_count
)

col4.metric(
    "Counteroffers",
    counteroffer_count
)

if pending_count:

    st.info(
        f"{pending_count} replies awaiting analysis."
    )


# ==========================================
# 13. CAMPAIGN DELIVERY TRACKER
# ==========================================

if sent_campaigns:

    with st.expander("📨 Sent campaign emails"):

        for draft_id, campaign in sent_campaigns.items():

            related_replies = [

                record

                for _, record in replies

                if record.get("draft_id") == draft_id

            ]

            with st.container(border=True):

                st.write(
                    campaign.get("creator", "Creator")
                )

                st.caption(
                    campaign.get("subject", "")
                )

                if related_replies:

                    st.success(
                        f"{len(related_replies)} "
                        "reply(s) received"
                    )

                else:

                    st.info("Awaiting creator reply")


# ==========================================
# 14. RESPONSE CATEGORIES
# ==========================================

CATEGORY_LABELS = {

    "accepted":
        "✅ Accepted",

    "declined":
        "❌ Declined",

    "counteroffer":
        "💰 Counteroffer",

    "question":
        "❓ Question",

    "conditional_interest":
        "🤝 Conditional interest",

    "unclear":
        "⚠️ Needs clarification"

}


HUMAN_ACTIONS = {

    "accepted": [
        "Confirm collaboration",
        "Clarify final agreement",
        "Review later"
    ],

    "declined": [
        "Close conversation",
        "Acknowledge decline",
        "Review later"
    ],

    "counteroffer": [
        "Accept proposed terms",
        "Prepare revised offer",
        "Request pricing clarification",
        "Decline proposed terms",
        "Review later"
    ],

    "question": [
        "Answer creator question",
        "Request additional details",
        "Review later"
    ],

    "conditional_interest": [
        "Review creator conditions",
        "Request clarification",
        "Review later"
    ],

    "unclear": [
        "Request clarification",
        "Review later"
    ]

}


if not sent_campaigns:

    st.info(
        "Send an approved demo email to begin "
        "monitoring creator conversations."
    )

elif not replies:

    st.info(
        "No replies received yet. Reply to your "
        "demo email and check for new replies."
    )


# ==========================================
# 15. DISPLAY CREATOR REPLIES
# ==========================================

for path, record in replies:

    reply_key = path.stem

    creator_name = record.get(
        "creator",
        "Creator"
    )

    interpretation = record.get(
        "interpretation"
    ) or {}

    category = interpretation.get(
        "category",
        "unclear"
    )

    with st.container(border=True):

        st.subheader(creator_name)

        st.caption(
            record.get("subject", "Creator reply")
        )

        st.caption(
            record.get("received_date", "")
        )

        st.write("**Original collaboration offer**")

        st.text(
            record.get("original_offer", "")
        )

        st.write("**Creator's response**")

        st.text(
            record.get("reply_body", "")
        )

        if record.get("status") != "classified":

            st.warning("Awaiting AI interpretation")

            continue

        category_label = CATEGORY_LABELS.get(
            category,
            "⚠️ Needs clarification"
        )

        if category == "accepted":

            st.success(category_label)

        elif category == "declined":

            st.error(category_label)

        elif category in [
            "counteroffer",
            "conditional_interest",
            "unclear"
        ]:

            st.warning(category_label)

        else:

            st.info(category_label)


        # SUPPORTING EVIDENCE

        evidence = interpretation.get("evidence")

        if evidence:

            st.write("**Supporting evidence**")

            st.text(evidence)

        else:

            st.caption(
                "No validated evidence is available. "
                "User review is required."
            )


        # ==================================
        # 16. COUNTEROFFER ANALYSIS
        # ==================================

        if category == "counteroffer":

            st.markdown("### 💰 Negotiation analysis")

            original = interpretation.get(
                "original_amount"
            )

            requested = interpretation.get(
                "requested_amount"
            )

            difference = interpretation.get(
                "amount_difference"
            )

            percentage = interpretation.get(
                "percentage_change"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(

                "Original offer",

                f"${original:,.2f}"

                if original is not None

                else "Not specified"

            )

            col2.metric(

                "Requested amount",

                f"${requested:,.2f}"

                if requested is not None

                else "Not specified"

            )

            col3.metric(

                "Proposed change",

                f"${difference:+,.2f}"

                if difference is not None

                else "Not available"

            )

            if percentage is not None:

                st.write(
                    f"**Percentage change:** "
                    f"{percentage:+.2f}%"
                )

            if interpretation.get("ambiguous_price"):

                st.warning(
                    "Ambiguous pricing detected. "
                    "Clarify the applicable rate."
                )

            elif requested is None:

                st.info(
                    "No single requested price could "
                    "be established. Review manually."
                )


        # ==================================
        # 17. RECOMMENDED ACTION
        # ==================================

        st.markdown("### Recommended next step")

        st.write(
            interpretation.get(
                "recommended_action",
                "Review the conversation manually."
            )
        )

        st.caption(
            "Classification method: "
            + interpretation.get(
                "classification_method",
                "Unknown"
            )
        )


        # ==================================
        # 18. USER DECISION
        # ==================================

        st.markdown("### Your decision")

        existing_decision = record.get(
            "human_decision"
        )

        if existing_decision:

            st.success(
                "Recorded decision: "
                + existing_decision.get(
                    "action",
                    "Reviewed"
                )
            )

            if existing_decision.get("notes"):

                st.text(
                    existing_decision["notes"]
                )

        available_actions = list(

            HUMAN_ACTIONS.get(
                category,
                HUMAN_ACTIONS["unclear"]
            )

        )

        # Prevent acceptance of unresolved pricing terms

        if (

            category == "counteroffer"

            and (
                interpretation.get("ambiguous_price")
                or interpretation.get("requested_amount")
                is None
            )

        ):

            available_actions = [

                action

                for action in available_actions

                if action != "Accept proposed terms"

            ]

        with st.form(
            key=f"decision_form_{reply_key}"
        ):

            action = st.selectbox(
                "Choose next action",
                options=available_actions,
                key=f"action_{reply_key}"
            )

            notes = st.text_area(
                "Decision notes",
                placeholder=(
                    "Record your decision, proposed "
                    "terms or questions."
                ),
                key=f"notes_{reply_key}"
            )

            confirmed_decision = st.checkbox(
                "I have reviewed the original "
                "offer and creator's response.",
                key=f"reviewed_{reply_key}"
            )

            save_decision = st.form_submit_button(
                "Save decision",
                type="primary"
            )

        if save_decision:

            if not confirmed_decision:

                st.warning(
                    "Please confirm that you "
                    "reviewed the conversation."
                )

            else:

                record["human_decision"] = {

                    "action": action,

                    "notes": notes,

                    "reviewed_at": datetime.now(
                        timezone.utc
                    ).isoformat()

                }

                save_json_record(
                    path,
                    record
                )

                st.success(
                    "Decision saved successfully."
                )

        st.caption(
            "Decisions are saved locally. "
            "No follow-up email is sent automatically."
        )