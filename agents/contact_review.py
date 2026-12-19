import ast
import sqlite3

from pathlib import Path
from datetime import datetime, timezone

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "creators.db"
)


def review_contact(username):

    with sqlite3.connect(DB_PATH) as conn:

        conn.row_factory = sqlite3.Row

        creator = conn.execute("""
            SELECT username, name, profile_url,
                   email_candidates, business_email,
                   email_status
            FROM creators
            WHERE username = ?
        """, (username,)).fetchone()

        if not creator:
            print("Creator not found.")
            return None

        if creator["email_status"] == "verified":
            return creator["business_email"]

        candidates = ast.literal_eval(
            creator["email_candidates"] or "[]"
        )

        if not candidates:
            print("No email candidates available.")
            return None

        print("\nCreator:", creator["name"])
        print("Source:", creator["profile_url"])

        print("\nEmail candidates:")

        for index, address in enumerate(candidates, 1):
            print(f"{index}. {address}")

        choice = input(
            "\nSelect an email number or press Enter to skip: "
        ).strip()

        if not choice.isdigit():
            return None

        index = int(choice) - 1

        if not 0 <= index < len(candidates):
            print("Invalid selection.")
            return None

        email = candidates[index]

        confirmation = input(
            "Have you checked that this address is "
            "currently published for business collaborations? "
            "(yes/no): "
        ).strip().lower()

        if confirmation != "yes":
            print("Contact not approved.")
            return None

        conn.execute("""
            UPDATE creators
            SET business_email = ?,
                email_status = 'verified',
                email_source = ?,
                email_verified_at = ?
            WHERE username = ?
        """, (
            email,
            creator["profile_url"],
            datetime.now(timezone.utc).isoformat(),
            username
        ))

        conn.commit()

        return email