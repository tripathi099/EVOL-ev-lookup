from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib

# Load the dataset
APP_DIR = Path(__file__).resolve().parent
DATASET_PATH = APP_DIR / "static" / "data" / "electric_vehicle_dataset.csv"
df = pd.read_csv(DATASET_PATH)

# Data Exploration
print("Initial Dataset Shape:", df.shape)
print("Missing Values:")
print(df.isnull().sum())

# Select relevant columns for prediction
columns_to_use = [
    "County",
    "City",
    "Model Year",
    "Electric Vehicle Type",
    "Electric Range"
]
data = df[columns_to_use].dropna()

# Encode categorical variables
label_encoders = {}
for col in ["County", "City", "Electric Vehicle Type"]:
    le = LabelEncoder()
    data[col] = le.fit_transform(data[col])
    label_encoders[col] = le

# Features and target variable
X = data.drop("Electric Range", axis=1)
y = data["Electric Range"]

# Normalize numerical features
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Split data into training and testing sets
X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42)

# Train a Random Forest Regressor
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Evaluate the model
predictions = model.predict(X_test)
mae = mean_absolute_error(y_test, predictions)
mse = mean_squared_error(y_test, predictions)
r2 = r2_score(y_test, predictions)

print("Model Evaluation:")
print(f"Mean Absolute Error (MAE): {mae}")
print(f"Mean Squared Error (MSE): {mse}")
print(f"R-squared (R2): {r2}")

# Save the trained model
MODEL_DIR = APP_DIR / "static" / "model"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "ev_registration_model.pkl"
joblib.dump(model, MODEL_PATH)
print(f"Model saved to {MODEL_PATH}")

# Save the scaler and encoders
joblib.dump(scaler, MODEL_DIR / "scaler.pkl")
joblib.dump(label_encoders, MODEL_DIR / "label_encoders.pkl")
print("Scaler and encoders saved.")
