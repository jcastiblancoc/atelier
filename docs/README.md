# ATELIER DOCUMENTATION INDEX

Welcome! This directory contains comprehensive explanations of the Atelier MLOps platform.

## 🎯 Start Here: Documentation Map

### **For Quick Visual Understanding** 🆕

0. **[INTERACTIVE_DIAGRAM_GUIDE.md](INTERACTIVE_DIAGRAM_GUIDE.md)**
   - **What:** Click-to-explore visual architecture (HTML + CSS + JavaScript)
   - **Who should read:** Visual learners, architects, non-technical stakeholders
   - **Time:** 5 minutes
   - **Key takeaway:** See all components (Fase 0 services + Fase 1 modules), click to learn what/why/how
   - **Access:** Open `interactive_architecture.html` in any browser (no dependencies)

### **For Understanding Architecture**

1. **[EXPLANATION_PHASE_0_FOUNDATION.md](EXPLANATION_PHASE_0_FOUNDATION.md)**
   - **What:** Infrastructure layer (Docker services)
   - **Who should read:** Everyone — start here
   - **Time:** 5 minutes
   - **Key takeaway:** Phase 0 provides Postgres, MLflow, Airflow, Metabase locally

2. **[EXPLANATION_PHASE_1_ARCHITECTURE.md](EXPLANATION_PHASE_1_ARCHITECTURE.md)**
   - **What:** Visual diagrams of how Phase 0 and Phase 1 connect
   - **Who should read:** Visual learners
   - **Time:** 10 minutes
   - **Key takeaway:** ASCII diagrams showing data flow end-to-end

### **For Understanding the Model**

3. **[EXPLANATION_PHASE_1_MODULES.md](EXPLANATION_PHASE_1_MODULES.md)**
   - **What:** Deep dive into each Python module
   - **Who should read:** Python developers
   - **Time:** 15 minutes
   - **Key takeaway:** How config.py, features.py, train.py, predict.py fit together

4. **[EXPLANATION_PHASE_1_HOW_IT_WORKS.md](EXPLANATION_PHASE_1_HOW_IT_WORKS.md)**
   - **What:** Why Phase 1 couples perfectly to Phase 0
   - **Who should read:** Everyone — explains the "why"
   - **Time:** 10 minutes
   - **Key takeaway:** Data flows from Phase 0 → Phase 1 → back to Phase 0

### **For Running the Code**

5. **[EXPLANATION_PHASE_1_END_TO_END.md](EXPLANATION_PHASE_1_END_TO_END.md)**
   - **What:** Step-by-step workflow from training to predictions
   - **Who should read:** When you're ready to run `make train`
   - **Time:** 10 minutes (reading), 5 minutes (execution)
   - **Key takeaway:** Exact commands and what happens at each step

---

## 📚 Reading Order by Role

### **I want to understand the whole platform (5 min visual + 15 min deep dive)**
1. **Start:** Open `interactive_architecture.html` → Click components to understand what/why/how
2. Then: EXPLANATION_PHASE_0_FOUNDATION.md
3. Then: EXPLANATION_PHASE_1_ARCHITECTURE.md
4. Then: EXPLANATION_PHASE_1_HOW_IT_WORKS.md
5. **Deep Dive:** EXPLANATION_PHASE_1_MODULES.md

### **I want to understand the code**
1. Start with EXPLANATION_PHASE_1_MODULES.md
2. Then review the actual files:
   - `models/demand-forecast/config.py`
   - `models/demand-forecast/features.py`
   - `models/demand-forecast/train.py`
   - `models/demand-forecast/predict.py`
3. Run EXPLANATION_PHASE_1_END_TO_END.md to execute

### **I want to run the platform now**
1. Quick read: EXPLANATION_PHASE_0_FOUNDATION.md (5 min)
2. Jump to EXPLANATION_PHASE_1_END_TO_END.md
3. Run: `make up && make seed && make train`

### **I want to modify the model**
1. Read EXPLANATION_PHASE_1_MODULES.md
2. Edit `models/demand-forecast/config.py` (parameters)
3. Edit `models/demand-forecast/features.py` (features)
4. Edit `models/demand-forecast/train.py` (training logic)
5. Run `make train` to test

---

## 🔑 Key Concepts

### Phase 0 (Infrastructure)
- Runs in Docker
- Provides: Postgres, MLflow, Airflow, Metabase, MinIO, Redis
- Purpose: Foundation for all other phases
- Activation: `make up`

### Phase 1 (Model)
- Pure Python code
- Consists of: config, features, train, predict
- Purpose: Demand forecast XGBoost model
- Activation: `make train` and `make predict`

### Decoupled Design
- Phase 1 doesn't hardcode Phase 0 details
- Same code works locally (Docker) or cloud (K8s + BigQuery)
- Change config → entire pipeline updates
- Change algorithm (XGBoost → LightGBM) → only train.py changes

---

## 📊 Data Flow

```
Phase 0: Infrastructure
   └─ Postgres: products, transactions, inventory, store_traffic
      └─ [make seed loads synthetic data]

Phase 1: Model
   ├─ config.py: Parametrization
   ├─ features.py: Transform → 25+ numeric features
   ├─ train.py: XGBoost training + MLflow logging
   └─ predict.py: Tomorrow's forecast

Results back to Phase 0
   ├─ Postgres: forecast_predictions table
   ├─ MLflow: http://localhost:5500
   └─ Metabase: http://localhost:3000
```

---

## 🚀 Quick Start

```bash
# 1. Start Phase 0 infrastructure
make up              # ~1 minute

# 2. Load synthetic data
make seed            # ~30 seconds

# 3. Train Phase 1 model
make train           # ~2 minutes

# 4. Make predictions
make predict         # ~30 seconds

# 5. View results
# MLflow:   http://localhost:5500
# Metabase: http://localhost:3000
# Postgres: make db
```

**Total time:** ~5 minutes from cold start to trained model + predictions.

---

## 📖 Document Reference

### EXPLANATION_PHASE_0_FOUNDATION.md
- What is Phase 0?
- What components does it include?
- What data does it provide?
- Key files in Phase 0
- Commands: `make up`, `make seed`, `make down`

### EXPLANATION_PHASE_1_ARCHITECTURE.md
- Visual ASCII diagrams
- How train.py connects to Postgres
- How predict.py uses trained model
- Results stored in MLflow + Postgres + Metabase
- Decoupling pattern explained

### EXPLANATION_PHASE_1_MODULES.md
- **config.py:** DEFAULT_CONFIG vs PRODUCTION_CONFIG
- **features.py:** create_features(), get_training_features(), get_inference_features()
- **train.py:** Full training pipeline with MLflow logging
- **predict.py:** Load model, predict tomorrow, save results
- **metrics.py:** MAE, RMSE, MAPE, R²

### EXPLANATION_PHASE_1_HOW_IT_WORKS.md
- Why does Phase 1 need Phase 0?
- Data flow from Postgres → features → training → results
- Each module's purpose and how they couple
- Example usage

### EXPLANATION_PHASE_1_END_TO_END.md
- Complete workflow with all commands
- What happens at each step
- Real-world example (5 minutes execution)
- Troubleshooting guide
- File descriptions with code examples

---

## 🎓 Learning Outcomes

After reading these docs, you'll understand:

✅ What Phase 0 is and why it matters  
✅ How Phase 1 reads from Phase 0 (Postgres) and writes back (MLflow, predictions)  
✅ What each Python module does (config, features, train, predict)  
✅ How feature engineering transforms raw data to ML-ready format  
✅ How XGBoost is trained and evaluated  
✅ How MLflow tracks experiments and models  
✅ How predictions flow back to Postgres for dashboards  
✅ Why the decoupled design allows easy scaling  
✅ How to run the entire pipeline end-to-end  

---

## 🔗 External Resources

- **XGBoost Docs:** https://xgboost.readthedocs.io/
- **MLflow Docs:** https://mlflow.org/docs/latest/
- **scikit-learn Metrics:** https://scikit-learn.org/stable/modules/model_evaluation.html
- **Pandas Docs:** https://pandas.pydata.org/docs/
- **psycopg2 (PostgreSQL Driver):** https://www.psycopg.org/

---

## ❓ FAQ

### Q: Where does the data come from?
A: Phase 0 runs `scripts/generate_data.py` via `make seed`, which creates ~11,500 synthetic retail records (transactions, inventory, store traffic).

### Q: Can I use my own data?
A: Yes! Just load it into the Postgres tables (products, transactions, inventory, store_traffic), then run `make train`.

### Q: Can I change the model?
A: Yes! Replace XGBoost with LightGBM/Random Forest by editing `train.py`. Modify features by editing `features.py`. Adjust hyperparameters in `config.py`.

### Q: Can I deploy to production?
A: This is Phase 1 (local/free). Phase 2 adds Kubernetes. Phase 5 swaps Docker → K8s, Postgres → BigQuery, etc.

### Q: What if training fails?
A: Check EXPLANATION_PHASE_1_END_TO_END.md → Troubleshooting section.

### Q: How is this design "decoupled"?
A: Phase 1 code never hardcodes Phase 0 details. It reads from Postgres, MLflow, and writes results back. Swap Postgres↔BigQuery without changing Phase 1 code.

---

## 📞 Support

If you get stuck:

1. Check EXPLANATION_PHASE_1_END_TO_END.md → Troubleshooting
2. Review the actual code in `models/demand-forecast/`
3. Check Postgres: `make db` → `SELECT * FROM forecast_predictions;`
4. Check MLflow: http://localhost:5500
5. Check logs: `make logs`

---

**Last Updated:** January 2024  
**Phase:** Fase 1 — Demand Forecast Model  
**Status:** ✅ Complete and documented
