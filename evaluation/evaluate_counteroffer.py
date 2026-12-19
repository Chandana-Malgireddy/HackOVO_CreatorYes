import json
import math
import time

from pathlib import Path

import pandas as pd

from agents.response_classifier import classify_reply


RESULTS_DIR = (
    Path(__file__).resolve().parent
    / "results"
    / "counteroffer"
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# id, original offer, reply, expected category,
# expected original amount, expected requested amount

TEST_CASES = [

    (
        1,
        "$800 for one Instagram Reel",
        "My rate is $1000",
        "counteroffer",
        800,
        1000
    ),

    (
        2,
        "$800 for one Instagram Reel",
        "I charge $700 for this collaboration.",
        "counteroffer",
        800,
        700
    ),

    (
        3,
        "$1,000 for one video",
        "My rate is $1,500.",
        "counteroffer",
        1000,
        1500
    ),

    (
        4,
        "$500 for one Instagram post",
        "My fee would be $750",
        "counteroffer",
        500,
        750
    ),

    (
        5,
        "$800 for one Reel",
        "I can do it for $850.50.",
        "counteroffer",
        800,
        850.50
    ),

    (
        6,
        "$1,250.50 for one Reel",
        "My rate is $1,500.75",
        "counteroffer",
        1250.50,
        1500.75
    ),

    (
        7,
        "$1000 for one video",
        "Could we settle at $1200?",
        "counteroffer",
        1000,
        1200
    ),

    (
        8,
        "$800 for one Reel",
        "How about $1100?",
        "counteroffer",
        800,
        1100
    ),

    (
        9,
        "$800 for one Reel",
        "I would prefer compensation of $950.",
        "counteroffer",
        800,
        950
    ),

    (
        10,
        "$800 for one Reel",
        "Instead of $800, my rate is $1000.",
        "counteroffer",
        800,
        1000
    ),

    (
        11,
        "$800 for one Reel",
        "My normal rate is $1500, but I can offer $1200.",
        "counteroffer",
        800,
        1200
    ),

    (
        12,
        "$800 for one Reel",
        "My rate ranges from $1000 to $1500.",
        "counteroffer",
        800,
        None
    ),

    (
        13,
        "$800 for one Reel",
        "I can offer one Story instead of a Reel.",
        "counteroffer",
        800,
        None
    ),

    (
        14,
        "$800 for one Reel",
        "Yes, I accept your $800 offer.",
        "accepted",
        800,
        None
    ),

    (
        15,
        "$800 for one Reel",
        "Does the $800 include commercial usage rights?",
        "question",
        800,
        None
    ),

    (
        16,
        "$800 for one Reel",
        "Thank you, but I cannot accept this collaboration.",
        "declined",
        800,
        None
    ),

    (
        17,
        "$800 for one Reel",
        "I'm interested if I can test the product first.",
        "conditional_interest",
        800,
        None
    ),

    (
        18,
        "$800 for one Reel",
        "I would need a higher rate.",
        "counteroffer",
        800,
        None
    ),

    (
        19,
        "Product gifting without cash compensation",
        "My rate is $500.",
        "counteroffer",
        None,
        500
    ),

    (
        20,
        "$800 for one Reel",
        "My rate is $1000 for a Reel or $500 for a Story.",
        "counteroffer",
        800,
        None
    )
]


def values_match(expected, predicted):

    if expected is None or predicted is None:

        return expected is None and predicted is None

    try:

        return math.isclose(
            float(expected),
            float(predicted),
            rel_tol=0,
            abs_tol=0.01
        )

    except (TypeError, ValueError):

        return False


def calculate_expected_difference(
    original_amount,
    requested_amount
):

    if (
        original_amount is None
        or requested_amount is None
    ):

        return None

    return round(
        requested_amount - original_amount,
        2
    )


def calculate_expected_percentage(
    original_amount,
    difference
):

    if (
        original_amount is None
        or difference is None
        or original_amount <= 0
    ):

        return None

    return round(
        difference / original_amount * 100,
        2
    )


def evaluate_counteroffers():

    results = []

    print("=" * 60)
    print("CREATORYES - NUMERICAL COUNTEROFFER EVALUATION")
    print("=" * 60)

    evaluation_start = time.perf_counter()

    for case in TEST_CASES:

        (
            case_id,
            original_offer,
            reply,
            expected_category,
            expected_original,
            expected_requested
        ) = case

        expected_difference = (
            calculate_expected_difference(
                expected_original,
                expected_requested
            )
        )

        expected_percentage = (
            calculate_expected_percentage(
                expected_original,
                expected_difference
            )
        )

        record = {

            "creator": "Test Creator",

            "original_offer": original_offer,

            "reply_body": reply
        }

        error_message = None

        start = time.perf_counter()

        try:

            prediction = classify_reply(
                record,
                strategy="llm_only"
            )

        except Exception as error:

            prediction = {}

            error_message = str(error)

        latency = time.perf_counter() - start

        predicted_category = prediction.get(
            "category",
            "error"
        )

        predicted_original = prediction.get(
            "original_amount"
        )

        predicted_requested = prediction.get(
            "requested_amount"
        )

        predicted_difference = prediction.get(
            "amount_difference"
        )

        predicted_percentage = prediction.get(
            "percentage_change"
        )

        execution_ok = (
            error_message is None
            and prediction.get(
                "classification_method"
            ) not in ["fallback", "error"]
        )

        category_correct = (
            execution_ok
            and expected_category == predicted_category
        )

        original_correct = (
            execution_ok
            and values_match(
                expected_original,
                predicted_original
            )
        )

        requested_correct = (
            execution_ok
            and values_match(
                expected_requested,
                predicted_requested
            )
        )

        difference_correct = (
            execution_ok
            and values_match(
                expected_difference,
                predicted_difference
            )
        )

        percentage_correct = (
            execution_ok
            and values_match(
                expected_percentage,
                predicted_percentage
            )
        )

        numerical_correct = all([

            original_correct,

            requested_correct,

            difference_correct,

            percentage_correct
        ])

        overall_correct = (
            numerical_correct
            and category_correct
        )

        result = {

            "id": case_id,

            "original_offer": original_offer,

            "reply": reply,

            "expected_category": expected_category,

            "predicted_category": predicted_category,

            "category_correct": category_correct,

            "expected_original": expected_original,

            "predicted_original": predicted_original,

            "original_correct": original_correct,

            "expected_requested": expected_requested,

            "predicted_requested": predicted_requested,

            "requested_correct": requested_correct,

            "expected_difference": expected_difference,

            "predicted_difference": predicted_difference,

            "difference_correct": difference_correct,

            "expected_percentage": expected_percentage,

            "predicted_percentage": predicted_percentage,

            "percentage_correct": percentage_correct,

            "numerical_correct": numerical_correct,

            "overall_correct": overall_correct,

            "execution_ok": execution_ok,

            "latency_seconds": round(latency, 4),

            "error": error_message
        }

        results.append(result)

        print(f"\nTest {case_id}/{len(TEST_CASES)}")

        print("Original offer:", original_offer)
        print("Reply:", reply)

        print(
            "Category:",
            expected_category,
            "->",
            predicted_category
        )

        print(
            "Original amount:",
            expected_original,
            "->",
            predicted_original
        )

        print(
            "Requested amount:",
            expected_requested,
            "->",
            predicted_requested
        )

        print(
            "Difference:",
            expected_difference,
            "->",
            predicted_difference
        )

        print(
            "Percentage:",
            expected_percentage,
            "->",
            predicted_percentage
        )

        print(
            "Result:",
            "PASS" if overall_correct else "FAIL"
        )

    df = pd.DataFrame(results)

    # Cases where a specific requested amount exists

    explicit_cases = df[
        df["expected_requested"].notna()
    ]

    # Cases where the requested amount must remain unknown

    abstention_cases = df[
        df["expected_requested"].isna()
    ]

    # Cases where numerical calculations are applicable

    calculation_cases = df[
        df["expected_difference"].notna()
    ]

    summary = {

        "total_samples": len(df),

        "category_accuracy": float(
            df["category_correct"].mean()
        ),

        "original_amount_accuracy": float(
            df["original_correct"].mean()
        ),

        "requested_amount_accuracy": float(
            df["requested_correct"].mean()
        ),

        "explicit_price_accuracy": float(
            explicit_cases["requested_correct"].mean()
        ),

        "safe_abstention_accuracy": float(
            abstention_cases["requested_correct"].mean()
        ),

        "difference_accuracy": float(
            calculation_cases["difference_correct"].mean()
        ),

        "percentage_accuracy": float(
            calculation_cases["percentage_correct"].mean()
        ),

        "overall_numerical_accuracy": float(
            df["numerical_correct"].mean()
        ),

        "end_to_end_accuracy": float(
            df["overall_correct"].mean()
        ),

        "passed_samples": int(
            df["overall_correct"].sum()
        ),

        "failed_samples": int(
            (~df["overall_correct"]).sum()
        ),

        "average_latency_seconds": float(
            df["latency_seconds"].mean()
        ),

        "total_evaluation_seconds": round(
            time.perf_counter() - evaluation_start,
            2
        )
    }

    # Save results

    df.to_csv(
        RESULTS_DIR / "predictions.csv",
        index=False
    )

    df[~df["overall_correct"]].to_csv(
        RESULTS_DIR / "failed_cases.csv",
        index=False
    )

    (RESULTS_DIR / "metrics.json").write_text(

        json.dumps(
            summary,
            indent=2
        ),

        encoding="utf-8"
    )

    # Print final report

    print("\n" + "=" * 60)
    print("COUNTEROFFER EVALUATION RESULTS")
    print("=" * 60)

    for key, value in summary.items():

        if key.endswith("accuracy"):

            print(
                f"{key.replace('_', ' ').title()}: "
                f"{value:.2%}"
            )

        else:

            print(
                f"{key.replace('_', ' ').title()}: "
                f"{value}"
            )

    print(f"\nResults saved to: {RESULTS_DIR}")

    return summary


if __name__ == "__main__":

    evaluate_counteroffers()