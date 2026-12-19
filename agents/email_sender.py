import os
import ssl
import json
import smtplib

from pathlib import Path
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import make_msgid, formatdate
from dotenv import load_dotenv

load_dotenv(override=True)

DRAFTS_DIR = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "drafts"
)


def save_record(path, record):

    temp_path = path.with_suffix(".tmp")

    temp_path.write_text(
        json.dumps(record, indent=2),
        encoding="utf-8"
    )

    temp_path.replace(path)


def send_email(file_path,confirmed=None):

    record = json.loads(
        file_path.read_text(encoding="utf-8")
    )

    # 1. Validate draft status
    if record["status"] != "approved_draft":
        print("Draft is not approved or already processed.")
        return

    # 2. Allow only demo mode
    if record["delivery_mode"] != "demo":
        print("Live email sending is disabled.")
        return

    # 3. Use configured demo recipient
    recipient = os.getenv(
        "DEMO_RECIPIENT", ""
    ).strip()

    if not recipient:
        print("Demo recipient is not configured.")
        return

    if any(char in recipient for char in ["\n", "\r", ",", ";"]):
        print("Configure a single valid demo recipient.")
        return

    sender = os.getenv("SMTP_EMAIL")

    password = os.getenv(
        "SMTP_PASSWORD", ""
    ).replace(" ", "")

    if not sender or not password:
        print("SMTP credentials are missing.")
        return

    # 4. Generate conversation reference
    reference = record["draft_id"][:8]

    message = EmailMessage()

    message["From"] = sender
    message["To"] = recipient

    message["Subject"] = (
        f"{record['subject']} [Ref: {reference}]"
    )

    message["Message-ID"] = make_msgid()
    message["Date"] = formatdate(localtime=True)

    message.set_content(record["body"])

    # 5. Final human approval
    print("\nDelivery mode: DEMO")
    print("Creator:", record["creator"])
    print("Actual recipient:", message["To"])
    print("Subject:", message["Subject"])
    print("\nMessage:\n", record["body"])

    confirmed = input(
        "\nSend this email now? (yes/no): "
    ).strip().lower()

    if confirmed != "yes":
        print("Sending cancelled.")
        return

    # 6. Send email
    try:

        with smtplib.SMTP_SSL(
            os.getenv("SMTP_HOST", "smtp.gmail.com"),
            int(os.getenv("SMTP_PORT", "465")),
            context=ssl.create_default_context(),
            timeout=30
        ) as server:

            server.login(sender, password)

            # Store actual delivery details
            record.setdefault(
                "original_recipient",
                record["recipient"]
            )

            record["recipient"] = recipient
            record["sender"] = sender
            record["message_id"] = message["Message-ID"]
            record["sent_subject"] = message["Subject"]
            record["conversation_ref"] = reference
            record["status"] = "sending"

            save_record(file_path, record)

            server.send_message(message)

            # 7. Update delivery status
            record["status"] = "sent"

            record["sent_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            save_record(file_path, record)

            print(
                "\nEmail accepted by Gmail for delivery!"
            )

    except Exception as error:

        if record["status"] == "sending":

            record["status"] = "delivery_unknown"

            save_record(file_path, record)

            print("Check Gmail Sent before retrying.")

        print("SMTP error:", type(error).__name__)
    if confirmed is None:

        confirmed = input(
        "\nSend this email now? (yes/no): "
    ).strip().lower() == "yes"

    if not confirmed:

        print("Sending cancelled.")
    return

if __name__ == "__main__":

    drafts = []

    files = sorted(
        DRAFTS_DIR.glob("*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    for file_path in files:

        record = json.loads(
            file_path.read_text(encoding="utf-8")
        )

        if (
            record.get("status") == "approved_draft"
            and record.get("delivery_mode") == "demo"
        ):
            drafts.append(file_path)

    if not drafts:

        print("No approved demo drafts available.")

    else:

        print("\nAvailable approved email drafts:")

        for index, file_path in enumerate(drafts, 1):

            record = json.loads(
                file_path.read_text(encoding="utf-8")
            )

            print(
                f"{index}. {record['creator']} - "
                f"{record['subject']}"
            )

        selection = input(
            "\nSelect one email draft: "
        ).strip()

        if selection.isdigit():

            index = int(selection) - 1

            if 0 <= index < len(drafts):
                send_email(drafts[index])