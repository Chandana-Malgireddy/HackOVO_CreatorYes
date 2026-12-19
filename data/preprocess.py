import pandas as pd
import re
from pathlib import Path

DATA_DIR = Path(__file__).parent

df = pd.read_excel(DATA_DIR / "influencer_database.xlsx")

# Keep successfully fetched, public profiles
df = df[
    (df["API_Status"] == "Success") &
    (df["Is_Private"] == 0)
].copy()

# Remove records without Instagram handles
df = df.dropna(subset=["Normalized_Instagram_Handle"])

# Remove duplicate creators
df = df.drop_duplicates(
    subset=["Normalized_Instagram_Handle"]
)


def extract_email_candidates(bio):

    if pd.isna(bio):
        return []

    pattern = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"

    return list(set(re.findall(pattern, str(bio))))


df["email_candidates"] = df["Bio"].apply(
    extract_email_candidates
)

df["has_email_candidate"] = df["email_candidates"].apply(bool)

# Candidates require business-purpose and source verification
df["email_status"] = df["has_email_candidate"].map({
    True: "pending_review",
    False: "unavailable"
})

df["business_email"] = None

# Select relevant columns
columns = [
    "Influencer me",
    "Normalized_Instagram_Handle",
    "Full_Name",
    "Bio",
    "Niche",
    "Follower_Count",
    "Following_Count",
    "Posts_Count",
    "Profile_URL",
    "Last_Post_Date",
    "Is_Verified",
    "email_candidates",
    "email_status",
    "business_email"
]

cleaned_df = df[columns].copy()

cleaned_df.to_csv(
    DATA_DIR / "creators_cleaned.csv",
    index=False
)

print("Total cleaned profiles:", len(df))
print("Profiles with biographies:", df["Bio"].notna().sum())

print(
    "Profiles with email candidates:",
    df["has_email_candidate"].sum()
)

print("\nDataset saved successfully.")