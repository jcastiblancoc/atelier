# EXPLANATION: Phase 1 — How the Demand Forecast Model Works

## What is Phase 1?

**Phase 1** is the **first real model** that trains on Phase 0's data.

La **Fase 0** levantó la INFRAESTRUCTURA (Airflow, MLflow, Postgres, Metabase, etc.).

La **Fase 1** LLENA esa infraestructura con un MODELO real que **predice demanda diaria**.

```
Fase 0 (Fundaciones)                 Fase 1 (Primer Modelo)
├─ Airflow (orquestador)       ←←←   DAG de entrenamiento
├─ MLflow (registry)           ←←←   Logging de experimentos
├─ Postgres (warehouse)        ←←←   Lectura de datos + escritura de predicciones
├─ Metabase (BI)              ←←←   Dashboard de predicciones
├─ Docker-compose (local)      ←←←   Todo corre en laptop
└─ Makefile (automatización)   ←←←   make seed, make train, make deploy
```

## 📊 FLUJO DE DATOS (End-to-End)

```
FASE 0 (Datos)                      FASE 1 (Modelo)
─────────────────────────────────────────────────────────

1. make seed
   └─ Genera datos sintéticos:
      • 50 SKUs (productos)
      • 1,000 transacciones (últimos 90 días)
      • 1,800 snapshots de inventario
      • 150 registros de tráfico
      
      ↓ Guardados en Postgres (atelier.db)

2. Postgres tiene tablas:
   • products (product_id, category, price)
   • transactions (store_id, product_id, quantity, event_ts)
   • inventory (store_id, product_id, on_hand, snapshot_date)
   • store_traffic (store_id, traffic_7d, sale_date)
   
      ↓ Alimentan al modelo de Fase 1

3. make train (Fase 1)
   
   a) Leer datos de Postgres
      transactions_df = SELECT * FROM transactions
      inventory_df    = SELECT * FROM inventory
      store_traffic_df = SELECT * FROM store_traffic
      
   b) Feature engineering (features.py)
      features = create_features(transactions_df, inventory_df, store_traffic_df)
      
      Resultado: 25+ columnas numéricas que describen la demanda
      • demand_qty (histórico)
      • demand_lag_1d, 7d, 14d (demanda de días anteriores)
      • demand_rolling_avg_3d, 7d (promedios móviles)
      • day_of_week, day_of_month (temporales)
      • inventory_on_hand (stock)
      • store_traffic_avg_7d (tráfico)
      
   c) Preparar para ML (get_training_features)
      X, y = get_training_features(features)
      
      • X = matriz de features (1000 filas × 25 columnas)
      • y = demandas reales (vector de 1000 valores)
      
   d) Entrenar modelo XGBoost (train.py)
      model = XGBoost()
      model.fit(X, y)
      
      El modelo aprende: "dado lags, promedios, día, inventario, tráfico,
                         ¿cuál será la demanda de mañana?"
      
   e) Log en MLflow (tracking)
      mlflow.log_params(config.__dict__)
      mlflow.log_metrics({'mae': 2.3, 'rmse': 3.1, 'r2': 0.92})
      mlflow.sklearn.log_model(model)
      
      Resultado: Modelo versionado en http://localhost:5500 ← Fase 0 lo levanta
      
   f) Predicción para mañana
      X_tomorrow = get_inference_features(features_tomorrow)
      predictions = model.predict(X_tomorrow)
      
      Escribe predicciones a Postgres (tabla forecast_predictions)

4. Metabase (Fase 0)
   Dashboard lee: SELECT * FROM forecast_predictions
   
   Muestra:
   • Histórico vs Predicción (gráfico)
   • MAE, RMSE por tienda
   • Alertas si error > umbral
```

## 🔗 CÓMO SE ACOPLA A FASE 0

### 1. **Datos** (Fase 0 → Fase 1)

**Fase 0 genera:**
- `make seed` crea datos sintéticos en Postgres

**Fase 1 consume:**
- Lee `products`, `transactions`, `inventory`, `store_traffic` de Postgres
- Los transforma en features (25+ columnas numéricas)

**Archivo que conecta:** `pipelines/sql/extract_features.sql`
```sql
-- Extract últimas N transacciones
SELECT event_ts, store_id, product_id, quantity, unit_price
FROM transactions
WHERE event_ts >= CURRENT_DATE - INTERVAL '7 days'
ORDER BY event_ts DESC;
```

### 2. **Orquestación** (Fase 0 → Fase 1)

**Fase 0 levanta:**
- Airflow webserver en http://localhost:8080

**Fase 1 corre:**
- DAG `train_demand_forecast` que ejecuta diariamente:
  ```
  Task 1: extract_features (8:00 AM)
  Task 2: train_model (8:15 AM)
  Task 3: predict_next_day (8:30 AM)
  Task 4: load_to_metabase (8:45 AM)
  ```

**Archivo que conecta:** `pipelines/airflow/dags/train_demand_forecast.py`

### 3. **Model Tracking** (Fase 0 → Fase 1)

**Fase 0 levanta:**
- MLflow en http://localhost:5500 (guardado en MinIO S3)

**Fase 1 registra:**
- Parámetros del modelo
- Métricas (MAE, RMSE, R²)
- Artefactos (modelo pickle)
- Firma de modelo (versioning)

**Resultado:** Modelo reproducible y versionado

### 4. **Visualización** (Fase 0 → Fase 1)

**Fase 0 levanta:**
- Metabase en http://localhost:3000
- Conectado a Postgres

**Fase 1 escribe:**
- Tabla `forecast_predictions` (store_id, product_id, predicted_qty, date)
- Tabla `predictions_audit` (histórico de predicciones)

**Resultado:** Dashboard en Metabase con:
- Histórico vs Predicción
- Accuracy por SKU/tienda
- Alertas de anomalías

## 🏗️ ESTRUCTURA DE ARCHIVOS (Fase 1)

```
atelier/
├── models/demand-forecast/
│   ├── __init__.py              ← Importa config, features, train
│   ├── config.py                ← 🆕 DemandForecastConfig (parámetros)
│   ├── features.py              ← 🆕 create_features, get_training_features
│   ├── train.py                 ← 🆕 Entrenar modelo, MLflow logging
│   ├── predict.py               ← 🆕 Inferencia para nuevos datos
│   └── metrics.py               ← 🆕 MAE, RMSE, R2, etc.
│
├── pipelines/
│   ├── schema.py                ← ✏️  ACTUALIZAR: agregar forecast_predictions
│   ├── sql/
│   │   ├── extract_features.sql ← 🆕 Query de features
│   │   └── load_predictions.sql ← 🆕 Query de escritura
│   └── airflow/dags/
│       ├── train_demand_forecast.py  ← 🆕 DAG de Airflow
│       └── common.py                 ← 🆕 Funciones compartidas
│
├── tests/
│   ├── test_demand_forecast.py  ← 🆕 Unit tests
│   ├── test_features.py         ← 🆕 Tests de features
│   └── fixtures/sample_data.csv ← 🆕 Datos de prueba
│
└── docs/
    └── PHASE_1_IMPLEMENTATION.md ← 🆕 Documentación técnica
```

## 🔄 CÓMO FUNCIONA CADA MÓDULO

### **config.py** (Configuración)

```python
from models.demand_forecast.config import DemandForecastConfig

# Local (track FREE)
config = DemandForecastConfig()
print(config.lookback_days)       # 7
print(config.lag_features)         # [1, 7, 14]
print(config.n_estimators)         # 100

# Producción (track PAID)
from models.demand_forecast.config import PRODUCTION_CONFIG
config_prod = PRODUCTION_CONFIG
```

**¿Cuándo se usa?**
- En `features.py` → para saber qué lags crear
- En `train.py` → para parámetros de XGBoost
- En `predict.py` → para inferencia

**¿Cómo se acopla a Fase 0?**
- Desde el DAG de Airflow: `config = DemandForecastConfig()`
- Desde cualquier script: `from models.demand_forecast.config import DEFAULT_CONFIG`

---

### **features.py** (Feature Engineering)

```python
from models.demand_forecast.features import create_features, get_training_features
from models.demand_forecast.config import DemandForecastConfig

# 1. Cargar datos de Postgres (Fase 0)
transactions = pd.read_sql("SELECT * FROM transactions", conn)
inventory = pd.read_sql("SELECT * FROM inventory", conn)
store_traffic = pd.read_sql("SELECT * FROM store_traffic", conn)

# 2. Transformar en features (Fase 1)
config = DemandForecastConfig()
features = create_features(transactions, inventory, store_traffic, config)

# 3. Preparar para entrenamiento
X, y, feature_cols = get_training_features(features, config)

# 4. Entrenar modelo
model.fit(X, y)
```

**¿Cuándo se usa?**
- En `train.py` → Feature engineering antes de entrenar
- En `predict.py` → Preparar features para inferencia

**¿Cómo se acopla a Fase 0?**
- Lee tablas de Postgres levantadas en Fase 0 (`make seed`)
- Output: DataFrame con 25+ columnas numéricas

---

## ✅ VALIDACIÓN

Cada step debe pasar antes de seguir:

```bash
# 1. Tests de config y features
make test

# 2. Levantar Fase 0
make up

# 3. Cargar datos
make seed

# 4. Entrenar modelo (Fase 1)
# (esto lo haremos en train.py)
python -m models.demand_forecast.train

# 5. Verificar en MLflow
# http://localhost:5500 ← debe mostrar experimento

# 6. Verificar predicciones en Postgres
psql atelier -c "SELECT * FROM forecast_predictions LIMIT 10;"

# 7. Verificar en Metabase
# http://localhost:3000 ← dashboard con gráficos
```

## 🚀 PRÓXIMO PASO

Ahora vamos a crear `train.py` que:
1. Lee datos de Postgres
2. Crea features
3. Entrena XGBoost
4. Log en MLflow
5. Escribe predicciones en Postgres

¿Procedemos?
