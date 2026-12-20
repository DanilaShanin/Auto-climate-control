
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error

def train():

    df = pd.read_csv("climate_dataset.csv")

    features = ["outdoor_temp", "indoor_temp", "hour", "heater_on", "ac_on"]
    X = df[features]
    y = df["next_indoor_temp"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42)
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    r2 = r2_score(y_test, predictions)
    mae = mean_absolute_error(y_test, predictions)

    print("\n" + "=" * 45)
    print(" РЕЗУЛЬТАТЫ ОБУЧЕНИЯ:")
    print(f"  R²:  {r2:.4f}")
    print(f"  MAE: {mae:.2f} °C")
    print("=" * 45)

    joblib.dump(model, "climate_model.joblib")

if __name__ == "__main__":
    train()