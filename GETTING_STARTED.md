# GETTING STARTED — Fase 1

## 5-Minute Quick Start

```bash
# 1. Start infrastructure
make up              # 1 min (Postgres, MLflow, Metabase, Airflow)

# 2. Load test data
make seed            # 30 sec (~11,500 synthetic retail records)

# 3. Train model
make train           # 2 min (XGBoost training + MLflow logging)

# 4. Make predictions
make predict         # 30 sec (Tomorrow's forecast)

# 5. View results
# MLflow:   http://localhost:5500
# Metabase: http://localhost:3000
# Postgres: make db
```

**Total time:** ~5 minutes from cold start to trained model + predictions.

---

## What Just Happened?

1. **Fase 0 (Infrastructure)** running:
   - Postgres: Stores data (products, transactions, inventory, store_traffic)
   - MLflow: Tracks experiments (params, metrics, models)
   - Metabase: BI dashboards (visualize predictions)
   - Airflow: Job orchestration (not yet configured)

2. **Fase 1 (Model) trained:**
   - Read from Postgres
   - Transform data with features.py (25+ numeric columns)
   - Train XGBoost (100 trees, max_depth=6)
   - Log metrics to MLflow (MAE, RMSE, R²)
   - Save predictions to Postgres

3. **Predictions made:**
   - Load trained model
   - Predict tomorrow's demand (250 forecasts = 50 products × 5 stores)
   - Save to Postgres for Metabase dashboard

---

## Next: Understand the Architecture

### Quick (15 minutes)
1. Read [QUICK_REFERENCE.md](../QUICK_REFERENCE.md) (5 min)
2. Read [EXPLANATION_PHASE_1_ARCHITECTURE.md](EXPLANATION_PHASE_1_ARCHITECTURE.md) (10 min)

### Thorough (1 hour)
Follow the reading guide in [docs/README.md](README.md)

---

## Key Files

```
models/demand-forecast/
├── config.py           ← Parametrization (DEFAULT_CONFIG, PRODUCTION_CONFIG)
├── features.py         ← Feature engineering (lags, rolling avg, temporal)
├── train.py            ← Training pipeline + MLflow logging
├── predict.py          ← Inference + result storage
└── metrics.py          ← Evaluation (MAE, RMSE, MAPE, R²)
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Can't connect to Postgres | Ensure `make up && make seed` completed |
| "Model not found" error | Run `make train` first |
| MLflow shows no experiments | Refresh browser, check http://localhost:5500 |
| No predictions in Postgres | Check logs: `make logs` |

---

## Commands Cheat Sheet

```bash
make up           # Start Phase 0 (infrastructure)
make seed         # Load synthetic data
make train        # Train model (Fase 1)
make predict      # Make predictions (Fase 1)
make logs         # View docker logs
make db           # Connect to Postgres
make down         # Stop everything
make test         # Run schema tests
make clean        # Remove all data (⚠️ destructive)
```

---

## See Your Results

**MLflow (Model Registry)**
```
http://localhost:5500
  → Experiment "demand-forecast"
  → Run with params, metrics, model artifact
```

**Postgres (Predictions)**
```bash
make db
SELECT * FROM forecast_predictions LIMIT 5;
```

**Metabase (Dashboards)**
```
http://localhost:3000
  → Query forecast_predictions table
  → Create visualizations
```

---

## Ready to Understand the Code?

Read in this order:

1. **[QUICK_REFERENCE.md](../QUICK_REFERENCE.md)** (5 min)
   - What is each file? What does it do?

2. **[EXPLANATION_PHASE_1_ARCHITECTURE.md](EXPLANATION_PHASE_1_ARCHITECTURE.md)** (10 min)
   - Visual diagrams of data flow

3. **[EXPLANATION_PHASE_1_MODULES.md](EXPLANATION_PHASE_1_MODULES.md)** (15 min)
   - Code examples for each module

4. **[EXPLANATION_PHASE_1_END_TO_END.md](EXPLANATION_PHASE_1_END_TO_END.md)** (10 min)
   - Complete workflow with all steps

---

## Key Concepts

**Desoupled Design:**
- Phase 0 provides interface (Postgres, MLflow, Metabase)
- Phase 1 provides implementation (config, features, train, predict)
- Benefit: Swap implementations without changing interface

**Configuration Pattern:**
- All parameters in `config.py`
- Change one file → entire pipeline updates
- DEFAULT_CONFIG for local, PRODUCTION_CONFIG for cloud

**Feature Engineering:**
- Lags capture weekly patterns
- Rolling averages smooth noise
- Temporal features capture seasonality
- Inventory & traffic provide context

**Metrics:**
- **MAE:** Average error (lower is better)
- **RMSE:** Penalizes large errors (lower is better)
- **MAPE:** Percentage error (10-20% is good)
- **R²:** Variance explained (0.92 = explains 92%)

---

**Next Step:** `make up && make seed && make train` 🚀
