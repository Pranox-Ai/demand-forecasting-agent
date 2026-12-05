import pandas as pd
from pathlib import Path

# Locate the project directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Locate the training dataset
DATA_PATH = PROJECT_DIR / "data" / "raw" / "train.csv"


def load_sales_data():
    print("Loading sales dataset...")

    df = pd.read_csv(DATA_PATH)
    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nDate range:")
    print(df["date"].min(), "to", df["date"].max())

    print("\nNumber of stores:")
    print(df["store_nbr"].nunique())

    print("\nNumber of product categories:")
    print(df["family"].nunique())

    print("\nSales statistics:")
    print(df["sales"].describe())

    print("\nDataset loaded successfully!")

    # Display first 5 rows
    print("\nFirst 5 rows:")
    print(df.head())

    # Display dataset dimensions
    print("\nDataset shape:")
    print(df.shape)

    # Display column information
    print("\nDataset information:")
    print(df.info())

    return df


if __name__ == "__main__":
    load_sales_data()