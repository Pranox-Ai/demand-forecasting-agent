import lightgbm as lgb
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = PROJECT_DIR / "models" / "demand_model.txt"


def show_feature_importance():

    print("Loading trained model...")

    model = lgb.Booster(model_file=str(MODEL_PATH))

    importance = model.feature_importance(
        importance_type="gain"
    )

    feature_names = model.feature_name()

    importance_df = pd.DataFrame({
        "Feature": feature_names,
        "Importance": importance
    })

    importance_df = importance_df.sort_values(
        by="Importance",
        ascending=False
    )

    print("\nFeature Importance:")
    print(importance_df)

    importance_df.plot(
        x="Feature",
        y="Importance",
        kind="bar",
        figsize=(12, 6),
        legend=False
    )

    plt.title("LightGBM Feature Importance")
    plt.xlabel("Features")
    plt.ylabel("Importance")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    show_feature_importance()