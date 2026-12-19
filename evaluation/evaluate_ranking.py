import argparse
import json
import random
import re
import time

from pathlib import Path

import pandas as pd

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from sklearn.metrics import ndcg_score

from agents.schemas import BrandRequirements
from agents.search_creator import search_creators
from agents.local_ranker import rank_creators


RESULTS_DIR = (

    Path(__file__).resolve().parent

    / "results"

    / "ranking"
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

ANNOTATION_PATH = (
    RESULTS_DIR / "relevance_annotations.csv"
)

RANKINGS_PATH = (
    RESULTS_DIR / "ranking_metadata.json"
)

TOP_K = 5


# --------------------------------------------------
# 1. Evaluation campaigns
# --------------------------------------------------

CAMPAIGNS = [

    {
        "id": "C01",

        "prompt": (
            "Find five beauty creators who focus on "
            "skincare routines and product reviews."
        ),

        "niches": ["beauty"],

        "min_followers": 10000,

        "max_followers": 100000
    },

    {
        "id": "C02",

        "prompt": (
            "Find five fitness creators who focus on "
            "strength training and gym workout content."
        ),

        "niches": ["fitness"],

        "min_followers": 10000,

        "max_followers": 500000
    },

    {
        "id": "C03",

        "prompt": (
            "Find five fashion creators who focus on "
            "outfit styling and affordable fashion."
        ),

        "niches": ["fashion"],

        "min_followers": 10000,

        "max_followers": 500000
    },

    {
        "id": "C04",

        "prompt": (
            "Find five comedy creators who create "
            "relatable humorous videos and sketches."
        ),

        "niches": ["comedy"],

        "min_followers": 10000,

        "max_followers": 500000
    },

    {
        "id": "C05",

        "prompt": (
            "Find five beauty creators who specialize "
            "in makeup tutorials and bridal makeup."
        ),

        "niches": ["beauty"],

        "min_followers": 5000,

        "max_followers": 500000
    }
]


# --------------------------------------------------
# 2. Create structured requirements
# --------------------------------------------------

def build_requirements(campaign):

    return BrandRequirements(

        niches=campaign["niches"],

        platforms=["Instagram"],

        min_followers=campaign["min_followers"],

        max_followers=campaign["max_followers"],

        creator_count=TOP_K
    )


# --------------------------------------------------
# 3. Privacy and annotation helpers
# --------------------------------------------------

def clean_bio(bio):

    if not bio:

        return ""

    bio = str(bio)

    # Remove common email address formats

    bio = re.sub(

        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",

        "[email removed]",

        bio
    )

    # Remove common phone number formats

    bio = re.sub(

        r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)",

        "[number removed]",

        bio
    )

    return bio.replace("\n", " ").strip()


def csv_safe(value):

    value = str(value or "")

    # Prevent spreadsheet formula interpretation

    if value.lstrip().startswith(
        ("=", "+", "-", "@")
    ):

        return "'" + value

    return value


# --------------------------------------------------
# 4. Prepare blind relevance annotations
# --------------------------------------------------

def prepare_evaluation():

    if (
        ANNOTATION_PATH.exists()
        or RANKINGS_PATH.exists()
    ):

        raise FileExistsError(

            "Ranking evaluation files already exist. "
            "Rename or back them up before preparing "
            "a new evaluation."
        )

    annotation_rows = []

    ranking_metadata = []

    print("=" * 60)

    print("CREATORYES - PREPARING RANKING EVALUATION")

    print("=" * 60)

    for campaign in CAMPAIGNS:

        print(
            f"\nCampaign: {campaign['id']}"
        )

        print(
            f"Prompt: {campaign['prompt']}"
        )

        requirements = build_requirements(
            campaign
        )

        # Retrieve identical candidates for both approaches

        start = time.perf_counter()

        candidates = search_creators(

            requirements,

            limit=10000
        )

        # Match the existing outreach workflow

        candidates = [

            creator for creator in candidates

            if creator.get(
                "has_contact_candidate",
                False
            )
        ]

        retrieval_latency = (
            time.perf_counter() - start
        )

        if not candidates:

            print("No matching candidates.")

            continue

        # Keyword baseline

        keyword_results = candidates[:TOP_K]

        # TF-IDF reranking

        start = time.perf_counter()

        tfidf_results = rank_creators(

            campaign["prompt"],

            candidates,

            top_k=TOP_K
        )

        ranking_latency = (
            time.perf_counter() - start
        )

        # Combine unique creators from both approaches

        pooled_creators = {}

        for creator in (
            keyword_results + tfidf_results
        ):

            username = creator["username"]

            pooled_creators[username] = creator

        usernames = list(
            pooled_creators.keys()
        )

        # Shuffle to hide ranking method and order

        random.Random(
            42 + int(campaign["id"][1:])
        ).shuffle(usernames)

        annotation_ids = {}

        for index, username in enumerate(
            usernames,
            1
        ):

            creator = pooled_creators[username]

            annotation_id = (
                f"{campaign['id']}_R{index:02d}"
            )

            annotation_ids[username] = annotation_id

            annotation_rows.append({

                "annotation_id": annotation_id,

                "campaign_id": campaign["id"],

                "campaign_prompt": campaign["prompt"],

                "niche": csv_safe(
                    creator.get("niche")
                ),

                "followers": creator.get(
                    "followers"
                ),

                "bio": csv_safe(
                    clean_bio(
                        creator.get("bio")
                    )
                ),

                "relevance": ""
            })

        # Save ranking information separately

        ranking_metadata.append({

            "campaign_id": campaign["id"],

            "prompt": campaign["prompt"],

            "min_followers": campaign[
                "min_followers"
            ],

            "max_followers": campaign[
                "max_followers"
            ],

            "candidate_count": len(candidates),

            "retrieval_latency_seconds": (
                retrieval_latency
            ),

            "ranking_latency_seconds": (
                ranking_latency
            ),

            "keyword_results": [

                annotation_ids[
                    creator["username"]
                ]

                for creator in keyword_results
            ],

            "tfidf_results": [

                annotation_ids[
                    creator["username"]
                ]

                for creator in tfidf_results
            ]
        })

        print(
            f"Matching candidates: {len(candidates)}"
        )

        print(
            f"Keyword recommendations: "
            f"{len(keyword_results)}"
        )

        print(
            f"TF-IDF recommendations: "
            f"{len(tfidf_results)}"
        )

        print(
            f"Unique creators to annotate: "
            f"{len(pooled_creators)}"
        )

    if not annotation_rows:

        raise ValueError(
            "No candidates available for evaluation."
        )

    pd.DataFrame(annotation_rows).to_csv(

        ANNOTATION_PATH,

        index=False,

        encoding="utf-8-sig"
    )

    RANKINGS_PATH.write_text(

        json.dumps(
            ranking_metadata,
            indent=2
        ),

        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print("ANNOTATION DATASET CREATED")

    print("=" * 60)

    print(
        f"Total annotations required: "
        f"{len(annotation_rows)}"
    )

    print(
        f"Annotation file: {ANNOTATION_PATH}"
    )

    print(
        "\nAssign a relevance score of 0, 1, or 2 "
        "to every row before running evaluation."
    )


# --------------------------------------------------
# 5. Ranking metrics
# --------------------------------------------------

def precision_at_k(relevances, k=5):

    top_results = relevances[:k]

    relevant_count = sum(

        relevance >= 1

        for relevance in top_results
    )

    return relevant_count / k


def strong_precision_at_k(
    relevances,
    k=5
):

    top_results = relevances[:k]

    highly_relevant_count = sum(

        relevance == 2

        for relevance in top_results
    )

    return highly_relevant_count / k


def calculate_ndcg(
    ranked_ids,
    relevance_map,
    k=5
):

    if not ranked_ids:

        return 0.0

    ranked_ids = ranked_ids[:k]

    # Include every judged candidate in the ideal ranking

    all_ids = list(
        relevance_map.keys()
    )

    if len(all_ids) < 2:

        return float(

            bool(ranked_ids)

            and relevance_map[ranked_ids[0]] > 0
        )

    if all(
        value == 0

        for value in relevance_map.values()
    ):

        return 0.0

    # Assign unique scores according to predicted order

    ranking_scores = {

        creator_id: len(ranked_ids) - index

        for index, creator_id in enumerate(
            ranked_ids
        )
    }

    true_relevance = [

        relevance_map[creator_id]

        for creator_id in all_ids
    ]

    predicted_scores = [

        ranking_scores.get(
            creator_id,
            -1
        )

        for creator_id in all_ids
    ]

    # Manual DCG avoids crediting unreturned creators
    # when a method returns fewer than k results.

    if len(ranked_ids) < k:

        import math

        dcg = sum(

            relevance_map[creator_id]
            / math.log2(index + 2)

            for index, creator_id in enumerate(
                ranked_ids
            )
        )

        ideal_relevances = sorted(

            relevance_map.values(),

            reverse=True
        )[:k]

        idcg = sum(

            relevance / math.log2(index + 2)

            for index, relevance in enumerate(
                ideal_relevances
            )
        )

        return dcg / idcg if idcg else 0.0

    return float(

        ndcg_score(

            [true_relevance],

            [predicted_scores],

            k=k
        )
    )


# --------------------------------------------------
# 6. Evaluate follower constraints
# --------------------------------------------------

def constraint_satisfaction(
    selected_ids,
    annotations,
    campaign
):

    if not selected_ids:

        return 0.0

    correct = 0

    for annotation_id in selected_ids:

        followers = annotations.loc[
            annotation_id,
            "followers"
        ]

        if pd.isna(followers):

            continue

        if (

            campaign["min_followers"]

            <= float(followers)

            <= campaign["max_followers"]
        ):

            correct += 1

    return correct / len(selected_ids)


# --------------------------------------------------
# 7. Evaluate annotated rankings
# --------------------------------------------------

def evaluate_ranking():

    if not ANNOTATION_PATH.exists():

        raise FileNotFoundError(
            "Run --prepare first."
        )

    if not RANKINGS_PATH.exists():

        raise FileNotFoundError(
            "Ranking metadata not found."
        )

    annotations = pd.read_csv(

        ANNOTATION_PATH,

        encoding="utf-8-sig"
    )

    annotations["relevance"] = pd.to_numeric(

        annotations["relevance"],

        errors="coerce"
    )

    if annotations["relevance"].isna().any():

        missing = int(

            annotations["relevance"].isna().sum()
        )

        raise ValueError(

            f"{missing} rows still require annotations."
        )

    if not annotations["relevance"].isin(
        [0, 1, 2]
    ).all():

        raise ValueError(

            "Relevance labels must be 0, 1, or 2."
        )

    if annotations["annotation_id"].duplicated().any():

        raise ValueError(
            "Duplicate annotation IDs found."
        )

    metadata = json.loads(

        RANKINGS_PATH.read_text(
            encoding="utf-8"
        )
    )

    annotations = annotations.set_index(
        "annotation_id"
    )

    results = []

    for campaign in metadata:

        campaign_rows = annotations[

            annotations["campaign_id"]

            == campaign["campaign_id"]
        ]

        relevance_map = (

            campaign_rows["relevance"]

            .astype(int)

            .to_dict()
        )

        for method in ["keyword", "tfidf"]:

            selected_ids = campaign[
                f"{method}_results"
            ]

            relevances = [

                relevance_map[annotation_id]

                for annotation_id in selected_ids
            ]

            latency = campaign[
                "retrieval_latency_seconds"
            ]

            if method == "tfidf":

                latency += campaign[
                    "ranking_latency_seconds"
                ]

            results.append({

                "campaign_id": campaign["campaign_id"],

                "method": method,

                "candidate_count": campaign[
                    "candidate_count"
                ],

                "recommendations": len(selected_ids),

                "precision_at_5": precision_at_k(
                    relevances,
                    TOP_K
                ),

                "strong_precision_at_5": (
                    strong_precision_at_k(
                        relevances,
                        TOP_K
                    )
                ),

                "ndcg_at_5": calculate_ndcg(

                    selected_ids,

                    relevance_map,

                    TOP_K
                ),

                "follower_constraint_satisfaction": (
                    constraint_satisfaction(

                        selected_ids,

                        annotations,

                        campaign
                    )
                ),

                "latency_seconds": latency
            })

    df = pd.DataFrame(results)

    df.to_csv(

        RESULTS_DIR / "per_campaign_results.csv",

        index=False
    )

    metrics = [

        "precision_at_5",

        "strong_precision_at_5",

        "ndcg_at_5",

        "follower_constraint_satisfaction",

        "latency_seconds"
    ]

    summary = (

        df.groupby("method")[metrics]

        .mean()
    )

    summary.to_csv(
        RESULTS_DIR / "ranking_comparison.csv"
    )

    summary_json = {

        "evaluated_campaigns": len(metadata),

        "total_annotations": len(annotations),

        "top_k": TOP_K,

        "method_results": summary.to_dict(
            orient="index"
        )
    }

    (RESULTS_DIR / "metrics.json").write_text(

        json.dumps(

            summary_json,

            indent=2
        ),

        encoding="utf-8"
    )

    # Generate comparison chart

    summary[

        [
            "precision_at_5",

            "strong_precision_at_5",

            "ndcg_at_5",

            "follower_constraint_satisfaction"
        ]

    ].transpose().plot(

        kind="bar",

        figsize=(11, 6),

        color=["#64748b", "#7c3aed"]
    )

    plt.title(
        "CreatorYes - Creator Ranking Evaluation"
    )

    plt.ylabel("Score")

    plt.ylim(0, 1.1)

    plt.xticks(
        rotation=25,
        ha="right"
    )

    plt.legend(title="Ranking Method")

    plt.tight_layout()

    plt.savefig(

        RESULTS_DIR / "ranking_comparison.png",

        dpi=300
    )

    plt.close()

    # Print results

    print("\n" + "=" * 60)

    print("CREATOR RANKING EVALUATION RESULTS")

    print("=" * 60)

    print(
        f"\nCampaigns evaluated: {len(metadata)}"
    )

    print(
        f"Total annotations: {len(annotations)}"
    )

    print("\nPer-campaign results:\n")

    print(
        df.to_string(index=False)
    )

    print("\nOverall ranking comparison:\n")

    print(
        summary.to_string()
    )

    print(
        f"\nResults saved to: {RESULTS_DIR}"
    )

    return summary


# --------------------------------------------------
# 8. Command-line arguments
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    mode = parser.add_mutually_exclusive_group(
        required=True
    )

    mode.add_argument(

        "--prepare",

        action="store_true",

        help="Generate blind annotation dataset"
    )

    mode.add_argument(

        "--evaluate",

        action="store_true",

        help="Evaluate annotated rankings"
    )

    args = parser.parse_args()

    if args.prepare:

        prepare_evaluation()

    elif args.evaluate:

        evaluate_ranking()