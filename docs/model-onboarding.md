# Onboarding de un modelo nuevo (self-service)

Este documento define el **paved road**: el camino que sigue un científico de datos para llevar un modelo a
producción en Atelier **sin tocar infraestructura**. Es el criterio de éxito de ADR-0001.

## El contrato: `model.yaml`

Cada modelo vive en `models/<nombre>/` y declara un único contrato. Ejemplo real
(`models/recommendations/model.yaml`):

```yaml
name: recommendations
owner: team-personalization            # quién responde si se rompe
type: realtime                         # realtime | batch
description: "Top-N recomendaciones de producto para el PDP"

features:                              # feature views de Feast que consume
  - user_activity_7d
  - product_popularity_7d
  - user_category_affinity

training:
  schedule: "0 3 * * *"                # cron (Airflow)
  entrypoint: train.py:main
  dataset_sql: _sql/recommendations_training.sql
  metric: recall_at_10                 # métrica de promoción
  threshold: 0.35                      # mínimo para promover a Staging

serving:
  entrypoint: predict.py:Recommender
  resources: { cpu: "500m", memory: "1Gi" }
  autoscale: { min: 2, max: 10, target_cpu: 70 }
  slo: { p99_latency_ms: 150, error_rate: 0.01 }

monitoring:
  drift_features: [user_activity_7d, product_popularity_7d]
  drift_method: psi                    # psi | ks
  drift_threshold: 0.2

compliance:
  processes_pan: false                 # DEBE ser false (ADR-0007)
  data_classification: internal
```

## El flujo (5 pasos)

```
1. Crear models/<nombre>/ con: model.yaml, train.py, predict.py, _sql/*.sql
2. Definir feature views en models/_features/ (si usa features nuevas)
3. Abrir un PR
      → CI valida: schema del model.yaml, equivalencia SQL, escaneo anti-PAN,
        tests, build de imagen, gate de observabilidad
4. Merge → Airflow registra el DAG train_<nombre> automáticamente
      → primer entrenamiento → registro en MLflow → promoción a Staging
5. Aprobar el gate de promoción (ligado a un CR) → Production
      → el chart atelier-model se despliega con los valores del model.yaml
```

El ingeniero de datos **no escribe** Dockerfiles, charts de Helm, DAGs ni Terraform. La plataforma genera el
DAG a partir del `model.yaml`, construye la imagen con un *buildpack* común y despliega con el chart genérico
parametrizado por el contrato.

## Qué valida la plataforma por ti (gates automáticos)

| Gate | Qué comprueba | Dónde |
|---|---|---|
| Schema | `model.yaml` cumple el JSON Schema | CI |
| SQL portable | la consulta transpila y da igual resultado en DuckDB y BigQuery | CI |
| Anti-PAN | ningún feature contiene números de tarjeta (regex + Luhn) | CI |
| Calidad de datos | no hay nulos/tipos inesperados en el dataset de entrenamiento | DAG |
| Observabilidad | el modelo emite métricas RED + tiene monitor de drift | admisión |
| Umbral de métrica | el modelo supera `threshold` y al champion actual | DAG |
| Cumplimiento | `processes_pan: false` y clasificación declarada | CI |

## Ejemplo mínimo de `train.py`

```python
from models._common import get_warehouse, get_registry, get_feature_store

def main(cfg):
    sql = open(cfg.dataset_sql).read()
    df = get_warehouse().query(sql)                 # free: DuckDB / paid: BigQuery
    features = get_feature_store().get_historical_features(df, cfg.features)
    model = train(features)                         # tu lógica de modelado
    metrics = evaluate(model, features)
    get_registry().log_model(model, cfg.name, metrics, dataset_hash(df))
```

Nota cómo `train.py` **no sabe** en qué nube corre. Esa es toda la idea (ADR-0002).
