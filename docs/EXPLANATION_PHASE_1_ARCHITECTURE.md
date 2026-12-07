# EXPLANATION: Phase 1 Architecture Diagram

## Visual Architecture: How Phase 0 and Phase 1 Connect

```
╔════════════════════════════════════════════════════════════════════════╗
║                     ATELIER MLOPS PLATFORM                             ║
║            Phase 0 (Infrastructure) ←→ Phase 1 (Model)                 ║
╚════════════════════════════════════════════════════════════════════════╝


PHASE 0: INFRASTRUCTURE (docker-compose)
═══════════════════════════════════════════════════════════════════════════

   docker-compose up
        │
        ├─→ Postgres                 (port 5432)
        │   └─ Tables: products, transactions, inventory, store_traffic
        │       + forecast_predictions (created by Phase 1)
        │
        ├─→ MLflow                   (port 5500)
        │   └─ Experiment tracking: params, metrics, model artifacts
        │
        ├─→ Airflow                  (port 8080)
        │   └─ DAG orchestration (not yet implemented)
        │
        ├─→ Metabase                 (port 3000)
        │   └─ BI dashboards (queries forecast_predictions table)
        │
        ├─→ MinIO                    (port 9001)
        │   └─ S3-compatible storage for large artifacts
        │
        └─→ Redis                    (port 6379)
            └─ Cache and online features


make seed
  ├─ scripts/generate_data.py
  │  └─ Creates ~11,500 synthetic records
  │     • 50 products
  │     • 5 stores
  │     • 90 days of transactions/inventory/traffic
  │
  └─→ Loads into Postgres
      └─ Ready for Phase 1


═══════════════════════════════════════════════════════════════════════════

PHASE 1: DEMAND FORECAST MODEL
═══════════════════════════════════════════════════════════════════════════

                            make train
                                │
                   ┌────────────┴────────────┐
                   │                         │
            python -m models.demand_forecast.train
                   │
                   └───→ [train.py]
                         │
        ╔════════════════════════════════════════╗
        ║  Step 1: Connect to Phase 0 (Postgres) ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ SELECT * FROM transactions      (1,000 rows)
                   ├─→ SELECT * FROM inventory        (1,800 rows)
                   └─→ SELECT * FROM store_traffic     (150 rows)
                   │
        ╔════════════════════════════════════════╗
        ║  Step 2: Feature Engineering           ║
        ║  (features.py)                         ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ create_features()
                   │   ├─ Aggregate daily demand per store/product
                   │   ├─ Create lags [1, 7, 14 days]
                   │   ├─ Create rolling averages [3, 7 days]
                   │   ├─ Extract temporal features (day_of_week, etc)
                   │   ├─ Add inventory levels
                   │   └─ Add store traffic
                   │       → Output: 1,000 rows × 25 columns
                   │
                   ├─→ get_training_features()
                   │   ├─ Separate X (features) from y (target)
                   │   └─ Remove NaN values
                   │       → Output: X (1,000 × 25), y (1,000)
                   │
        ╔════════════════════════════════════════╗
        ║  Step 3: Train XGBoost (config.py)     ║
        ║  Hyperparameters:                      ║
        ║  - n_estimators: 100                   ║
        ║  - max_depth: 6                        ║
        ║  - learning_rate: 0.1                  ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ model = XGBRegressor(config params)
                   ├─→ model.fit(X, y)
                   │   └─ Split: 80% train, 20% validation
                   │
                   ├─→ y_pred = model.predict(X)
                   │
        ╔════════════════════════════════════════╗
        ║  Step 4: Evaluate Metrics              ║
        ║  (metrics.py)                          ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ MAE  = 2.3 units
                   ├─→ RMSE = 3.1 units
                   ├─→ MAPE = 15.2%
                   └─→ R²   = 0.92 (explains 92% of variance)
                   │
        ╔════════════════════════════════════════╗
        ║  Step 5: Log to Phase 0 (MLflow)       ║
        ║  http://localhost:5500                 ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ mlflow.set_experiment("demand-forecast")
                   ├─→ mlflow.log_params({
                   │     'n_estimators': 100,
                   │     'lookback_days': 7,
                   │     ...
                   │   })
                   ├─→ mlflow.log_metrics({
                   │     'mae': 2.3,
                   │     'rmse': 3.1,
                   │     'r2': 0.92,
                   │     ...
                   │   })
                   └─→ mlflow.sklearn.log_model(model, "xgboost-demand")
                   │
        ╔════════════════════════════════════════╗
        ║  Step 6: Save Model                    ║
        ║  Disk + Postgres                       ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ Disk: models/demand-forecast/artifacts/xgboost_demand_*.pkl
                   ├─→ Postgres: forecast_predictions table
                   │   (predictions from training data)
                   │
                   └─→ ✅ TRAINING COMPLETE


═══════════════════════════════════════════════════════════════════════════

                            make predict
                                │
                   ┌────────────┴────────────┐
                   │                         │
            python -m models.demand_forecast.predict
                   │
                   └───→ [predict.py]
                         │
        ╔════════════════════════════════════════╗
        ║  Step 1: Load Trained Model            ║
        ║  (from disk or MLflow)                 ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ model = load_model_from_disk(
                   │     "models/demand-forecast/artifacts/xgboost_demand_*.pkl"
                   │   )
                   │
        ╔════════════════════════════════════════╗
        ║  Step 2: Fetch Recent Data             ║
        ║  (Phase 0: Postgres)                   ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ SELECT * FROM transactions WHERE DATE >= yesterday-30
                   ├─→ SELECT * FROM inventory WHERE snapshot_date >= yesterday-30
                   └─→ SELECT * FROM store_traffic WHERE sale_date >= yesterday-30
                   │
        ╔════════════════════════════════════════╗
        ║  Step 3: Create Inference Features     ║
        ║  (features.py)                         ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ features = create_features(recent_data, config)
                   ├─→ X = get_inference_features(features, config)
                   │   (Note: No y, we don't know future demand!)
                   │
        ╔════════════════════════════════════════╗
        ║  Step 4: Predict                       ║
        ║ predictions = model.predict(X)         ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ predictions = [5, 3, 8, 2, ...] 
                   │   (demand for each store/product tomorrow)
                   │
        ╔════════════════════════════════════════╗
        ║  Step 5: Save Predictions              ║
        ║  (Phase 0: Postgres)                   ║
        ╚════════════════════════════════════════╝
                   │
                   ├─→ INSERT INTO forecast_predictions
                   │   (prediction_date, store_id, product_id, predicted_qty, ...)
                   │
                   └─→ ✅ PREDICTIONS SAVED


═══════════════════════════════════════════════════════════════════════════

RESULTS: Available in Phase 0 Services
═════════════════════════════════════════════════════════════════════════

   MLflow (http://localhost:5500)
   ├─ Experiment: "demand-forecast"
   ├─ Run with:
   │  ├─ Params: lookback_days=7, n_estimators=100, learning_rate=0.1, ...
   │  ├─ Metrics: mae=2.3, rmse=3.1, r2=0.92, ...
   │  └─ Model: xgboost-demand (pickle artifact)
   │
   Postgres (make db)
   ├─ Table: forecast_predictions
   │  ├─ prediction_date: 2024-01-21
   │  ├─ store_id: "store_001"
   │  ├─ product_id: "SKU-0001"
   │  ├─ predicted_qty: 5.2
   │  ├─ model_version: "xgboost-demand-v1"
   │  └─ created_at: 2024-01-20 10:30:00
   │
   Metabase (http://localhost:3000)
   ├─ Dashboard: "Demand Forecast"
   │  ├─ Chart 1: Historical vs Predicted Demand (time series)
   │  ├─ Chart 2: MAE by Store (bar chart)
   │  ├─ Chart 3: Prediction Accuracy (gauge)
   │  └─ Table: Top 10 SKUs with Highest Error


═════════════════════════════════════════════════════════════════════════════

THE DECOUPLING PATTERN (Why This Design is Powerful)
═════════════════════════════════════════════════════════════════════════════

   Phase 0 provides the INTERFACE (Postgres, MLflow, Metabase)
   Phase 1 implements the LOGIC (feature engineering, training, prediction)

   Change Algorithm (XGBoost → LightGBM)?
   └─ Only change train.py, predict.py stays the same

   Change Data Source (Postgres → BigQuery)?
   └─ Only change connection in train.py, features.py stays the same

   Change Hyperparameters?
   └─ Only change config.py, train.py stays the same

   Scale to Production?
   └─ Swap Phase 0 infrastructure:
      • Postgres → Cloud SQL / RDS / BigQuery
      • MLflow → Databricks / SageMaker
      • Metabase → Looker / Tableau
      • Same Phase 1 code!


═════════════════════════════════════════════════════════════════════════════

SUMMARY: What Gets Saved Where
═════════════════════════════════════════════════════════════════════════════

   train.py Output:
   ├─ Disk:    models/demand-forecast/artifacts/xgboost_demand_*.pkl
   ├─ MLflow:  Experiment "demand-forecast" with run metadata
   │           └─ Params, metrics, model artifact
   │
   └─ Postgres: forecast_predictions table
              └─ Predictions from training (1,000 rows)


   predict.py Output:
   └─ Postgres: forecast_predictions table
              └─ Tomorrow's forecast (250 rows = 50 products × 5 stores)


   Metabase can query:
   └─ Postgres: forecast_predictions
              └─ Visualize as charts, tables, dashboards


═════════════════════════════════════════════════════════════════════════════
```

## File Structure

```
atelier/
├── models/demand-forecast/
│   ├── __init__.py
│   ├── config.py              ← Parametrización centralizada
│   ├── features.py            ← Feature engineering
│   ├── train.py               ← Entrenamiento
│   ├── predict.py             ← Predicción
│   ├── metrics.py             ← Evaluación
│   └── artifacts/             ← Modelos guardados (creado por train.py)
│       └── xgboost_demand_*.pkl
│
├── docs/
│   ├── EXPLANATION_PHASE_0_FOUNDATION.md      ← Qué es Fase 0
│   ├── EXPLANATION_PHASE_1_MODULES.md         ← Detalles de módulos
│   ├── EXPLANATION_PHASE_1_HOW_IT_WORKS.md    ← Acoplamiento
│   └── EXPLANATION_PHASE_1_END_TO_END.md      ← Flujo completo
│
├── Makefile
│   ├── make up                ← Levanta Fase 0
│   ├── make seed              ← Carga datos
│   ├── make train             ← Entrena modelo (Fase 1)
│   ├── make predict           ← Hace predicciones (Fase 1)
│   └── make down              ← Detiene todo
│
└── requirements.txt
    ├── scikit-learn
    ├── xgboost
    └── mlflow
```

---

## Quick Reference: What Each File Does

| File | Purpose | Input | Output |
|------|---------|-------|--------|
| **config.py** | Store parameters | — | Config object (DEFAULT_CONFIG, PRODUCTION_CONFIG) |
| **features.py** | Transform data to features | Transactions, inventory, traffic from Postgres | X, y matrices (25+ columns) |
| **train.py** | Train XGBoost | X, y from features.py | Model (disk), metrics (MLflow), predictions (Postgres) |
| **predict.py** | Make predictions | Trained model, recent data | Forecasts (Postgres forecast_predictions table) |
| **metrics.py** | Calculate metrics | y_true, y_pred | MAE, RMSE, MAPE, R² |

---

**Next:** Follow EXPLANATION_PHASE_1_END_TO_END.md for step-by-step execution.
