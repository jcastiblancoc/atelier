# QUICK REFERENCE: Fase 1 Demand Forecast

## In 60 Seconds

**Fase 1** is a demand forecast model built on top of **Fase 0** infrastructure.

### The Flow
```
Postgres (Fase 0)
   ↓ (read data)
Features (features.py)
   ↓ (transform)
XGBoost Training (train.py)
   ↓ (train model)
MLflow & Postgres (Fase 0)
   ↓ (store results)
Metabase Dashboard (Fase 0)
```

---

## Files Overview

| File | Lines | Purpose |
|------|-------|---------|
| **config.py** | 60 | 20+ parameters (DEFAULT_CONFIG, PRODUCTION_CONFIG) |
| **features.py** | 180 | Transform raw data → 25+ ML-ready features |
| **train.py** | 290 | Train XGBoost, log to MLflow, save to Postgres |
| **predict.py** | 260 | Load model, predict tomorrow, save to Postgres |
| **metrics.py** | 140 | MAE, RMSE, MAPE, R² calculation |

**Total Phase 1 Code:** ~930 lines of pure Python

---

## Key Classes & Functions

### config.py
```python
@dataclass
class DemandForecastConfig:
    lookback_days: int = 7           # How far back to look
    lag_features: list = [1, 7, 14]  # Lag days
    n_estimators: int = 100          # XGBoost trees
    max_depth: int = 6               # Tree depth
    learning_rate: float = 0.1       # Learning rate
    test_split: float = 0.2          # Train/test split

DEFAULT_CONFIG      # For local/free
PRODUCTION_CONFIG   # For cloud/paid
```

### features.py
```python
# Transform raw data to features
features = create_features(
    transactions=df,
    inventory=df,
    store_traffic=df,
    config=config
)
# Output: (1000 rows, 25 columns)

# Prepare training
X, y = get_training_features(features, config)
# X: (1000, 25), y: (1000,)

# Prepare inference
X = get_inference_features(features, config)
# X: (1000, 25) - for prediction
```

### train.py
```python
results = train_demand_forecast(
    config=DEFAULT_CONFIG,
    profile="local"
)
# Returns: {'mae': 2.3, 'rmse': 3.1, 'r2': 0.92, ...}
```

### predict.py
```python
results = predict_demand(
    config=DEFAULT_CONFIG,
    profile="local",
    forecast_days=1  # Tomorrow
)
# Returns: {'num_predictions': 250, 'prediction_date': '2024-01-21', ...}
```

### metrics.py
```python
from models.demand_forecast.metrics import evaluate_model

metrics = evaluate_model(y_true, y_pred)
# Returns: {'mae': 2.3, 'rmse': 3.1, 'mape': 15.2, 'r2': 0.92}
```

---

## Run Commands

```bash
# Levanta infraestructura (Fase 0)
make up              # ~1 min

# Carga datos sintéticos (Fase 0)
make seed            # ~30 sec

# Entrena modelo (Fase 1)
make train           # ~2 min

# Hace predicciones (Fase 1)
make predict         # ~30 sec

# Ve logs
make logs

# Accede a Postgres
make db

# Para todo
make down
```

---

## See Results

**MLflow:** http://localhost:5500
- Experiment "demand-forecast"
- View params, metrics, model artifacts

**Postgres:** `make db`
```sql
SELECT * FROM forecast_predictions LIMIT 5;
```

**Metabase:** http://localhost:3000
- Create dashboard querying `forecast_predictions` table

---

## Data Flow

```
Phase 0: Postgres Tables
├─ products       (50 SKUs)
├─ transactions   (1,000 sales)
├─ inventory      (1,800 snapshots)
└─ store_traffic  (150 records)

Phase 1: Transform
├─ create_features() → (1000 rows, 25 columns)
├─ Lags: [1d, 7d, 14d]
├─ Rolling: [3d, 7d]
├─ Temporal: day_of_week, day_of_month, ...
├─ Inventory & Traffic
└─ → ML-ready X, y matrices

Phase 1: Train
├─ XGBRegressor(n_estimators=100, max_depth=6, ...)
├─ Split: 80% train, 20% test
├─ Fit: X, y → model
└─ Evaluate: MAE, RMSE, R²

Phase 0: Store Results
├─ MLflow: Params, metrics, model
├─ Postgres: forecast_predictions table
└─ Metabase: Dashboard queries
```

---

## Performance Metrics Explained

| Metric | Range | Interpretation |
|--------|-------|-----------------|
| **MAE** | 0-∞ | Avg error in units. Lower = better |
| **RMSE** | 0-∞ | Penalizes large errors. Lower = better |
| **MAPE** | 0-100% | % error. <10% = excellent, >20% = poor |
| **R²** | -∞ to 1 | Variance explained. 1=perfect, 0=mean baseline |

Example results:
- MAE = 2.3 → On average, predict ±2.3 units off
- RMSE = 3.1 → Typical magnitude of error
- MAPE = 15.2% → On average, 15% error
- R² = 0.92 → Model explains 92% of variance

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Failed to connect to Postgres" | Ensure `make up` and `make seed` completed |
| "Model not found" | Run `make train` first |
| "No features created" | Check data: `make db` → SELECT COUNT(*) FROM transactions; |
| "No MLflow runs visible" | Refresh http://localhost:5500 |

---

## Modify & Experiment

### Change Hyperparameters
Edit `models/demand-forecast/config.py`:
```python
DEFAULT_CONFIG = DemandForecastConfig(
    n_estimators=200,  # More trees
    max_depth=8,       # Deeper
    learning_rate=0.05 # Slower learning
)
```
Then: `make train`

### Add Features
Edit `models/demand-forecast/features.py`:
```python
# In create_features(), add:
features['custom_feature'] = ...
```
Then: `make train`

### Try Different Algorithm
Edit `models/demand-forecast/train.py`:
```python
# Replace:
# from xgboost import XGBRegressor
# with:
# from lightgbm import LGBMRegressor
```

---

## Decoupled Design Benefits

```
Phase 0: Infra Interface     Phase 1: Model Implementation
├─ Postgres                  ├─ config.py
├─ MLflow                    ├─ features.py
├─ Metabase                  ├─ train.py
└─ Airflow                   └─ predict.py

Benefit: Change Phase 1 WITHOUT changing Phase 0
         Change Phase 0 WITHOUT changing Phase 1
```

**Example:** Swap algorithms (XGBoost → LightGBM)
- Only modify: train.py, predict.py
- Unchanged: config.py, features.py, rest of system
- Postgres, MLflow, Metabase continue working

---

## Next Steps

✅ Phase 0: Infrastructure (Complete)
✅ Phase 1: Model (Complete)
⏳ Phase 1.5: Tests (test_features.py, test_train.py)
⏳ Phase 1.5: Airflow DAG (orchestration)
⏳ Phase 2: Kubernetes deployment
⏳ Phase 3: Multi-model ensemble
⏳ Phase 4: CI/CD pipelines
⏳ Phase 5: Cloud deployment (AWS/GCP)
⏳ Phase 6: Advanced features (Feast, Weights & Biases)

---

## Documentation Map

- **docs/README.md** ← Start here (index)
- **EXPLANATION_PHASE_0_FOUNDATION.md** (what is Phase 0)
- **EXPLANATION_PHASE_1_ARCHITECTURE.md** (diagrams)
- **EXPLANATION_PHASE_1_MODULES.md** (code details)
- **EXPLANATION_PHASE_1_HOW_IT_WORKS.md** (coupling)
- **EXPLANATION_PHASE_1_END_TO_END.md** (execution)

---

## Git Info

Branch: `fase-1/demand-forecast`

Commits:
- ce7e857: Phase 0 complete (Makefile, data generator)
- 7c1243d: Phase 1 implementation (config, features, train, predict)
- 4cb9828: Documentation (5 docs + index)

Push to main when ready:
```bash
git checkout main
git merge fase-1/demand-forecast
git push origin main
```

---

**Last Updated:** January 2024
**Status:** ✅ Fase 1 Complete

Puedes empezar con: `make up && make seed && make train` 🚀
