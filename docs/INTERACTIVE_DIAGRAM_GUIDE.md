# Interactive Architecture Diagram Guide

## Overview

The interactive diagram (`interactive_architecture.html`) provides a visual, clickable interface to explore the entire Atelier MLOps platform architecture. It's designed for stakeholders, engineers, and architects to quickly understand:

- **What** each component does
- **Why** it's needed
- **How** it works
- **How** it couples with other components

## Accessing the Diagram

### Local Development
```bash
# 1. Open in your browser directly
open docs/interactive_architecture.html

# Or use a simple HTTP server
cd docs
python3 -m http.server 8000
# Visit http://localhost:8000/interactive_architecture.html
```

### On GitHub
The diagram is included in the repository and can be viewed by:
1. Cloning the repo
2. Opening `docs/interactive_architecture.html` in any modern browser
3. No dependencies required - it's pure HTML/CSS/JavaScript

## Diagram Structure

### Two Phases

The diagram separates the platform into two distinct phases:

#### 📦 **Fase 0: Infrastructure & Foundation** (Blue components)
8 services that form the backbone of the platform:

- **PostgreSQL** - Relational database (products, transactions, inventory, predictions)
- **MLflow** - Experiment tracking and model registry
- **Metabase** - Business intelligence dashboards
- **Apache Airflow** - Workflow orchestration and scheduling
- **MinIO** - S3-compatible object storage
- **Redis** - In-memory cache and session store
- **Docker** - Containerization and deployment
- **Makefile** - Build automation and command interface

**Key Insight**: Fase 0 is infrastructure-agnostic. The same docker-compose.yml works:
- Local: `make up` → Docker containers on your laptop
- Cloud: Same config → Kubernetes pods on GCP/AWS

#### 🧠 **Fase 1: Demand Forecast Model** (Red components)
5 Python modules that implement the ML pipeline:

- **config.py** - Configuration and hyperparameters
- **features.py** - Feature engineering (25+ features)
- **train.py** - Model training orchestrator
- **predict.py** - Inference and predictions
- **metrics.py** - Evaluation and drift detection

**Key Insight**: Fase 1 models are decoupled from infrastructure. Same train.py works:
- Local: `make train` → reads from local Postgres
- Production: Same code → reads from CloudSQL RDS with BigQuery features

## How to Use the Interactive Diagram

### Clicking Components

1. **Click any colored box** (Fase 0 or Fase 1 component)
2. **A modal appears** showing:
   - **What?** - Purpose and high-level function
   - **Why?** - Business/technical rationale
   - **How?** - Implementation details and typical usage
   - **Coupling** - Relationships with other components
   - **Key Details** - Specific configuration, tables, DAGs, or parameters

3. **Close** by clicking the X, clicking outside, or pressing Escape

### Example Interaction

**Scenario**: You're a backend engineer, want to understand how forecasts get to Metabase.

1. Click **PostgreSQL** → Learn about `forecast_predictions` table structure
2. Click **Metabase** → Understand it queries the same table, creates dashboards
3. Click **train.py** → See it writes predictions to Postgres
4. Click **Airflow** → Understand daily scheduling of train.py
5. Click **config.py** → See how to adjust model hyperparameters

**Flow**: train.py (1) → Postgres (2) → Metabase dashboard (3), all orchestrated by Airflow (4), configured in config.py (5)

## Component Details Walkthrough

### PostgreSQL (Fase 0)
- **Central data warehouse**: All retail transactions, inventory, predictions live here
- **Tables used by Fase 1**:
  - `products` (product_id, name, category)
  - `transactions` (product_id, store_id, quantity, price, timestamp)
  - `inventory` (product_id, store_id, stock_level, timestamp)
  - `store_traffic` (store_id, customer_count, timestamp)
  - `forecast_predictions` (product_id, store_id, forecast_date, predicted_demand) ← Written by Fase 1

### MLflow (Fase 0)
- **Model tracking server**: Every train.py run logs:
  - Hyperparameters (n_estimators=100, max_depth=7, etc.)
  - Metrics (MAE, RMSE, R² on train/test sets)
  - Model artifact (trained XGBoost binary)
- **Versioning**: Easy rollback if new model performs worse than previous

### Metabase (Fase 0)
- **Business dashboards**: Stakeholders (product, sales, ops) query forecast accuracy
- **No SQL needed**: Pre-built dashboards showing:
  - Actual vs Predicted demand by product
  - Forecast accuracy trends
  - Store-level performance
  - Anomaly detection alerts

### Apache Airflow (Fase 0)
- **Daily job scheduling**:
  - `daily_forecast_train`: 2 AM → runs `make train` → retrains model on latest data
  - `hourly_forecast_predict`: Every hour → runs `make predict` → generates next 7 days forecasts
  - `weekly_evaluation`: Every Monday → compares predictions vs actual sales
- **Automatic retries** if any step fails
- **Email notifications** on success/failure

### MinIO (Fase 0)
- **Large file storage**: Raw datasets, feature matrices, model binaries
- **S3 compatibility**: Code uses `s3://` paths. Works with MinIO locally, AWS S3 in production
- **Audit trail**: Historical features and models archived for reproducibility

### Redis (Fase 0)
- **Fast cache**: forecast predictions cached in-memory
- **API acceleration**: Fase 2 (FastAPI) will serve predictions from Redis (1ms) not Postgres (50ms)
- **Session tracking**: Track user interactions with recommendations

### Docker (Fase 0)
- **Containerization**: All services packaged as containers
- **Reproducibility**: "It works on my machine" → it works on anyone's machine
- **Easy deployment**: Same `docker-compose.yml` for local dev, CI/CD, cloud (Kubernetes)

### Makefile (Fase 0)
- **Simple interface**: `make up`, `make train`, `make predict` abstracts Docker/Python complexity
- **Team consistency**: Everyone uses same commands
- **Documentation**: `make help` lists all targets with descriptions

---

### config.py (Fase 1)
- **Single source of truth** for all pipeline parameters
- **Two profiles**:
  - `DEFAULT_CONFIG`: Free tier, local defaults (8GB RAM, 100K rows)
  - `PRODUCTION_CONFIG`: Paid tier, cloud defaults (1TB RAM, 1B rows, BigQuery)
- **Example parameters**:
  ```python
  train_test_split: 0.8
  feature_lag_days: [1, 7, 14]
  xgboost: n_estimators=100, max_depth=7, learning_rate=0.1
  batch_size: 1000  # Inference batch size
  ```

### features.py (Fase 1)
- **Feature engineering pipeline**: Raw data → 25+ ML features
- **Key features**:
  - Lags: `lag_1_day`, `lag_7_days` (capture weekly seasonality)
  - Rolling: `rolling_mean_3`, `rolling_mean_7` (smooth noise)
  - Temporal: `day_of_week`, `week_of_year` (calendar patterns)
  - Cross: `inventory_ratio`, `traffic_ratio` (causal relationships)
  - Target: `demand_next_7_days` (what we predict)
- **Quality checks**: Drop rows with NaN after full feature index creation

### train.py (Fase 1)
- **Training orchestrator**: 10-step workflow
  1. Load config (DEFAULT or PRODUCTION)
  2. Connect to PostgreSQL
  3. Read transactions, inventory, store_traffic
  4. Create features via features.py
  5. Train/test split
  6. Fit XGBoost model
  7. Evaluate: MAE, RMSE, R²
  8. Log to MLflow
  9. Write predictions to Postgres
  10. Return trained model
- **Called daily by Airflow**: `make train` at 2 AM

### predict.py (Fase 1)
- **Inference pipeline**: Generate next 7 days forecasts
  1. Load latest model from MLflow
  2. For each future date, create features
  3. Batch predict using XGBoost
  4. Format as (product_id, store_id, forecast_date, predicted_demand)
  5. Write to `forecast_predictions` table
  6. Optional: Cache in Redis
- **Called hourly by Airflow**: `make predict` every hour

### metrics.py (Fase 1)
- **Evaluation metrics**:
  - **MAE**: Mean Absolute Error (units)
  - **RMSE**: Root Mean Squared Error (penalizes large errors)
  - **R²**: % of variance explained
  - **MAPE**: % error relative to actual
- **Drift detection**: Alert if accuracy drops >10% vs baseline
- **Called by**: train.py (after training) and weekly evaluation DAG

## Data Flow Example: "Make a Forecast"

**Timeline**: 2 AM Daily

1. **Airflow** triggers `daily_forecast_train` DAG
2. **Makefile** executes: `make train`
3. **train.py**:
   - Reads PostgreSQL: last 90 days transactions, inventory, traffic
   - Calls **features.py**: engineers 25+ features
   - Fits XGBoost on 80% of data
   - Evaluates on 20%: MAE=50 units, RMSE=75, R²=0.92
   - Logs to **MLflow**: hyperparams, metrics, model binary
   - Writes predictions to `forecast_predictions` table in **PostgreSQL**
4. **Metabase** queries `forecast_predictions` table
5. **Dashboard** updates: "Demand forecast for next 7 days"
6. Business users (product, sales, ops) view dashboard every morning

**Timeline**: Every Hour

7. **Airflow** triggers `hourly_forecast_predict` DAG
8. **Makefile** executes: `make predict`
9. **predict.py**:
   - Loads latest model from **MLflow**
   - Creates features for next 7 days
   - Predicts demand for all 500 products × 50 stores
   - Writes to `forecast_predictions` table
   - Optional: Caches in **Redis**
10. **Fase 2** (FastAPI) API reads from Redis, returns predictions in <1ms

## Troubleshooting

### "I clicked a component but nothing happened"
- Ensure JavaScript is enabled in your browser
- Try refreshing the page
- Check browser console (F12) for errors

### "I want to customize the diagram"
- Edit `scripts/generate_interactive_diagram.py`
- Modify the `COMPONENTS` dictionary to add/remove/update components
- Run: `python3 scripts/generate_interactive_diagram.py`
- Regenerated `docs/interactive_architecture.html` automatically

### "How do components actually communicate?"
- Read [EXPLANATION_PHASE_1_ARCHITECTURE.md](./EXPLANATION_PHASE_1_ARCHITECTURE.md) for ASCII diagrams
- Read [EXPLANATION_PHASE_1_HOW_IT_WORKS.md](./EXPLANATION_PHASE_1_HOW_IT_WORKS.md) for detailed data flows

## Next Steps

After understanding the architecture:

1. **Quick Start** (5 min): [GETTING_STARTED.md](../GETTING_STARTED.md)
   - Run `make up && make seed && make train` locally

2. **Deep Dive** (30 min): [EXPLANATION_PHASE_1_MODULES.md](./EXPLANATION_PHASE_1_MODULES.md)
   - Understand each Python module in detail

3. **Full Picture** (1 hour): [docs/README.md](./README.md)
   - Complete documentation index with FAQ

4. **Phase 1.5** (Coming Soon):
   - Pytest test suite (test_features.py, test_train.py)
   - Airflow DAGs (train_demand_forecast.py, predict_demand_forecast.py)

5. **Phase 2** (Coming Soon):
   - FastAPI REST API for predictions
   - KServe model serving in Kubernetes

---

**Questions?** Check the FAQ in [docs/README.md](./README.md) or open an issue on GitHub.
