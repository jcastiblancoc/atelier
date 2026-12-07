# EXPLANATION: Phase 0 — The Foundation

## What is Phase 0?

**Phase 0** is the **infrastructure layer** that runs everything locally on your laptop using `docker-compose`.

Think of it as: **"I need a complete MLOps platform in Docker before I can even train my first model."**

## What Does Phase 0 Do?

When you run `make up`, it launches 8 Docker containers:

```
make up
  └─ Starts docker-compose with:
     ├─ Postgres     (database: stores transactions, inventory, traffic)
     ├─ MLflow       (experiment tracking: logs model params/metrics)
     ├─ Airflow      (orchestration: schedules training jobs)
     ├─ Metabase     (BI: dashboards and visualization)
     ├─ MinIO        (S3-compatible storage: model artifacts)
     ├─ Redis        (cache/online features: Feast integration)
     └─ Plus 2 supporting services
```

All 8 services talk to each other and are configured to work together.

## What Data Does Phase 0 Provide?

When you run `make seed`, it generates **synthetic retail data**:

```
make seed
  └─ Calls: scripts/generate_data.py
     └─ Populates Postgres with:
        ├─ products:      50 SKUs (product_id, category, price)
        ├─ transactions:  1,000 sales records (last 90 days)
        ├─ inventory:     1,800 snapshots (5 stores × 50 SKUs × 7 days)
        └─ store_traffic: 150 records (foot traffic by day/store)
```

This data is **completely synthetic** but **realistic**:
- Transactions span 90 days with realistic timestamps
- Multiple stores (5) and products (50)
- Inventory snapshots every day
- Store traffic varies by day

## Why Phase 0 Matters

Phase 0 is **not** about the model. It's about:

1. **Local Development**: No cloud costs, no networking issues. Everything runs on `localhost`.
2. **Reproducibility**: Same `docker-compose.yml` → same environment every time.
3. **Learning**: See how a real MLOps platform works before scaling to cloud.
4. **Portability**: Later (Phase 5), replace Docker with K8s, Postgres with BigQuery, etc. **Code stays the same.**

## Key Files in Phase 0

```
atelier/
├── platform/local/
│   ├── docker-compose.yml      ← Defines all 8 services
│   └── .env.example            ← Configuration (users, ports, etc)
├── Makefile                    ← Automation: make up, make seed, etc
├── scripts/generate_data.py    ← Creates synthetic data
├── requirements.txt            ← Python dependencies
└── tests/test_schema.py        ← Validates schema (5 tests pass ✅)
```

## How Phase 0 Ends

When Phase 0 is complete:

✅ All 8 Docker services are running and healthy  
✅ Postgres has ~11,500 synthetic records  
✅ All tables have correct schema (validated by tests)  
✅ Code is in git on GitHub  
✅ Ready for Phase 1

## Next: Phase 1

Phase 1 builds **on top** of Phase 0:

```
Phase 0 (Infrastructure)      Phase 1 (Model)
├─ Postgres (data)       ←←←  ├─ Read transactions/inventory
├─ MLflow (registry)     ←←←  ├─ Train XGBoost model
├─ Airflow (scheduler)   ←←←  ├─ Log metrics in MLflow
└─ Metabase (BI)         ←←←  └─ Write predictions to Postgres
```

**Phase 1 doesn't replace Phase 0. It uses it.**

---

## Commands You Need to Know

```bash
# Start Phase 0
make up              # Launches all 8 services
make seed            # Populates with synthetic data

# Stop Phase 0
make down            # Stops and cleans up

# See logs
make logs            # Tail docker-compose logs

# Access services
# Postgres:  localhost:5432  (username: atelier, password: atelier)
# Airflow:   http://localhost:8080  (admin/admin)
# MLflow:    http://localhost:5500
# Metabase:  http://localhost:3000
# MinIO:     http://localhost:9001  (atelier/atelier123)
```

## Summary

| Aspect | Phase 0 |
|--------|---------|
| **Purpose** | Infrastructure foundation |
| **Components** | 8 Docker services |
| **Data** | ~11,500 synthetic records |
| **Cost** | $0 (runs locally) |
| **Time** | ~1 min to start, ~5 min to fully healthy |
| **Next phase** | Needs this to exist |

Phase 0 is **done** ✅

---

👉 **Next:** Read `EXPLANATION_PHASE_1_HOW_IT_WORKS.md` to understand how Phase 1 builds on this.
