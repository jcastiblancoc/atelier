# EXPLANATION: Phase 1 End-to-End Workflow

## The Complete Picture

You now have all the tools to train and predict. Here's how they all work together:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│                    PHASE 1 END-TO-END WORKFLOW                          │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘

STEP 1: Ensure Phase 0 is running
├─ make up        ← Starts Postgres, MLflow, Metabase, Airflow, etc
├─ make seed      ← Loads synthetic data into Postgres
└─ make test      ← Verifies schema is correct

STEP 2: Train the model (Phase 1)
├─ make train
│  └─ Runs: python -m models.demand_forecast.train
│     ├─ config.py:    Loads configuration parameters
│     ├─ features.py:  Calls create_features() to transform raw data
│     ├─ train.py:     
│     │  ├─ Connects to Postgres
│     │  ├─ Loads transactions, inventory, store_traffic
│     │  ├─ Creates 25+ numeric features
│     │  ├─ Trains XGBoost model
│     │  ├─ Logs metrics to MLflow
│     │  └─ Saves model to disk + Postgres
│     └─ Postgres:     forecast_predictions table now has training data
│
└─ Output:
   ├─ Disk: models/demand-forecast/artifacts/xgboost_demand_*.pkl
   ├─ MLflow: http://localhost:5500
   │  └─ Experiment: "demand-forecast"
   │  └─ Run with params, metrics, model artifact
   └─ Postgres: forecast_predictions table

STEP 3: Make predictions (Phase 1)
├─ make predict
│  └─ Runs: python -m models.demand_forecast.predict
│     ├─ Loads latest trained model
│     ├─ Fetches recent data from Postgres
│     ├─ Creates features with get_inference_features()
│     ├─ Calls model.predict() for tomorrow
│     └─ Saves predictions to Postgres
│
└─ Output:
   └─ Postgres: forecast_predictions table updated with tomorrow's forecast

STEP 4: View results
├─ MLflow:    http://localhost:5500
│  └─ Experiment "demand-forecast" → Run → Metrics (MAE, RMSE, R²)
├─ Postgres:  make db  (or query forecast_predictions directly)
├─ Metabase:  http://localhost:3000
│  └─ Dashboard queries forecast_predictions table
└─ Optional: Create Metabase dashboard to visualize predictions
```

---

## What Each File Does

### config.py — Configuration
**File:** `models/demand-forecast/config.py`

**Purpose:** Store all model parameters in one place.

**Key Classes:**
- `DemandForecastConfig`: Dataclass with 20+ parameters
- `DEFAULT_CONFIG`: For local/free tier (100 trees, 7-day lookback)
- `PRODUCTION_CONFIG`: For production/paid tier (200 trees, 30-day lookback)

**Example Usage:**
```python
from models.demand_forecast.config import DEFAULT_CONFIG
print(DEFAULT_CONFIG.n_estimators)  # 100
print(DEFAULT_CONFIG.lookback_days)  # 7
```

**Why This Matters:**
- Change ONE file (config.py) → entire pipeline updates
- No hardcoded numbers scattered across the codebase
- Easy to test different hyperparameters

---

### features.py — Feature Engineering
**File:** `models/demand-forecast/features.py`

**Purpose:** Transform raw data into ML-ready numbers.

**Key Functions:**

#### 1. `create_features(transactions, inventory, store_traffic, config)`
**What It Does:**
1. Aggregates daily sales per store/product
2. Creates lag features (1d, 7d, 14d ago)
3. Creates rolling averages (3d, 7d)
4. Adds temporal features (day_of_week, day_of_month, etc)
5. Integrates inventory levels and foot traffic

**Input:** Raw DataFrames from Postgres
**Output:** DataFrame with 25+ numeric columns

**Code Example:**
```python
from models.demand_forecast.features import create_features
from models.demand_forecast.config import DEFAULT_CONFIG

features = create_features(
    transactions=trans_df,
    inventory=inv_df, 
    store_traffic=traffic_df,
    config=DEFAULT_CONFIG
)
print(features.shape)  # e.g., (1000, 25)
```

#### 2. `get_training_features(features, config)`
**What It Does:**
- Separates X (features) from y (target=demand)
- Removes rows with NaN values
- Ready for training

**Output:** X (feature matrix), y (target vector)

**Code Example:**
```python
X, y = get_training_features(features, DEFAULT_CONFIG)
model.fit(X, y)  # Now train!
```

#### 3. `get_inference_features(features, config)`
**What It Does:**
- Same as get_training_features, but WITHOUT y
- Used when predicting future (we don't know actual demand yet)

**Output:** X only (feature matrix)

**Code Example:**
```python
X = get_inference_features(features, DEFAULT_CONFIG)
predictions = model.predict(X)  # Tomorrow's demand!
```

---

### train.py — Train the Model
**File:** `models/demand-forecast/train.py`

**Purpose:** Train XGBoost on historical data and log to MLflow.

**Main Function:** `train_demand_forecast(config=None, profile="local")`

**What It Does:**
1. Connects to Postgres
2. Loads transactions, inventory, store_traffic
3. Creates features using features.py
4. Splits data: 80% train, 20% test
5. Trains XGBoost with config parameters
6. Calculates metrics: MAE, RMSE, R²
7. Logs everything to MLflow
8. Saves model to disk
9. Writes predictions to Postgres

**Usage:**
```bash
# From terminal
make train

# Or direct Python
python -m models.demand_forecast.train
```

**Code Usage:**
```python
from models.demand_forecast.train import train_demand_forecast

results = train_demand_forecast(profile="local")
print(results)
# {'mae': 2.3, 'rmse': 3.1, 'r2': 0.92, ...}
```

**Output:**
- **Disk:** `models/demand-forecast/artifacts/xgboost_demand_*.pkl`
- **MLflow:** Experiment "demand-forecast" with metrics
- **Postgres:** forecast_predictions table

---

### predict.py — Make Predictions
**File:** `models/demand-forecast/predict.py`

**Purpose:** Use trained model to predict tomorrow's demand.

**Main Function:** `predict_demand(config=None, profile="local", forecast_days=1)`

**What It Does:**
1. Loads latest trained model from disk
2. Fetches recent data from Postgres (last 30 days)
3. Creates features for the forecast period
4. Makes predictions
5. Saves predictions to Postgres (for Metabase)

**Usage:**
```bash
# From terminal
make predict

# Or direct Python
python -m models.demand_forecast.predict
```

**Code Usage:**
```python
from models.demand_forecast.predict import predict_demand

results = predict_demand(forecast_days=1)
print(results)
# {'num_predictions': 250, 'prediction_date': '2024-01-21', ...}
```

**Output:**
- **Postgres:** forecast_predictions table with tomorrow's forecast

---

### metrics.py — Evaluation Metrics
**File:** `models/demand-forecast/metrics.py`

**Purpose:** Calculate performance metrics.

**Key Functions:**

#### `mae(y_true, y_pred)` — Mean Absolute Error
Average prediction error in units.
- Lower is better
- Example: 2.3 means on average we're off by 2.3 units

#### `rmse(y_true, y_pred)` — Root Mean Squared Error
Penalizes large errors more than MAE.
- Lower is better
- Example: 3.1 means typical error magnitude

#### `mape(y_true, y_pred)` — Mean Absolute Percentage Error
Error as percentage of actual value.
- Lower is better
- Example: 15% means on average we're off by 15%

#### `r2(y_true, y_pred)` — R² Coefficient
How well the model explains variance.
- 1.0 = perfect, 0.5 = explains 50%, 0.0 = no better than mean
- Example: 0.92 means model explains 92% of variation

**Usage:**
```python
from models.demand_forecast.metrics import evaluate_model, print_metrics

y_true = [5, 3, 8, 2]
y_pred = [4, 4, 7, 3]

metrics = evaluate_model(y_true, y_pred)
print_metrics(y_true, y_pred)

# Output:
# MAE:   1.0000 units
# RMSE:  1.0000 units
# MAPE:  28.93%
# R²:    0.8276
```

---

## Real-World Workflow

### Local Development (Your Laptop)

```bash
# 1. Start infrastructure
make up        # ~1 min
make seed      # ~30 sec
make test      # ~5 sec (verify schema)

# 2. Train model
make train     # ~2 min
# Output:
# ✅ Training complete
# MAE:  2.3
# RMSE: 3.1
# R²:   0.92

# 3. Make predictions
make predict   # ~30 sec
# Output:
# ✅ Prediction complete
# Generated 250 predictions for 2024-01-21

# 4. View results
# MLflow:   http://localhost:5500 → Experiment "demand-forecast"
# Postgres: make db → SELECT * FROM forecast_predictions;
# Metabase: http://localhost:3000 → Create dashboard
```

**Total Time:** ~5 minutes from cold start to trained model + predictions.

---

## How It All Connects

```
Phase 0 (Infrastructure)
├─ Postgres (data)
│  └─ Tables: products, transactions, inventory, store_traffic
├─ MLflow (registry)
│  └─ Experiments, runs, metrics, model artifacts
├─ Metabase (BI)
│  └─ Dashboards query Postgres
└─ Airflow (orchestration)
   └─ Schedules daily training/prediction

↓↓↓

Phase 1 (Model) — YOUR CODE
├─ config.py
│  └─ Defines all parameters
├─ features.py
│  └─ Transforms raw data to features
├─ train.py
│  └─ Trains XGBoost, logs to MLflow, saves to Postgres
├─ predict.py
│  └─ Makes predictions, saves to Postgres
└─ metrics.py
   └─ Calculates MAE, RMSE, MAPE, R²

↓↓↓

Results
├─ MLflow: http://localhost:5500
│  └─ Experiment "demand-forecast" with all training runs
├─ Postgres: forecast_predictions table
│  └─ Predictions for each store/product/date
└─ Metabase: http://localhost:3000
   └─ Dashboard visualizing predictions vs actual
```

---

## Decoupled Design (Why This Matters)

The beautiful part: **You can swap implementations without changing anything else.**

**Example 1: Different algorithm**
```python
# Currently using XGBoost
# To try LightGBM instead:

# In train.py, just change:
# from xgboost import XGBRegressor
# to:
# from lightgbm import LGBMRegressor

# No changes needed in config.py, features.py, predict.py!
```

**Example 2: Different database**
```python
# Currently using Postgres
# To use BigQuery instead:

# In train.py, just change:
# conn = psycopg2.connect(...)  # Postgres
# to:
# client = bigquery.Client()    # BigQuery

# Same features.py, train logic, metrics!
```

**Example 3: Different cloud**
```python
# Currently local (Postgres, MLflow)
# To use AWS:

# In train.py, change config and connections:
# config = PRODUCTION_CONFIG  # Different hyperparams
# conn = rds_connection()     # AWS RDS instead of local Postgres
# mlflow.set_tracking_uri("s3://...")  # S3 artifact store

# Same training logic!
```

---

## Next Steps

✅ Phase 0: Infrastructure foundation  
✅ Phase 1: Demand forecast model  
  ├─ ✅ config.py (parameters)  
  ├─ ✅ features.py (feature engineering)  
  ├─ ✅ train.py (training)  
  ├─ ✅ predict.py (predictions)  
  ├─ ✅ metrics.py (evaluation)  
  ├─ ⏳ tests/ (unit + integration tests)  
  └─ ⏳ Airflow DAG (orchestration)  

➡️ **Now:** Test everything end-to-end

```bash
make up && make seed && make train && make predict
```

Then:
- Review MLflow: http://localhost:5500
- Query Postgres: `make db`
- Build Metabase dashboard

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Failed to connect to Postgres" | Ensure `make up` completed and `make seed` ran |
| "Model not found" | Run `make train` first before `make predict` |
| "No features created" | Check data in Postgres: `make db` → SELECT COUNT(*) FROM transactions; |
| "MLflow experiment not visible" | Visit http://localhost:5500 and refresh |

---

**Ready to test?** Run:
```bash
make up && make seed && make train
```

Then check:
- MLflow: http://localhost:5500
- Postgres: `make db` → `SELECT * FROM forecast_predictions LIMIT 5;`
