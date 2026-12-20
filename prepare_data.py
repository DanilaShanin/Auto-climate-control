import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.preprocessing import LabelEncoder


OUTPUT_DIR = Path("prepared")
DEFAULT_CSV = "smart_home_energy_usage_dataset.csv"
TARGET = "energy_consumption_kWh"
CAT_COLS = ["appliance", "season", "day_of_week"]


def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["timestamp"])
    required = {
        "timestamp", "home_id", TARGET, "temperature_setting_C",
        "occupancy_status", "appliance", "usage_duration_minutes",
        "season", "day_of_week", "holiday",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"В датасете нет колонок: {missing}")
    print(f"✓ Загружено {len(df):,} строк, "
          f"{df.home_id.nunique()} домов, "
          f"{df.appliance.nunique()} приборов")
    return df



def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    n0 = len(df)
    df = df.drop_duplicates()
    df = df.dropna(subset=["timestamp", "home_id", TARGET])
    df = df[(df[TARGET] >= 0) & (df[TARGET] <= 20)]
    df = df.sort_values(["home_id", "timestamp"]).reset_index(drop=True)
    print(f"✓ Очистка: {n0:,} → {len(df):,} строк "
          f"(удалено {n0 - len(df):,})")
    return df



def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["hour"] = df["timestamp"].dt.hour.astype(np.int8)
    df["day_of_month"] = df["timestamp"].dt.day.astype(np.int8)
    df["month"] = df["timestamp"].dt.month.astype(np.int8)
    df["is_weekend"] = df["day_of_week"].isin(
        ["Saturday", "Sunday"]
    ).astype(np.int8)
    df["is_occupied"] = (
        df["occupancy_status"] == "Occupied"
    ).astype(np.int8)
    return df



def add_lag_features(df: pd.DataFrame) -> pd.DataFrame:
    """Лаги по каждому дому отдельно. Без утечки: сдвиг в прошлое."""
    df = df.sort_values(["home_id", "timestamp"]).reset_index(drop=True)
    g = df.groupby("home_id")[TARGET]
    df["lag_1h"] = g.shift(1)
    df["lag_24h"] = g.shift(24)
    df["rolling_3h"] = (
        df.groupby("home_id")[TARGET]
          .transform(lambda s: s.rolling(3, min_periods=1).mean().shift(1))
    )
    return df



def temporal_split(df: pd.DataFrame, test_ratio: float = 0.2):
    df = df.sort_values("timestamp").reset_index(drop=True)
    cutoff = df["timestamp"].quantile(1 - test_ratio)
    train = df[df["timestamp"] < cutoff].copy()
    test = df[df["timestamp"] >= cutoff].copy()
    print(f"✓ Сплит по времени: cutoff = {cutoff}")
    return train, test


def fit_encoders(train: pd.DataFrame) -> dict:
    encoders = {}
    for col in CAT_COLS:
        le = LabelEncoder().fit(train[col])
        encoders[col] = le
    return encoders


def apply_encoders(df: pd.DataFrame, encoders: dict) -> pd.DataFrame:
    df = df.copy()
    for col in CAT_COLS:
        le = encoders[col]
        mapping = {cls: i for i, cls in enumerate(le.classes_)}
        df[col + "_enc"] = df[col].map(mapping).fillna(-1).astype(np.int16)
    return df


def build_features(df: pd.DataFrame, with_appliance: bool = True):

    features = [
        "temperature_setting_C",
        "is_occupied",
        "hour", "day_of_month", "month",
        "is_weekend", "holiday",
        "season_enc", "day_of_week_enc",
        "usage_duration_minutes",
        "lag_1h", "lag_24h", "rolling_3h",
    ]
    if with_appliance:
        features.insert(7, "appliance_enc")

    keep = ["home_id", "timestamp", TARGET] + features
    out = df[keep].dropna().reset_index(drop=True)
    return out, features


def save(name: str, df: pd.DataFrame):
    path = OUTPUT_DIR / name
    df.to_csv(path, index=False)
    print(f"  → {path}  ({len(df):,} строк, "
          f"{df.shape[1]} колонок)")



def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CSV
    if not Path(path).exists():
        sys.exit(1)

    OUTPUT_DIR.mkdir(exist_ok=True)
    df = load_data(path)
    df = clean_data(df)

    df = add_time_features(df)
    df = add_lag_features(df)

    train_raw, test_raw = temporal_split(df)

    encoders = fit_encoders(train_raw)
    train_enc = apply_encoders(train_raw, encoders)
    test_enc = apply_encoders(test_raw, encoders)


    train_all, feat_all = build_features(train_enc, with_appliance=True)
    test_all, _ = build_features(test_enc, with_appliance=True)

    hvac_train = train_enc[train_enc["appliance"] == "HVAC"]
    hvac_test = test_enc[test_enc["appliance"] == "HVAC"]
    train_hvac, feat_hvac = build_features(hvac_train, with_appliance=False)
    test_hvac, _ = build_features(hvac_test, with_appliance=False)

    print("\nСохранение:")
    save("climate_train.csv", train_all)
    save("climate_test.csv", test_all)
    save("hvac_train.csv", train_hvac)
    save("hvac_test.csv", test_hvac)
    joblib.dump(encoders, OUTPUT_DIR / "encoders.joblib")
    print(f"  → {OUTPUT_DIR / 'encoders.joblib'}")

    report = (
        "Smart Home Energy Usage Dataset — подготовка\n"
        + "=" * 55 + "\n\n"
        "Набор «все приборы» (climate_*):\n"
        f"  train: {len(train_all):,}\n"
        f"  test:  {len(test_all):,}\n"
        f"  признаки ({len(feat_all)}): {', '.join(feat_all)}\n"
        f"  target: {TARGET}\n\n"
        "Набор «только HVAC» (hvac_*):\n"
        f"  train: {len(train_hvac):,}\n"
        f"  test:  {len(test_hvac):,}\n"
        f"  признаки ({len(feat_hvac)}): {', '.join(feat_hvac)}\n"
        f"  target: {TARGET}\n\n"
        "Период:\n"
        f"  train: {train_all.timestamp.min()} — {train_all.timestamp.max()}\n"
        f"  test:  {test_all.timestamp.min()} — {test_all.timestamp.max()}\n\n"
        "Кодировщики:\n"
        f"  appliance:   {list(encoders['appliance'].classes_)}\n"
        f"  season:      {list(encoders['season'].classes_)}\n"
        f"  day_of_week: {list(encoders['day_of_week'].classes_)}\n"
    )
    (OUTPUT_DIR / "prepare_report.txt").write_text(report, encoding="utf-8")
    print("\n" + report)


if __name__ == "__main__":
    main()