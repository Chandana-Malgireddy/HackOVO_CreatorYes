import re
import sqlite3
from pathlib import Path

from agents.schemas import BrandRequirements

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "creators.db"
)

NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10
}


def parse_number(value):

    value = value.lower().replace(",", "")

    if value.endswith("k"):
        return int(float(value[:-1]) * 1000)

    if value.endswith("m"):
        return int(float(value[:-1]) * 1000000)

    return int(float(value))


def extract_requirements(user_prompt):

    text = user_prompt.lower()

    requirements = BrandRequirements()

    # 1. Extract niche from actual database categories
    with sqlite3.connect(DB_PATH) as conn:

        rows = conn.execute("""
            SELECT DISTINCT niche
            FROM creators
            WHERE niche IS NOT NULL
        """).fetchall()

    for row in rows:

        niche = row[0].strip()

        if not niche or niche.lower() == "uncategorized":
            continue

        pattern = r"\b" + re.escape(niche.lower()) + r"\b"

        if re.search(pattern, text):
            requirements.niches.append(niche.lower())

    # 2. Extract explicit platforms
    for platform in ["instagram", "youtube", "tiktok"]:

        if re.search(r"\b" + platform + r"\b", text):
            requirements.platforms.append(platform)

    # 3. Extract creator count
    count_pattern = (
        r"(?<![\w,.])"
        r"(\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten)"
        r"\s+(?:[\w-]+\s+){0,4}"
        r"(?:creators?|influencers?)\b"
    )

    count_match = re.search(count_pattern, text)

    if count_match:

        value = count_match.group(1)

        requirements.creator_count = (
            NUMBER_WORDS[value]
            if value in NUMBER_WORDS
            else int(value)
        )

    # 4. Extract follower range
    number = r"(\d[\d,]*(?:\.\d+)?[km]?)"

    follower_pattern = (
        number + r"\s*(?:to|and|-)\s*"
        + number + r"\s+followers"
    )

    followers = re.search(follower_pattern, text)

    if followers:

        requirements.min_followers = parse_number(
            followers.group(1)
        )

        requirements.max_followers = parse_number(
            followers.group(2)
        )

    # 5. Extract explicitly stated dollar budget
    budget = re.search(
        r"\$\s*(\d[\d,]*(?:\.\d+)?)",
        text
    )

    if budget and "budget" in text:
        requirements.budget = float(
            budget.group(1).replace(",", "")
        )
        requirements.currency = (
            "USD" if "usd" in text else "$"
        )

    if "total budget" in text:
        requirements.budget_type = "total"

    elif "per creator" in text:
        requirements.budget_type = "per_creator"

    return requirements


if __name__ == "__main__":

    prompt = input("Enter campaign requirements: ")

    result = extract_requirements(prompt)

    print(result.model_dump_json(indent=2))