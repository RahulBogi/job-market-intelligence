import json
import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

file_path = ROOT / "data" / "sample_youth4work.json"

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

jobs = data.get("results", [])

df = pd.DataFrame(jobs)

print("\nDATASET OVERVIEW")
print("Total jobs:", len(df))
print("Total columns:", len(df.columns))

print("\nAVAILABLE COLUMNS")
print(df.columns.tolist())

print("\nMISSING VALUES")
print(df.isnull().sum())

print("\nDUPLICATE JOB IDs")
print(df["id"].duplicated().sum())

print("\nJOBS BY COMPANY")
print(df["company"].value_counts())

print("\nPOSTING DATES")
print(df["posted"].value_counts())

print("\nEXPERIENCE REQUIREMENTS")

if "experienceYears" in df.columns:
    print(df["experienceYears"].value_counts(dropna=False))

print("\nTOP 15 SKILLS")

skills = (
    df["skills"]
    .dropna()
    .str.split(",")
    .explode()
    .str.strip()
)

print(skills.value_counts().head(15))