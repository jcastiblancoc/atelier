# ADR-0005: Feature Store con Feast (online + offline)

- Estado: Aceptado
- Fecha: 2026-11-20
- Decisores: Platform Engineering, Data Science

## Contexto

Las recomendaciones en tiempo real necesitan features con latencia de milisegundos (store online), mientras
que el entrenamiento necesita features *point-in-time correct* sobre histórico (store offline). Sin un
feature store compartido aparece el *training/serving skew*: el modelo entrena con unas features y sirve con
otras.

## Decisión

Usamos **Feast** como feature store, que soporta ambos tracks sin cambiar las definiciones:
- Offline: DuckDB/Postgres (free) → BigQuery (paid).
- Online: Redis (free) → Bigtable/Redis gestionado (paid).

Las *feature views* se definen una vez en `models/_features/`. El entrenamiento usa
`get_historical_features` (point-in-time) y el serving usa `get_online_features`.

## Consecuencias

- **+** Elimina el skew train/serve por diseño.
- **+** Portable free↔paid cambiando solo la config de Feast.
- **+** Materialización de features orquestada por Airflow (DAG `materialize_features`).
- **−** Añade un componente operable más (Redis online store).
- **−** Requiere disciplina de *point-in-time joins* para evitar fuga de datos (data leakage).
