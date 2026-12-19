import os
import ssl
import json
import re
import imaplib
import hashlib

from email import policy
from email.parser import BytesParser
from email.utils import parseaddr
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(override=True)

DATA_DIR = (
    Path(__file__).resolve().parent.parent / "data"
)

DRAFTS_DIR = DATA_DIR / "drafts"
REPLIES_DIR = DATA_DIR / "replies"

REPLIES_DIR.mkdir(parents=True, exist_ok=True)


def extract_reply_body(message):

    body_part = message.get_body(
        preferencelist=("plain",)
    )

    if body_part is None:
        return ""

    body = body_part.get_content()

    lines = []

    for line in body.splitlines():

        # Remove common quoted-email sections
        if re.match(r"^On .*wrote:\s*$", line.strip()):
            break

        if "-----Original Message-----" in line:
            break

        if line.lstrip().startswith(">"):
            continue

        lines.append(line)

    return "\n".join(lines).strip()


def get_sent_drafts():

    drafts = []

    for path in DRAFTS_DIR.glob("*.json"):

        record = json.loads(
            path.read_text(encoding="utf-8")
        )

        if (
            record.get("status") == "sent"
            and record.get("delivery_mode") == "demo"
            and record.get("conversation_ref")
        ):
            drafts.append(record)

    return drafts


def fetch_replies():

    sender = os.getenv("SMTP_EMAIL")

    password = os.getenv(
        "SMTP_PASSWORD", ""
    ).replace(" ", "")

    drafts = get_sent_drafts()

    if not drafts:
        print("No sent campaigns found.")
        return []

    new_replies = []

    with imaplib.IMAP4_SSL(
        os.getenv("IMAP_HOST", "imap.gmail.com"),
        int(os.getenv("IMAP_PORT", "993")),
        ssl_context=ssl.create_default_context(),
        timeout=30
    ) as server:

        server.login(sender, password)

        # Read-only access to avoid changing inbox state
        server.select("INBOX", readonly=True)

        for draft in drafts:

            reference = draft["conversation_ref"]
            recipient = draft["recipient"]

            print(
                f"\nChecking replies for "
                f"{draft['creator']}..."
            )

            status, matches = server.uid(
                "search",
                None,
                "FROM", f'"{recipient}"',
                "SUBJECT", f'"{reference}"'
            )

            if status != "OK":
                continue

            for uid in matches[0].split():

                status, data = server.uid(
                    "fetch",
                    uid,
                    "(BODY.PEEK[])"
                )

                if status != "OK":
                    continue

                raw_message = next(
                    (
                        item[1] for item in data
                        if isinstance(item, tuple)
                    ),
                    None
                )

                if not raw_message:
                    continue

                message = BytesParser(
                    policy=policy.default
                ).parsebytes(raw_message)

                subject = str(
                    message.get("Subject", "")
                )

                reply_sender = parseaddr(
                    str(message.get("From", ""))
                )[1]

                # Verify the conversation and sender
                if reply_sender.lower() != recipient.lower():
                    continue

                if f"[Ref: {reference}]" not in subject:
                    continue

                reply_id = str(
                    message.get("Message-ID") or uid.decode()
                )

                file_id = hashlib.sha256(
                    f"{draft['draft_id']}:{reply_id}".encode()
                ).hexdigest()

                reply_path = (
                    REPLIES_DIR / f"{file_id}.json"
                )

                # Avoid processing the same reply twice
                if reply_path.exists():
                    continue

                reply_body = extract_reply_body(message)

                if not reply_body:
                    print("No plain-text reply found.")
                    continue

                record = {
                    "draft_id": draft["draft_id"],
                    "conversation_ref": reference,
                    "creator": draft["creator"],
                    "sender": reply_sender,
                    "subject": subject,
                    "original_offer": draft.get(
                        "campaign_details",
                        draft["body"]
                    ),
                    "reply_body": reply_body,
                    "received_date": str(
                        message.get("Date", "")
                    ),
                    "reply_message_id": reply_id,
                    "status": "unclassified"
                }

                reply_path.write_text(
                    json.dumps(record, indent=2),
                    encoding="utf-8"
                )

                new_replies.append(record)

                print("\nReply received:")
                print(reply_body)

    return new_replies


if __name__ == "__main__":

    replies = fetch_replies()

    print(f"\nNew replies retrieved: {len(replies)}")