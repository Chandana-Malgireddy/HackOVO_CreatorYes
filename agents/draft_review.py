from agents.email_agent import generate_email, EmailDraft


def review_email_draft(
    creator,
    requirements,
    brand_name,
    campaign_details,
    mode
):

    draft = generate_email(
        creator,
        requirements,
        brand_name,
        campaign_details
    )

    while True:

        subject = draft.subject
        body = draft.body

        if mode == "demo":

            subject = "[DEMO] " + subject

            body = (
                "OVO Hackathon demonstration. "
                "This is not a real collaboration offer.\n\n"
                + body
            )

        print("\n" + "=" * 50)
        print("Recipient:", creator["outreach_email"])
        print("Subject:", subject)
        print("\n" + body)
        print("=" * 50)

        print("\n1. Approve")
        print("2. Edit")
        print("3. Regenerate")
        print("4. Reject")

        choice = input("\nSelect an action: ").strip()

        # Approve
        if choice == "1":

            return EmailDraft(
                subject=subject,
                body=body
            )

        # Edit
        elif choice == "2":

            new_subject = input(
                "Enter new subject or press Enter to keep it: "
            ).strip()

            print(
                "\nEnter edited email body. "
                "Type END on a separate line to finish."
            )

            lines = []

            while True:

                line = input()

                if line == "END":
                    break

                lines.append(line)

            new_body = "\n".join(lines).strip()

            if new_body:

                if campaign_details not in new_body:

                    print(
                        "The original collaboration offer "
                        "must be preserved."
                    )

                    continue

                draft.body = new_body

            if new_subject:
                draft.subject = new_subject

        # Regenerate personalization
        elif choice == "3":

            feedback = input(
                "How should the personalization improve? "
            ).strip()

            draft = generate_email(
                creator,
                requirements,
                brand_name,
                campaign_details,
                feedback
            )

        # Reject
        elif choice == "4":

            print("Draft rejected.")

            return None

        else:

            print("Please select 1, 2, 3 or 4.")