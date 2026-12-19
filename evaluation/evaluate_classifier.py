import json
import random
import time
import argparse

from pathlib import Path
from datetime import datetime

import pandas as pd

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)

from agents.response_classifier import classify_reply


BASE_DIR = Path(__file__).resolve().parent


LABELS = [
    "accepted",
    "declined",
    "counteroffer",
    "question",
    "conditional_interest",
    "unclear"
]


STRATEGIES = [
    "rule_only",
    "llm_only",
    "hybrid"
]


ORIGINAL_OFFER = "$800 for one Instagram Reel"


def evaluate_classifier(
    strategy="hybrid",
    dataset_name="creator_replies_holdout"
):

    # 1. Configure evaluation paths

    dataset_path = (
        BASE_DIR
        / "datasets"
        / f"{dataset_name}.json"
    )

    results_dir = (
        BASE_DIR
        / "results"
        / dataset_name
        / strategy
    )

    results_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    if not dataset_path.exists():

        raise FileNotFoundError(
            f"Dataset not found: {dataset_path}"
        )

    dataset = json.loads(
        dataset_path.read_text(encoding="utf-8")
    )

    if not isinstance(dataset, list) or not dataset:

        raise ValueError(
            "Dataset must be a non-empty JSON list."
        )

    for example in dataset:

        if example["expected"] not in LABELS:

            raise ValueError(
                f"Invalid expected label: "
                f"{example['expected']}"
            )

    # Reproducible test order

    random.Random(42).shuffle(dataset)

    results = []

    print("=" * 60)
    print("CREATORYES - RESPONSE CLASSIFIER EVALUATION")
    print("=" * 60)

    print(f"\nStrategy: {strategy}")
    print(f"Dataset: {dataset_name}")
    print(f"Total test cases: {len(dataset)}")

    evaluation_start = time.perf_counter()

    # 2. Run classification

    for index, example in enumerate(dataset, 1):

        record = {

            "creator": "Test Creator",

            "reply_body": example["reply"],

            "original_offer": example.get(
                "original_offer",
                ORIGINAL_OFFER
            )
        }

        start = time.perf_counter()

        error_message = None

        try:

            prediction = classify_reply(
                record,
                strategy=strategy
            )

        except Exception as error:

            prediction = {

                "category": "error",

                "evidence": "",

                "classification_method": "error"
            }

            error_message = str(error)

        latency = time.perf_counter() - start

        expected = example["expected"]

        predicted = prediction.get(
            "category",
            "error"
        )

        correct = expected == predicted

        evidence = prediction.get("evidence") or ""

        # Check evidence grounding

        evidence_valid = bool(
            evidence.strip()
            and evidence.strip().casefold()
            in example["reply"].casefold()
        )

        result = {

            "id": example["id"],

            "strategy": strategy,

            "original_offer": record["original_offer"],

            "reply": example["reply"],

            "expected": expected,

            "predicted": predicted,

            "correct": correct,

            "latency_seconds": round(latency, 4),

            "classification_method": prediction.get(
                "classification_method",
                "unknown"
            ),

            "evidence": evidence,

            "evidence_valid": evidence_valid,

            "original_amount": prediction.get(
                "original_amount"
            ),

            "requested_amount": prediction.get(
                "requested_amount"
            ),

            "amount_difference": prediction.get(
                "amount_difference"
            ),

            "percentage_change": prediction.get(
                "percentage_change"
            ),

            "error": error_message
        }

        results.append(result)

        print(f"\nTest {index}/{len(dataset)}")
        print("Reply:", example["reply"])
        print("Expected:", expected)
        print("Predicted:", predicted)
        print("Method:", result["classification_method"])
        print(f"Latency: {latency:.2f}s")

        print(
            "Result:",
            "PASS" if correct else "FAIL"
        )

    total_time = (
        time.perf_counter() - evaluation_start
    )

    df = pd.DataFrame(results)

    y_true = df["expected"]
    y_pred = df["predicted"]

    # 3. Calculate classification metrics

    accuracy = accuracy_score(
        y_true,
        y_pred
    )

    macro_f1 = f1_score(
        y_true,
        y_pred,
        labels=LABELS,
        average="macro",
        zero_division=0
    )

    weighted_f1 = f1_score(
        y_true,
        y_pred,
        labels=LABELS,
        average="weighted",
        zero_division=0
    )

    report = classification_report(
        y_true,
        y_pred,
        labels=LABELS,
        output_dict=True,
        zero_division=0
    )

    # 4. Calculate method statistics

    method_distribution = {

        str(key): int(value)

        for key, value in
        df["classification_method"].value_counts().items()
    }

    rule_based_count = int(
        (
            df["classification_method"]
            == "rule_based"
        ).sum()
    )

    fallback_count = int(
        (
            df["classification_method"]
            == "fallback"
        ).sum()
    )

    error_count = int(
        (
            df["predicted"]
            == "error"
        ).sum()
    )

    llm_success_count = int(
        df["classification_method"].isin(
            ["llm", "llm_retry"]
        ).sum()
    )

    # Accuracy grouped by classification method

    method_performance = {}

    for method, group in df.groupby(
        "classification_method"
    ):

        method_performance[str(method)] = {

            "samples": int(len(group)),

            "correct": int(
                group["correct"].sum()
            ),

            "accuracy": float(
                group["correct"].mean()
            ),

            "average_latency_seconds": float(
                group["latency_seconds"].mean()
            )
        }

    # 5. Build evaluation summary

    summary = {

        "evaluation_date": datetime.now().isoformat(),

        "strategy": strategy,

        "dataset": dataset_name,

        "random_seed": 42,

        "total_samples": len(df),

        "correct_predictions": int(
            df["correct"].sum()
        ),

        "incorrect_predictions": int(
            (~df["correct"]).sum()
        ),

        "accuracy": float(accuracy),

        "macro_f1": float(macro_f1),

        "weighted_f1": float(weighted_f1),

        "evidence_grounding_rate": float(
            df["evidence_valid"].mean()
        ),

        "average_latency_seconds": float(
            df["latency_seconds"].mean()
        ),

        "median_latency_seconds": float(
            df["latency_seconds"].median()
        ),

        "p95_latency_seconds": float(
            df["latency_seconds"].quantile(0.95)
        ),

        "total_evaluation_seconds": round(
            total_time,
            2
        ),

        "rule_based_count": rule_based_count,

        "llm_success_count": llm_success_count,

        "fallback_count": fallback_count,

        "error_count": error_count,

        "rule_based_coverage": (
            rule_based_count / len(df)
        ),

        "method_distribution": method_distribution,

        "method_performance": method_performance,

        "classification_report": report
    }

    # 6. Save predictions

    df.to_csv(
        results_dir / "predictions.csv",
        index=False
    )

    df[~df["correct"]].to_csv(
        results_dir / "failed_cases.csv",
        index=False
    )

    (results_dir / "metrics.json").write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    pd.DataFrame(report).transpose().to_csv(
        results_dir / "classification_report.csv"
    )

    # 7. Generate confusion matrix

    matrix_labels = LABELS + [

        label for label in sorted(set(y_pred))

        if label not in LABELS
    ]

    cm = confusion_matrix(
        y_true,
        y_pred,
        labels=matrix_labels
    )

    plt.figure(figsize=(11, 8))

    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Purples",
        xticklabels=matrix_labels,
        yticklabels=matrix_labels
    )

    plt.title(
        f"CreatorYes - Confusion Matrix ({strategy})"
    )

    plt.xlabel("Predicted Category")
    plt.ylabel("Actual Category")

    plt.xticks(
        rotation=35,
        ha="right"
    )

    plt.yticks(rotation=0)

    plt.tight_layout()

    plt.savefig(
        results_dir / "confusion_matrix.png",
        dpi=300
    )

    plt.close()

    # 8. Generate per-category performance chart

    metrics_df = pd.DataFrame({

        label: report[label]
        for label in LABELS

    }).transpose()

    metrics_df[
        ["precision", "recall", "f1-score"]
    ].plot(
        kind="bar",
        figsize=(12, 6),
        color=[
            "#7c3aed",
            "#a855f7",
            "#ec4899"
        ]
    )

    plt.title(
        f"Classification Performance ({strategy})"
    )

    plt.ylabel("Score")

    plt.ylim(0, 1.1)

    plt.xticks(
        rotation=25,
        ha="right"
    )

    plt.legend(loc="lower right")

    plt.tight_layout()

    plt.savefig(
        results_dir / "category_performance.png",
        dpi=300
    )

    plt.close()

    # 9. Generate latency distribution chart

    plt.figure(figsize=(9, 5))

    sns.histplot(
        df["latency_seconds"],
        bins=15,
        color="#7c3aed"
    )

    plt.axvline(
        summary["average_latency_seconds"],
        color="#ec4899",
        linestyle="--",
        label="Mean latency"
    )

    plt.title(
        f"Classification Latency ({strategy})"
    )

    plt.xlabel("Latency in seconds")
    plt.ylabel("Number of samples")

    plt.legend()

    plt.tight_layout()

    plt.savefig(
        results_dir / "latency_distribution.png",
        dpi=300
    )

    plt.close()

    # 10. Print final evaluation report

    print("\n" + "=" * 60)
    print("FINAL EVALUATION RESULTS")
    print("=" * 60)

    print(f"Strategy: {strategy}")
    print(f"Dataset: {dataset_name}")

    print(f"Total samples: {len(df)}")

    print(
        f"Correct predictions: "
        f"{df['correct'].sum()}"
    )

    print(f"Accuracy: {accuracy:.2%}")

    print(f"Macro F1: {macro_f1:.4f}")

    print(f"Weighted F1: {weighted_f1:.4f}")

    print(
        f"Evidence grounding rate: "
        f"{summary['evidence_grounding_rate']:.2%}"
    )

    print(
        f"Average latency: "
        f"{summary['average_latency_seconds']:.2f}s"
    )

    print(
        f"Median latency: "
        f"{summary['median_latency_seconds']:.2f}s"
    )

    print(
        f"P95 latency: "
        f"{summary['p95_latency_seconds']:.2f}s"
    )

    print(
        f"Total evaluation time: {total_time:.2f}s"
    )

    print(
        f"Rule-based coverage: "
        f"{summary['rule_based_coverage']:.2%}"
    )

    print(f"Fallbacks: {fallback_count}")

    print(f"Execution errors: {error_count}")

    print("\nClassification Report:\n")

    print(
        classification_report(
            y_true,
            y_pred,
            labels=LABELS,
            digits=4,
            zero_division=0
        )
    )

    print("\nClassification Methods:")

    print(
        df["classification_method"].value_counts()
    )

    print("\nPerformance by Classification Method:")

    print(
        json.dumps(
            method_performance,
            indent=2
        )
    )

    print(f"\nResults saved to: {results_dir}")

    return summary


# --------------------------------------------------
# 11. Command-line arguments
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description=(
            "Evaluate CreatorYes response classifier"
        )
    )

    parser.add_argument(
        "--strategy",
        choices=STRATEGIES,
        default="hybrid",
        help="Classification strategy to evaluate"
    )

    parser.add_argument(
        "--dataset",
        default="creator_replies_holdout",
        help="Dataset filename without .json extension"
    )

    args = parser.parse_args()

    evaluate_classifier(
        strategy=args.strategy,
        dataset_name=args.dataset
    )