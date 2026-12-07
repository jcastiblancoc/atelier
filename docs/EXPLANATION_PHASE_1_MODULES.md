# EXPLANATION: Phase 1 Modules — config.py, features.py, train.py, predict.py

## Overview

Phase 1 has **4 main Python modules** in `models/demand-forecast/`:

```
models/demand-forecast/
├── config.py          ← 🔧 Configuration (parameters)
├── features.py        ← 🧮 Feature engineering (transform data)
├── train.py           ← 🤖 Train XGBoost model
└── predict.py         ← 🔮 Make predictions with trained model
```

Each module has a **specific purpose**. Let's understand each one.

---

## Module 1: config.py — Configuration

### Purpose
**Store ALL model parameters in ONE place.**

Instead of hardcoding numbers in multiple files:
```python
# BAD: Numbers scattered everywhere
n_estimators = 100  # in train.py
lookback_days = 7   # in features.py
learning_rate = 0.1 # in train.py
```

We centralize them:
```python
# GOOD: Everything in config.py
config = DemandForecastConfig(
    n_estimators=100,
    lookback_days=7,
    learning_rate=0.1,
)
```

### Structure

```python
@dataclass
class DemandForecastConfig:
    # Feature engineering
    lookback_days: int = 7              # Look back 7 days for history
    lag_features: list[int] = [1, 7, 14]  # Create lags: 1day, 7days, 14days
    rolling_windows: list[int] = [3, 7]   # Rolling averages over 3 and 7 days
    
    # XGBoost hyperparameters
    n_estimators: int = 100             # Number of trees
    max_depth: int = 6                  # Tree depth
    learning_rate: float = 0.1          # How fast to learn
    
    # Training
    test_split: float = 0.2             # 80% train, 20% test
    random_state: int = 42              # Seed for reproducibility
```

### Real Example

```python
# Phase 0 (Local): lightweight config
config_local = DemandForecastConfig()
print(config_local.n_estimators)  # Output: 100

# Phase 5 (Production): heavier config
config_prod = DemandForecastConfig(
    n_estimators=200,           # More trees
    max_depth=8,                # Deeper trees
    lookback_days=30,           # More history
)
print(config_prod.n_estimators)  # Output: 200
```

### Why This Matters

You can **swap configs without changing code**:

```python
# In train.py:
if os.getenv('ATELIER_PROFILE') == 'local':
    config = DEFAULT_CONFIG
elif os.getenv('ATELIER_PROFILE') == 'cloud':
    config = PRODUCTION_CONFIG

# Rest of code is the same!
# Just using different parameters.
```

---

## Module 2: features.py — Feature Engineering

### Purpose
**Transform raw data (transactions, inventory, traffic) into ML-ready numbers.**

XGBoost can't understand:
- "2024-01-15 15:30:00" (datetime)
- "store_001" (text)
- "SKU-0001" (text)

It needs:
- 0.5, 2.3, 1, 7, 0 (numbers)

### Key Functions

#### Function 1: `create_features()`

**Input:**
- transactions: DataFrame with sales data
- inventory: DataFrame with stock levels
- store_traffic: DataFrame with foot traffic
- config: DemandForecastConfig()

**What it does:**
1. **Aggregate by day**: Sum daily sales per store/product
2. **Create lags**: "What was demand 1/7/14 days ago?"
3. **Create rolling averages**: "What's the 3-day/7-day average?"
4. **Extract temporal features**: Day of week, day of month, etc.
5. **Add inventory info**: Current stock levels
6. **Add traffic info**: Store foot traffic

**Output:** DataFrame with 25+ columns of numeric features

**Real Example:**

```
Input (raw transactions):
  2024-01-15 15:30, store_001, SKU-0001, qty=1
  2024-01-15 15:45, store_001, SKU-0001, qty=2
  2024-01-15 16:00, store_001, SKU-0001, qty=2

Output (after create_features):
  date           | store_id  | product_id | demand_qty | demand_lag_1d | day_of_week | ...
  2024-01-15     | store_001 | SKU-0001   | 5          | 3             | 0           | ...
  2024-01-16     | store_001 | SKU-0001   | 7          | 5             | 1           | ...
```

#### Function 2: `get_training_features()`

**Input:**
- features: Output from create_features()
- config: DemandForecastConfig()

**What it does:**
1. Select only feature columns (remove date, IDs)
2. Separate target (demand_qty) from features
3. Remove rows with missing data (early days with NaN lags)

**Output:** 
- X: Matrix of features (1000 rows × 25 columns)
- y: Vector of demands (1000 values)

**Used by:** train.py

```python
X, y = get_training_features(features, config)
model.fit(X, y)  # Train with these X, y
```

#### Function 3: `get_inference_features()`

**Input:**
- features: Output from create_features()
- config: DemandForecastConfig()

**What it does:**
- Same as get_training_features, but **without y** (target)
- Because we don't have the future demand yet!

**Output:** 
- X: Matrix of features (for future days)

**Used by:** predict.py

```python
X_tomorrow = get_inference_features(features_tomorrow, config)
predictions = model.predict(X_tomorrow)  # Predict without knowing actual demand
```

---

## Module 3: train.py — Train the Model

### Purpose
**Train XGBoost on historical data and log results to MLflow.**

### Process

```
1. Connect to Postgres (Fase 0)
   ├─ Read transactions, inventory, traffic tables
   
2. Feature Engineering (features.py)
   ├─ create_features() → 25+ numeric columns
   ├─ get_training_features() → X, y ready for ML
   
3. Train XGBoost
   ├─ Split: 80% training, 20% validation
   ├─ Fit model on historical data
   
4. Evaluate
   ├─ Calculate MAE (Mean Absolute Error)
   ├─ Calculate RMSE (Root Mean Squared Error)
   ├─ Calculate R² (Coefficient of determination)
   
5. Log to MLflow (Fase 0)
   ├─ Save parameters
   ├─ Save metrics
   ├─ Save model artifact
   
6. Save Model
   ├─ Pickle to disk
   ├─ Or to S3/MinIO (Fase 0)
```

### Real Code Flow

```python
# train.py
import psycopg2
from models.demand_forecast.config import DEFAULT_CONFIG
from models.demand_forecast.features import create_features, get_training_features
import xgboost as xgb
import mlflow

# 1. Connect to Postgres
conn = psycopg2.connect("dbname=atelier user=atelier host=localhost")
transactions = pd.read_sql("SELECT * FROM transactions", conn)
inventory = pd.read_sql("SELECT * FROM inventory", conn)
store_traffic = pd.read_sql("SELECT * FROM store_traffic", conn)

# 2. Create features
config = DEFAULT_CONFIG
features = create_features(transactions, inventory, store_traffic, config)
X, y = get_training_features(features, config)

# 3. Train
model = xgb.XGBRegressor(**config.__dict__)
model.fit(X, y)

# 4. Evaluate
pred = model.predict(X)
mae = mean_absolute_error(y, pred)
rmse = sqrt(mean_squared_error(y, pred))

# 5. Log to MLflow
mlflow.set_experiment("demand-forecast")
mlflow.log_params(config.__dict__)
mlflow.log_metrics({'mae': mae, 'rmse': rmse})
mlflow.sklearn.log_model(model, "xgboost-demand")

# 6. Save
mlflow.end_run()
```

### Output

**MLflow (http://localhost:5500):**
- Experiment: "demand-forecast"
- Run with:
  - Parameters: lookback_days=7, n_estimators=100, etc.
  - Metrics: mae=2.3, rmse=3.1, r2=0.92
  - Artifact: trained model (pickle)

---

## Module 4: predict.py — Make Predictions

### Purpose
**Use trained model to predict tomorrow's demand.**

### Process

```
1. Load trained model from MLflow
   ├─ Get latest model version
   
2. Load new data (last 24 hours)
   ├─ Read today's transactions, inventory, traffic
   
3. Create features for tomorrow
   ├─ create_features() with new data
   ├─ get_inference_features() (no target needed)
   
4. Predict
   ├─ model.predict(X_tomorrow) → [5, 3, 8, ...]
   
5. Write predictions to Postgres (Fase 0)
   ├─ INSERT INTO forecast_predictions
   
6. Verify in Metabase (Fase 0)
   ├─ Dashboard updates automatically
```

### Real Code Flow

```python
# predict.py
import mlflow
from models.demand_forecast.features import create_features, get_inference_features

# 1. Load model
model = mlflow.sklearn.load_model("models:/xgboost-demand/latest")

# 2. Load new data (today)
conn = psycopg2.connect("dbname=atelier user=atelier host=localhost")
new_transactions = pd.read_sql(
    "SELECT * FROM transactions WHERE event_ts >= CURRENT_DATE",
    conn
)
new_inventory = pd.read_sql(
    "SELECT * FROM inventory WHERE snapshot_date = CURRENT_DATE",
    conn
)
new_traffic = pd.read_sql(
    "SELECT * FROM store_traffic WHERE sale_date = CURRENT_DATE",
    conn
)

# 3. Create features for tomorrow
features = create_features(new_transactions, new_inventory, new_traffic, config)
X_tomorrow = get_inference_features(features, config)

# 4. Predict
predictions = model.predict(X_tomorrow)
# predictions = [5, 3, 8, ...]  (demand for each store/product tomorrow)

# 5. Write to Postgres
for i, pred in enumerate(predictions):
    cursor.execute("""
        INSERT INTO forecast_predictions 
        (prediction_date, store_id, product_id, predicted_qty, model_version)
        VALUES (%s, %s, %s, %s, %s)
    """, (tomorrow, store_id, product_id, pred, "v1"))
conn.commit()

# 6. Metabase sees new data, updates dashboard
```

---

## How They Connect

```
Phase 0 (Infrastructure)
   ├─ Postgres: stores data
   ├─ MLflow: stores models
   └─ Metabase: visualizes results

config.py ← Defines ALL parameters
   ↓
features.py ← Transform raw data to numbers
   ├─ create_features()
   ├─ get_training_features()
   └─ get_inference_features()
   ↓
train.py ← Train model on historical data
   ├─ Read from Postgres
   ├─ Use features.py to transform
   ├─ Train XGBoost
   └─ Log to MLflow
   ↓
predict.py ← Predict future demand
   ├─ Load model from MLflow
   ├─ Read today's data from Postgres
   ├─ Use features.py to transform
   ├─ Predict tomorrow
   └─ Write to Postgres
   ↓
Metabase ← Visualize results
   └─ Show predictions vs actual
```

---

## Summary Table

| Module | Input | Process | Output | Used By |
|--------|-------|---------|--------|---------|
| **config.py** | — | Store parameters | Config object | features.py, train.py, predict.py |
| **features.py** | Raw data (Postgres) | Transform to 25+ features | X, y matrices | train.py, predict.py |
| **train.py** | X, y from features.py | Train XGBoost + log | Model in MLflow | Scheduled daily by Airflow |
| **predict.py** | Model from MLflow | Make predictions | Forecasts | Write to Postgres, Metabase |

---

## Next Steps

1. ✅ Understand config.py (read parameters once)
2. ✅ Understand features.py (transforms data)
3. ➡️ **Now:** Implement train.py and predict.py
4. ➡️ Create Airflow DAG that orchestrates everything
5. ➡️ Create tests for all modules

Ready to build train.py?
