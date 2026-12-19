import os
import ssl
import smtplib
import imaplib

from dotenv import load_dotenv

load_dotenv()

email = os.getenv("SMTP_EMAIL")
password = os.getenv("SMTP_PASSWORD", "").replace(" ", "")

if not email or not password:
    raise ValueError("Email credentials are missing.")

context = ssl.create_default_context()

# Test SMTP connection
try:

    with smtplib.SMTP_SSL(
        os.getenv("SMTP_HOST", "smtp.gmail.com"),
        int(os.getenv("SMTP_PORT", "465")),
        context=context,
        timeout=30
    ) as server:

        server.login(email, password)

        print("SMTP connection successful!")

except Exception as error:

    print("SMTP connection failed:", error)


# Test IMAP connection
try:

    with imaplib.IMAP4_SSL(
        os.getenv("IMAP_HOST", "imap.gmail.com"),
        int(os.getenv("IMAP_PORT", "993")),
        ssl_context=context,
        timeout=30
    ) as server:

        server.login(email, password)

        print("IMAP connection successful!")

except Exception as error:

    print("IMAP connection failed:", error)