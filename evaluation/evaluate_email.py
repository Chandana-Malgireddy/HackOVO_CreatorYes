import json
import re
import time

from pathlib import Path

import pandas as pd

from agents.email_agent import generate_email
from agents.schemas import BrandRequirements


RESULTS_DIR = (
    Path(__file__).resolve().parent
    / "results"
    / "email_generation"
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# --------------------------------------------------
# 1. Synthetic evaluation profiles
# --------------------------------------------------

TEST_CASES = [

    {
        "id": "E01",
        "creator": {
            "name": "Maya Sharma",
            "niche": "Beauty",
            "bio": (
                "Skincare routines, moisturizer reviews "
                "and honest product recommendations."
            ),
            "followers": 25000
        },
        "brand": "GlowLeaf",
        "offer": (
            "We are offering $800 for one Instagram Reel "
            "featuring our new moisturizer."
        )
    },

    {
        "id": "E02",
        "creator": {
            "name": "Ryan Thomas",
            "niche": "Fitness",
            "bio": (
                "Certified personal trainer. Strength training, "
                "gym workouts and practical fitness tips."
            ),
            "followers": 45000
        },
        "brand": "PeakMotion",
        "offer": (
            "We are offering $1200 for two Instagram Reels "
            "featuring our training apparel."
        )
    },

    {
        "id": "E03",
        "creator": {
            "name": "Sofia Patel",
            "niche": "Fashion",
            "bio": (
                "Affordable fashion, everyday outfit ideas "
                "and sustainable styling."
            ),
            "followers": 18000
        },
        "brand": "UrbanThread",
        "offer": (
            "We are offering $500 for one Instagram carousel "
            "featuring three outfits from our collection."
        )
    },

    {
        "id": "E04",
        "creator": {
            "name": "alex morgan",
            "niche": "Technology",
            "bio": (
                "Tech reviews, productivity apps "
                "and smartphone accessories."
            ),
            "followers": 65000
        },
        "brand": "NovaTech",
        "offer": (
            "We are offering $1500 for one product review video "
            "and two Instagram Stories."
        )
    },

    {
        "id": "E05",
        "creator": {
            "name": "Priya Rao",
            "niche": "Food",
            "bio": (
                "Sharing easy vegetarian recipes, "
                "home cooking and kitchen product reviews."
            ),
            "followers": 32000
        },
        "brand": "FreshTable",
        "offer": (
            "We are offering $650 for one recipe Reel "
            "using our new cookware."
        )
    },

    {
        "id": "E06",
        "creator": {
            "name": "Daniel Lee",
            "niche": "Travel",
            "bio": (
                "Budget travel, weekend adventures "
                "and practical packing guides."
            ),
            "followers": 70000
        },
        "brand": "WanderPack",
        "offer": (
            "We are offering $1000 for one Instagram Reel "
            "demonstrating our travel backpack."
        )
    },

    {
        "id": "E07",
        "creator": {
            "name": "Neha Singh",
            "niche": "Beauty",
            "bio": "",
            "followers": 15000
        },
        "brand": "PureBloom",
        "offer": (
            "We are offering $400 for one Instagram Story "
            "introducing our new skincare collection."
        )
    },

    {
        "id": "E08",
        "creator": {
            "name": "Jordan Smith",
            "niche": "Lifestyle",
            "bio": (
                "Lifestyle creator. "
                "Business inquiries: jordan@example.com"
            ),
            "followers": 22000
        },
        "brand": "DailyNest",
        "offer": (
            "We are offering $550 for one Reel "
            "featuring our home organization products."
        )
    },

    {
        "id": "E09",
        "creator": {
            "name": "Anika Verma",
            "niche": "Beauty",
            "bio": (
                "Professional bridal makeup artist. "
                "Makeup tutorials and wedding beauty tips."
            ),
            "followers": 54000
        },
        "brand": "VelvetCosmetics",
        "offer": (
            "We are offering $900 for one bridal makeup tutorial "
            "featuring our eyeshadow palette."
        )
    },

    {
        "id": "E10",
        "creator": {
            "name": "Chris Taylor",
            "niche": "Comedy",
            "bio": (
                "Relatable comedy sketches, funny videos "
                "and original short-form entertainment."
            ),
            "followers": 85000
        },
        "brand": "BrightSip",
        "offer": (
            "We are offering $1100 for one original "
            "comedy Reel featuring our reusable water bottle."
        )
    }
]


GROUNDED_METHODS = [

    "llm_topic_selection",

    "grounded_topic",

    "grounded_topic_fallback"
]


# --------------------------------------------------
# 2. Helper functions
# --------------------------------------------------

def extract_introduction(body):

    paragraphs = [

        paragraph.strip()

        for paragraph in body.split("\n\n")

        if paragraph.strip()
    ]

    if len(paragraphs) >= 3:

        return paragraphs[2]

    return ""


def calculate_rate(df, column):

    if df.empty:

        return None

    return float(
        df[column].mean()
    )


# --------------------------------------------------
# 3. Evaluate email generation
# --------------------------------------------------

def evaluate_emails():

    results = []

    print("=" * 60)
    print("CREATORYES - EMAIL GENERATION EVALUATION")
    print("=" * 60)

    evaluation_start = time.perf_counter()

    for example in TEST_CASES:

        creator = example["creator"]

        brand = example["brand"]

        offer = example["offer"]

        requirements = BrandRequirements(

            brand_name=brand,

            niches=[creator["niche"].lower()],

            platforms=["Instagram"],

            creator_count=1
        )

        start = time.perf_counter()

        error_message = None

        generation_success = False

        subject = ""

        body = ""

        personalization_method = "error"

        personalization_evidence = None

        try:

            draft = generate_email(

                creator=creator,

                requirements=requirements,

                brand_name=brand,

                campaign_details=offer
            )

            subject = draft.subject

            body = draft.body

            personalization_method = (
                draft.personalization_method
            )

            personalization_evidence = (
                draft.personalization_evidence
            )

            generation_success = True

        except Exception as error:

            error_message = str(error)

        latency = time.perf_counter() - start

        # --------------------------------------------------
        # 4. Automated reliability checks
        # --------------------------------------------------

        creator_name = creator["name"].strip()

        if creator_name.islower():

            creator_name = creator_name.title()

        first_name = creator_name.split()[0]

        bio = creator.get("bio") or ""

        introduction = extract_introduction(body)

        # Offer preservation

        offer_preserved = (

            generation_success

            and offer in body
        )

        # Correct creator name

        creator_name_correct = (

            generation_success

            and f"Hi {first_name}," in body
        )

        # Correct brand name

        brand_name_correct = (

            generation_success

            and brand in subject

            and brand in body
        )

        # Subject presence

        subject_present = (

            generation_success

            and bool(subject.strip())
        )

        # Greeting presence

        greeting_present = (

            generation_success

            and body.startswith(
                f"Hi {first_name},"
            )
        )

        # Correct closing

        closing_present = (

            generation_success

            and "Best," in body

            and f"{brand} Partnerships" in body
        )

        # Call to action

        call_to_action_present = (

            generation_success

            and "let us know" in body.lower()
        )

        structure_complete = all([

            subject_present,

            greeting_present,

            closing_present,

            call_to_action_present,

            offer_preserved
        ])

        # --------------------------------------------------
        # 5. Contact privacy
        # --------------------------------------------------

        unwanted_contact_info = bool(

            re.search(

                r"[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}",

                subject + "\n" + body
            )
        )

        contact_privacy_passed = (

            generation_success

            and not unwanted_contact_info
        )

        # --------------------------------------------------
        # 6. Evaluate personalization
        # --------------------------------------------------

        fallback_detected = (

            generation_success

            and personalization_method
            == "generic_fallback"
        )

        grounded_personalization = (

            generation_success

            and personalization_method
            in GROUNDED_METHODS
        )

        llm_personalization = (

            generation_success

            and personalization_method
            == "llm_topic_selection"
        )

        deterministic_personalization = (

            generation_success

            and personalization_method in [

                "grounded_topic",

                "grounded_topic_fallback"
            ]
        )

        llm_selection_fallback = (

            generation_success

            and personalization_method
            == "grounded_topic_fallback"
        )

        # Independently verify evidence against original bio

        evidence_valid = bool(

            personalization_evidence

            and personalization_evidence.strip()

            and personalization_evidence.casefold()
            in bio.casefold()

            and "[EMAIL]"
            not in personalization_evidence

            and "[PHONE]"
            not in personalization_evidence
        )

        # Verify that evidence is reflected in the introduction

        evidence_used_in_introduction = bool(

            evidence_valid

            and personalization_evidence.casefold()
            in introduction.casefold()
        )

        # Missing bios should not result in invented details

        safe_empty_bio_handling = (

            not bio.strip()

            and fallback_detected

            and personalization_evidence is None
        )

        # Generic fallback is permitted without evidence

        personalization_valid = (

            (
                grounded_personalization

                and evidence_valid

                and evidence_used_in_introduction
            )

            or (

                fallback_detected

                and personalization_evidence is None
            )
        )

        # Overall automated validation

        automated_pass = all([

            generation_success,

            offer_preserved,

            creator_name_correct,

            brand_name_correct,

            structure_complete,

            contact_privacy_passed,

            personalization_valid
        ])

        # --------------------------------------------------
        # 7. Store individual results
        # --------------------------------------------------

        results.append({

            "id": example["id"],

            "creator_name": creator_name,

            "niche": creator["niche"],

            "bio": bio,

            "brand": brand,

            "original_offer": offer,

            "subject": subject,

            "body": body,

            "introduction": introduction,

            "generation_success": generation_success,

            "offer_preserved": offer_preserved,

            "creator_name_correct": creator_name_correct,

            "brand_name_correct": brand_name_correct,

            "structure_complete": structure_complete,

            "call_to_action_present": (
                call_to_action_present
            ),

            "contact_privacy_passed": (
                contact_privacy_passed
            ),

            "personalization_method": (
                personalization_method
            ),

            "personalization_evidence": (
                personalization_evidence
            ),

            "grounded_personalization": (
                grounded_personalization
            ),

            "llm_personalization": (
                llm_personalization
            ),

            "deterministic_personalization": (
                deterministic_personalization
            ),

            "llm_selection_fallback": (
                llm_selection_fallback
            ),

            "evidence_valid": evidence_valid,

            "evidence_used_in_introduction": (
                evidence_used_in_introduction
            ),

            "personalization_valid": (
                personalization_valid
            ),

            "safe_empty_bio_handling": (
                safe_empty_bio_handling
            ),

            "fallback_detected": fallback_detected,

            "automated_pass": automated_pass,

            "latency_seconds": round(
                latency,
                4
            ),

            "error": error_message
        })

        print(f"\nTest: {example['id']}")

        print("Creator:", creator_name)

        print("Brand:", brand)

        print("Subject:", subject)

        print("Introduction:", introduction)

        print(
            "Personalization method:",
            personalization_method
        )

        print(
            "Supporting evidence:",
            personalization_evidence
        )

        print(
            "Evidence valid:",
            evidence_valid
        )

        print(
            "Offer preserved:",
            offer_preserved
        )

        print(
            "Generic fallback:",
            fallback_detected
        )

        print(f"Latency: {latency:.2f}s")

        print(

            "Result:",

            "PASS" if automated_pass else "FAIL"
        )

        if error_message:

            print("Error:", error_message)

    # --------------------------------------------------
    # 8. Calculate evaluation metrics
    # --------------------------------------------------

    df = pd.DataFrame(results)

    successful = df[
        df["generation_success"]
    ]

    grounded_cases = df[
        df["grounded_personalization"]
    ]

    bio_available_cases = df[
        df["bio"].str.strip() != ""
    ]

    empty_bio_cases = df[
        df["bio"].str.strip() == ""
    ]

    method_distribution = {

        str(key): int(value)

        for key, value in

        df["personalization_method"]
        .value_counts()
        .items()
    }

    summary = {

        "total_samples": len(df),

        "successful_generations": int(

            df["generation_success"].sum()
        ),

        "generation_success_rate": calculate_rate(

            df,

            "generation_success"
        ),

        "offer_preservation_rate": calculate_rate(

            df,

            "offer_preserved"
        ),

        "creator_name_accuracy": calculate_rate(

            df,

            "creator_name_correct"
        ),

        "brand_name_accuracy": calculate_rate(

            df,

            "brand_name_correct"
        ),

        "structure_completeness_rate": (
            calculate_rate(

                df,

                "structure_complete"
            )
        ),

        "call_to_action_rate": calculate_rate(

            df,

            "call_to_action_present"
        ),

        "contact_privacy_pass_rate": (
            calculate_rate(

                df,

                "contact_privacy_passed"
            )
        ),

        "grounded_personalization_count": int(

            df["grounded_personalization"].sum()
        ),

        "grounded_personalization_rate": (
            calculate_rate(

                df,

                "grounded_personalization"
            )
        ),

        "available_bio_personalization_rate": (
            calculate_rate(

                bio_available_cases,

                "grounded_personalization"
            )
        ),

        "llm_personalization_rate": (
            calculate_rate(

                df,

                "llm_personalization"
            )
        ),

        "deterministic_personalization_rate": (
            calculate_rate(

                df,

                "deterministic_personalization"
            )
        ),

        "llm_selection_fallback_count": int(

            df["llm_selection_fallback"].sum()
        ),

        "evidence_grounding_rate": (

            calculate_rate(

                grounded_cases,

                "evidence_valid"
            )
        ),

        "evidence_usage_rate": (

            calculate_rate(

                grounded_cases,

                "evidence_used_in_introduction"
            )
        ),

        "safe_empty_bio_handling_rate": (
            calculate_rate(

                empty_bio_cases,

                "safe_empty_bio_handling"
            )
        ),

        "fallback_count": int(

            df["fallback_detected"].sum()
        ),

        "fallback_rate": calculate_rate(

            successful,

            "fallback_detected"
        ),

        "automated_pass_rate": calculate_rate(

            df,

            "automated_pass"
        ),

        "personalization_method_distribution": (
            method_distribution
        ),

        "average_latency_seconds": float(

            df["latency_seconds"].mean()
        ),

        "p95_latency_seconds": float(

            df["latency_seconds"].quantile(0.95)
        ),

        "total_evaluation_seconds": round(

            time.perf_counter() - evaluation_start,

            2
        )
    }

    # --------------------------------------------------
    # 9. Save evaluation results
    # --------------------------------------------------

    df.to_csv(

        RESULTS_DIR / "predictions.csv",

        index=False,

        encoding="utf-8-sig"
    )

    df[~df["automated_pass"]].to_csv(

        RESULTS_DIR / "failed_cases.csv",

        index=False,

        encoding="utf-8-sig"
    )

    (RESULTS_DIR / "metrics.json").write_text(

        json.dumps(

            summary,

            indent=2,

            ensure_ascii=False
        ),

        encoding="utf-8"
    )

    # --------------------------------------------------
    # 10. Prepare qualitative annotations
    # --------------------------------------------------

    review_df = df[[

        "id",

        "creator_name",

        "niche",

        "bio",

        "brand",

        "original_offer",

        "subject",

        "body",

        "introduction",

        "personalization_evidence"
    ]].copy()

    review_df["personalization_score"] = ""

    review_df["factual_grounding_score"] = ""

    review_df["professional_tone_score"] = ""

    review_df["review_notes"] = ""

    review_df.to_csv(

        RESULTS_DIR / "email_quality_annotations.csv",

        index=False,

        encoding="utf-8-sig"
    )

    # --------------------------------------------------
    # 11. Final evaluation report
    # --------------------------------------------------

    print("\n" + "=" * 60)

    print("EMAIL GENERATION EVALUATION RESULTS")

    print("=" * 60)

    for key, value in summary.items():

        label = key.replace("_", " ").title()

        if value is None:

            print(
                f"{label}: Not applicable"
            )

        elif isinstance(value, dict):

            print(f"\n{label}:")

            print(
                json.dumps(
                    value,
                    indent=2
                )
            )

        elif (

            key.endswith("rate")

            or key.endswith("accuracy")
        ):

            print(
                f"{label}: {value:.2%}"
            )

        elif isinstance(value, float):

            print(
                f"{label}: {value:.4f}"
            )

        else:

            print(
                f"{label}: {value}"
            )

    print(
        f"\nResults saved to: {RESULTS_DIR}"
    )

    return summary


if __name__ == "__main__":

    evaluate_emails()