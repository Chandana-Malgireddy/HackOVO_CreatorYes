import sqlite3
import re
from pathlib import Path

from agents.schemas import BrandRequirements

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "creators.db"
)


def search_creators(
    requirements: BrandRequirements,
    limit: int = 20
):

    if requirements.platforms:
        platforms = [
            p.lower() for p in requirements.platforms
        ]

        if "instagram" not in platforms:
            return []

    query = """
        SELECT username, name, niche, bio,
               followers, posts, profile_url,
               is_verified, email_status
        FROM creators
        WHERE 1 = 1
    """

    params = []

    if requirements.min_followers is not None:
        query += " AND followers >= ?"
        params.append(requirements.min_followers)

    if requirements.max_followers is not None:
        query += " AND followers <= ?"
        params.append(requirements.max_followers)

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, params).fetchall()

    candidates = []

    for row in rows:

        creator = dict(row)

        niche = (creator["niche"] or "").lower()
        bio = (creator["bio"] or "").lower()

        score = 0

        for term in requirements.niches:

            term = term.lower().strip()

            if not term:
                continue

            pattern = r"\b" + re.escape(term) + r"\b"

            if re.search(pattern, niche):
                score += 5

            if re.search(pattern, bio):
                score += 3

        # Exclude unrelated creators
        if requirements.niches and score == 0:
            continue

        creator["has_contact_candidate"] = (
            creator["email_status"] == "pending_review"
            or creator["email_status"] == "verified"
        )

        creator["search_score"] = score

        candidates.append(creator)

    candidates.sort(
        key=lambda c: (
            c["search_score"],
            c["has_contact_candidate"]
        ),
        reverse=True
    )

    return candidates[:limit]


if __name__ == "__main__":

    requirements = BrandRequirements(
        niches=["fitness"],
        platforms=["Instagram"],
        min_followers=10000,
        max_followers=500000,
        creator_count=5
    )

    results = search_creators(requirements, limit=5)

    print(f"Found {len(results)} creators\n")

    for creator in results:
        print(
            creator["name"],
            creator["niche"],
            creator["followers"],
            "Score:", creator["search_score"],
            "Contact candidate:",
            creator["has_contact_candidate"]
        )