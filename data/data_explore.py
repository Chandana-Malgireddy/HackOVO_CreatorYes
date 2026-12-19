import pandas as pd
from pathlib import Path

file_path = Path(__file__).parent / "influencer_database.xlsx"

df = pd.read_excel(file_path)

print("\nDataset shape:")
print(df.shape)

print("\nColumn names:")
print(df.columns.tolist())

print("\nMissing values:")
print(df.isnull().sum())

print("\nData types:")
print(df.dtypes)

print("\nSample records:")
print(df.head(3).to_string(index=False))