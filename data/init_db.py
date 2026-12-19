import sqlite3
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).parent

df = pd.read_csv(DATA_DIR / "creators_cleaned.csv")

# Standardize column names
df = df.rename(columns={
    "Influencer me": "name",
    "Normalized_Instagram_Handle": "username",
    "Full_Name": "full_name",
    "Bio": "bio",
    "Niche": "niche",
    "Follower_Count": "followers",
    "Following_Count": "following",
    "Posts_Count": "posts",
    "Profile_URL": "profile_url",
    "Last_Post_Date": "last_post_date",
    "Is_Verified": "is_verified"
})

df["platform"] = "Instagram"
df["email_source"] = None
df["email_verified_at"] = None

db_path = DATA_DIR / "creators.db"

with sqlite3.connect(db_path) as conn:

    df.to_sql(
        "creators",
        conn,
        if_exists="fail",
        index=False
    )

    conn.execute("""
        CREATE UNIQUE INDEX idx_username
        ON creators(username)
    """)

    conn.execute("""
        CREATE INDEX idx_niche
        ON creators(niche)
    """)

    conn.execute("""
        CREATE INDEX idx_followers
        ON creators(followers)
    """)

    conn.execute("""
        CREATE INDEX idx_email_status
        ON creators(email_status)
    """)

    total = conn.execute(
        "SELECT COUNT(*) FROM creators"
    ).fetchone()[0]

    print("Total creators:", total)
    print("Database created successfully.")