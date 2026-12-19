from agents.email_agent import generate_email
from agents.schemas import BrandRequirements


creator = {
    "name": "Maya Sharma",
    "niche": "Beauty",
    "bio": (
        "Skincare routines, moisturizer reviews "
        "and honest product recommendations."
    )
}


requirements = BrandRequirements(
    niches=["beauty"]
)


draft = generate_email(
    creator=creator,
    requirements=requirements,
    brand_name="GlowLeaf",
    campaign_details=(
        "We are offering $800 for one Instagram Reel "
        "featuring our new moisturizer."
    )
)


print("\nSubject:", draft.subject)

print("\nGenerated email:\n")

print(draft.body)