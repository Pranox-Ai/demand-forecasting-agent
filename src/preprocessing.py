import pandas as pd
from pathlib import Path

# Project directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Dataset location
DATA_PATH = PROJECT_DIR / "data" / "raw" / "train.csv"


def preprocess_data():

    print("Loading dataset...")

    df = pd.read_csv(DATA_PATH)

    # Convert date column into datetime format
    df["date"] = pd.to_datetime(df["date"])

    # Sort data by date
    df = df.sort_values("date")

    # Check duplicate records
    print("\nDuplicate records:", df.duplicated().sum())

    # Check negative sales
    print("Negative sales:", (df["sales"] < 0).sum())

    # Check missing values
    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nPreprocessing completed!")

    return df


if __name__ == "__main__":
    df = preprocess_data()

    print("\nFinal dataset:")
    print(df.head())

    print("\nDataset shape:", df.shape)

    print("\nDate data type:", df["date"].dtype)