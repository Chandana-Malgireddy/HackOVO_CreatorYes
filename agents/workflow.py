from agents.requirement_agent import extract_requirements
from agents.search_creator import search_creators
from agents.local_ranker import rank_creators
from agents.contact_review import review_contact
from agents.draft_review import review_email_draft

import json
import re

from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone


def run_workflow(user_prompt):

    # 1. Understand brand requirements
    print("\nUnderstanding brand requirements...")

    requirements = extract_requirements(user_prompt)

    print("\nExtracted requirements:")
    print(requirements.model_dump_json(indent=2))

    if not requirements.niches:
        print("\nPlease specify your target creator niche.")
        return []

    # 2. Search creator database
    print("\nSearching creator database...")

    candidates = search_creators(
        requirements,
        limit=10000
    )

    candidates = [
        creator for creator in candidates
        if creator["has_contact_candidate"]
    ]

    if not candidates:
        print("No matching creators with contact candidates.")
        return []

    # 3. Rank creators
    creators = rank_creators(
        user_prompt,
        candidates,
        top_k=requirements.creator_count or 5
    )

    # 4. Display recommendations
    print(f"\nFound {len(creators)} creators")

    for index, creator in enumerate(creators, 1):

        print(f"\n{index}. {creator['name']}")
        print("Niche:", creator["niche"])
        print("Followers:", creator["followers"])
        print("Profile:", creator["profile_url"])
        print("Similarity:", creator["similarity_score"])

    # 5. Human-in-the-loop selection
    selection = input(
        "\nSelect creators by number, separated by commas: "
    ).strip()

    if not selection:
        print("No creators selected.")
        return []

    # 6. Choose delivery mode
    mode = input(
        "\nSelect mode (demo/live): "
    ).strip().lower()

    if mode not in ["demo", "live"]:
        print("Invalid mode.")
        return []

    demo_email = None

    if mode == "demo":

        demo_email = input(
            "Enter your authorized test recipient email: "
        ).strip()

        if not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            demo_email
        ):
            print("Invalid email address.")
            return []

        consent = input(
            "Is this your inbox or a consenting test recipient? "
            "(yes/no): "
        ).strip().lower()

        if consent != "yes":
            return []

    selected_creators = []
    seen = set()

    # 7. Process selected creators
    for value in selection.split(","):

        value = value.strip()

        if not value.isdigit():
            continue

        index = int(value) - 1

        if not 0 <= index < len(creators):
            print(f"Invalid selection: {value}")
            continue

        if index in seen:
            continue

        seen.add(index)

        creator = creators[index].copy()

        if mode == "demo":

            creator["outreach_email"] = demo_email
            creator["delivery_mode"] = "demo"

            selected_creators.append(creator)

        else:

            email = review_contact(creator["username"])

            if email:

                creator["business_email"] = email
                creator["outreach_email"] = email
                creator["delivery_mode"] = "live"

                selected_creators.append(creator)

    print(
        f"\nSuccessfully selected "
        f"{len(selected_creators)} creators "
        f"in {mode} mode."
    )

    for creator in selected_creators:
        print("Selected:", creator["name"])

    if not selected_creators:
        return []

    # 8. Collect campaign details
    brand_name = input(
        "\nEnter your brand name: "
    ).strip()

    campaign_details = input(
        "Describe your collaboration offer: "
    ).strip()

    if not brand_name or not campaign_details:
        print("Brand name and campaign details are required.")
        return selected_creators

    # 9. Prepare draft storage
    drafts_dir = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "drafts"
    )

    drafts_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    approved_drafts = []

    # 10. Generate and review personalized emails
    for creator in selected_creators:

        print(
            f"\nPreparing email for {creator['name']}..."
        )

        try:

            draft = review_email_draft(
                creator,
                requirements,
                brand_name,
                campaign_details,
                mode
            )

        except Exception as error:

            print(
                "Email review failed:",
                type(error).__name__
            )

            continue

        # Rejected drafts are not saved
        if draft is None:
            continue

        # 11. Save approved draft
        draft_id = str(uuid4())

        record = {
            "draft_id": draft_id,
            "creator": creator["name"],
            "username": creator["username"],
            "recipient": creator["outreach_email"],
            "delivery_mode": mode,
            "brand_name": brand_name,
            "campaign_details": campaign_details,
            "subject": draft.subject,
            "body": draft.body,
            "status": "approved_draft",
            "created_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        file_path = drafts_dir / f"{draft_id}.json"

        file_path.write_text(
            json.dumps(record, indent=2),
            encoding="utf-8"
        )

        approved_drafts.append(record)

        print("Approved draft saved successfully.")

    # 12. Display workflow summary
    print("\n" + "=" * 40)
    print("WORKFLOW SUMMARY")
    print("=" * 40)

    print("Creators recommended:", len(creators))
    print("Creators selected:", len(selected_creators))
    print("Approved drafts:", len(approved_drafts))
    print("Emails sent: 0")

    return approved_drafts


if __name__ == "__main__":

    prompt = input(
        "What creators are you looking for? "
    )

    run_workflow(prompt)