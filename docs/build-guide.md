# Guía de construcción paso a paso de Atelier

> Este documento es el **plan de obra**. Te dice en qué orden construir Atelier, **por qué** en ese orden,
> qué hacer en cada paso y **cómo saber que quedó bien** antes de avanzar. Está pensado para construirlo tú
> mismo entendiendo cada pieza (ver [ADR-0001](adr/0001-platform-not-model.md) y el modo de trabajo acordado:
> *tú construyes y explicas, la plataforma no se genera sola*).

## Cómo usar esta guía

- El proyecto está partido en **módulos** (M0 … M14). Cada módulo **termina una feature que funciona**: al
  cerrar un módulo tienes algo que corre y puedes demostrar, no un trozo suelto.
- **No saltes módulos.** Cada uno asume que el anterior quedó verde. El orden está pensado para que aprendas
  de lo simple a lo complejo (datos → modelo → orquestación → Kubernetes → nube).
- Cada módulo tiene SIEMPRE estas secciones:
  - **🎯 Objetivo** — qué tendrás al terminar.
  - **🧠 Por qué ahora** — por qué este módulo va en este punto y no antes/después.
  - **🪜 Pasos** — qué hacer, en orden.
  - **✅ Checkpoint (Definition of Done)** — cómo compruebas que quedó bien. Si no pasa, no avanzas.
  - **🎓 Qué aprendiste** — los conceptos que acabas de practicar.
  - **➡️ Qué sigue y por qué** — el puente al siguiente módulo.
- **Regla de oro del aprendizaje:** antes de escribir un archivo, di en voz alta (o escríbeme) *qué va a hacer
  y por qué*. Si no puedes explicarlo, todavía no lo escribas: pregúntame.

## Mapa de módulos → fases del roadmap

Esta guía es más granular que [`roadmap.md`](roadmap.md). Equivalencia:

| Módulo | Feature que cierra | Fase del roadmap |
|---|---|---|
| M0 | Entorno y herramientas instaladas | Fase 0 |
| M1 | Esqueleto del repo + git | Fase 0 |
| M2 | Warehouse local con datos de retail | Fase 0 |
| M3 | Adaptador portable (el corazón free/paid) | Fase 0 |
| M4 | Primer modelo batch entrena (sin orquestar) | Fase 1 |
| M5 | Experiment tracking + registro (MLflow) | Fase 1 |
| M6 | Orquestación con Airflow | Fase 1 |
| M7 | Feature store (Feast) | Fase 1–2 |
| M8 | Modelo realtime + API de serving | Fase 2 |
| M9 | Kubernetes local (kind) + Helm | Fase 2 |
| M10 | Observabilidad (OTel + Prometheus/Grafana) | Fase 3 |
| M11 | Drift + reentrenamiento automático | Fase 3 |
| M12 | CI/CD + gates de calidad y seguridad | Fase 4 |
| M13 | IaC + dual-cloud (track paid efímero) | Fase 5 |
| M14 | Gobierno, BI y cierre de portafolio | Fase 6 |

---

# M0 — Entorno y herramientas

## 🎯 Objetivo
Tener instaladas y verificadas todas las herramientas que usarás, para no frenar a mitad de un módulo por un
`command not found`.

## 🧠 Por qué ahora
Un entorno roto es la causa nº1 de frustración de un principiante. Lo dejamos sólido **antes** de construir
nada. También: aprender a verificar versiones es un hábito de ingeniería.

## 🪜 Pasos
1. Instala (si no los tienes) y confirma versión de cada herramienta:
   - **Python 3.11** (`python3 --version`)
   - **Docker** + Docker Compose (`docker --version`, `docker compose version`)
   - **kind** (Kubernetes local) y **kubectl** (`kind --version`, `kubectl version --client`)
   - **helm** (`helm version`)
   - **git** (`git --version`)
   - **make** (`make --version`)
   - (más adelante) **terraform**, **gcloud**, **aws** — NO los necesitas hasta M13.
2. Crea un gestor de entornos Python. Recomendado `uv` o `venv`. Entiende *por qué*: aísla las librerías del
   proyecto para no contaminar tu sistema.
3. Abre una cuenta gratuita de GitHub si no tienes (la usarás en M12).

## ✅ Checkpoint
- Cada comando de arriba imprime una versión sin error.
- `docker run hello-world` funciona (Docker puede correr contenedores).

## 🎓 Qué aprendiste
Qué herramienta hace qué en el stack, y el hábito de verificar el entorno antes de construir.

## ➡️ Qué sigue y por qué
Con las herramientas listas, creamos el **esqueleto del repo** para tener dónde poner las cosas con orden.

---

# M1 — Esqueleto del repo + control de versiones

## 🎯 Objetivo
Un repositorio git con la estructura de carpetas del proyecto y un `README` propio (tuyo, no el mío).

## 🧠 Por qué ahora
La estructura es el "mapa físico". Decidir dónde va cada cosa *antes* de escribir código evita el caos. Y git
desde el minuto uno = puedes experimentar sin miedo (siempre puedes volver atrás).

## 🪜 Pasos
1. Crea la carpeta del proyecto (separada de esta documentación) e inicializa git: `git init`.
2. Crea esta estructura vacía (carpetas + un `.gitkeep` donde haga falta):
   ```
   platform/local/        platform/helm/      platform/terraform/{gcp,aws}/
   pipelines/airflow/dags/
   models/_common/        models/recommendations/   models/demand-forecast/
   serving/
   monitoring/{prometheus,grafana,evidently}/
   .github/workflows/
   docs/
   ```
3. Crea un `.gitignore` (ignora `__pycache__/`, `*.duckdb`, `.venv/`, secretos, `.terraform/`).
4. Escribe un `README.md` corto **con tus palabras**: qué es Atelier y por qué. (Puedes mirar el mío de
   referencia, pero escríbelo tú — es tu primer ejercicio de comprensión.)
5. Primer commit: `git add -A && git commit -m "M1: esqueleto del repo"`.

## ✅ Checkpoint
- `git log` muestra tu primer commit.
- La estructura de carpetas existe y la puedes explicar carpeta por carpeta.

## 🎓 Qué aprendiste
Organización de un monorepo de plataforma; git básico (init, add, commit, .gitignore); por qué separar
`models/` de `platform/` de `pipelines/`.

## ➡️ Qué sigue y por qué
Un modelo necesita datos. Antes que nada montamos el **warehouse** y generamos datos de retail realistas.

---

# M2 — Warehouse local con datos de retail

## 🎯 Objetivo
Una base de datos analítica local (DuckDB) con tablas de retail (`products`, `transactions`, `store_traffic`)
llenas de datos sintéticos.

## 🧠 Por qué ahora
Sin datos no hay ML. Construimos la "fuente de verdad" primero. Usamos **datos sintéticos** porque no tenemos
datos reales (ni queremos: evita problemas de privacidad/PCI desde el día uno — ver
[ADR-0007](adr/0007-pci-and-compliance-boundaries.md)).

## 🪜 Pasos
1. Diseña el **esquema** (en papel primero): qué columnas tiene `products` (product_id, category, price…),
   `transactions` (user_id, product_id, quantity, event_ts, store_id), `store_traffic` (store_id, sale_date,
   traffic_7d). Pregúntate: *¿qué necesita saber un modelo de recomendaciones y uno de demanda?*
2. Escribe un script `pipelines/seed_data.py` que:
   - genere N filas sintéticas coherentes (usuarios que compran categorías con cierta preferencia, precios
     razonables, estacionalidad simple en las ventas);
   - las cargue en un archivo DuckDB local (`atelier.duckdb`).
3. **NO metas datos de tarjetas de pago (PAN).** Es una regla dura del proyecto. Los datos son de
   comportamiento (qué se vio/compró), nunca de pago.
4. Corre el script y explora los datos con una consulta SQL simple (`SELECT category, COUNT(*) ...`).

## ✅ Checkpoint
- `atelier.duckdb` existe y las 3 tablas tienen filas.
- Puedes correr una consulta SQL y explicar qué devuelve.
- Ningún dato parece un número de tarjeta.

## 🎓 Qué aprendiste
Modelado de datos para retail; generación de datos sintéticos; SQL básico; por qué los datos son el cimiento
y por qué el cumplimiento empieza en los datos.

## ➡️ Qué sigue y por qué
Ahora viene **la pieza más importante del proyecto**: el adaptador que hace que el mismo código hable con
DuckDB (gratis) o BigQuery (pago) sin cambiar. Es lo que convierte esto en una plataforma portable.

---

# M3 — El adaptador portable (el corazón FREE↔PAID)

## 🎯 Objetivo
Un módulo `models/_common/warehouse.py` que expone `get_warehouse().query(sql)` y decide el backend
(DuckDB o BigQuery) según la variable `ATELIER_PROFILE`.

## 🧠 Por qué ahora
Todo lo que construyas después (modelos, DAGs) va a leer datos. Si desde el principio leen **a través del
adaptador** en vez de llamar a DuckDB directo, entonces migrar a la nube luego será cambiar una variable, no
reescribir todo. Esta decisión es [ADR-0002](adr/0002-free-paid-portability.md) y es lo que demuestra madurez
de plataforma. Hacerlo ahora es barato; hacerlo después es un refactor doloroso.

## 🪜 Pasos
1. Entiende el **patrón strategy**: una interfaz (`Warehouse`) con dos implementaciones
   (`DuckDBWarehouse`, `BigQueryWarehouse`) y una fábrica (`get_warehouse`) que elige según config.
2. Entiende **sqlglot** ([ADR-0004](adr/0004-portable-sql-sqlglot.md)): escribes el SQL una vez en dialecto
   DuckDB y se transpila a BigQuery en runtime, para que los *features* sean idénticos en free y paid.
3. Escribe la interfaz y la implementación DuckDB (la de BigQuery puede quedar esbozada con `import` tardío;
   no necesitas credenciales de GCP todavía).
4. Escribe un `__init__.py` que exponga `get_warehouse`.
5. Prueba: mueve el SQL de M2 a `get_warehouse().query(sql)` y confirma que devuelve lo mismo.

## ✅ Checkpoint
- `get_warehouse()` con `ATELIER_PROFILE` sin definir devuelve el backend DuckDB.
- Una consulta vía el adaptador devuelve el mismo resultado que la consulta directa de M2.
- Puedes explicar en una frase por qué el código del modelo NUNCA debe importar `duckdb` directamente.

## 🎓 Qué aprendiste
Patrón strategy / inversión de dependencias; portabilidad de proveedor; transpilación de SQL; la diferencia
entre "acoplado a una nube" y "portable".

## ➡️ Qué sigue y por qué
Ya puedes leer datos de forma portable. Hora de **entrenar tu primer modelo** usando ese adaptador.

---

# M4 — Primer modelo batch entrena (demand-forecast, sin orquestar aún)

## 🎯 Objetivo
Un `models/demand-forecast/train.py` que lee features vía el adaptador, entrena un modelo simple de
pronóstico y calcula una métrica (MAPE). Todavía corriéndolo a mano.

## 🧠 Por qué ahora
Empezamos por el modelo **batch** (más simple que el realtime: no necesita API ni baja latencia). Y lo
corremos a mano antes de orquestarlo: primero que funcione, luego que se automatice. Nunca automatices algo
que aún no funciona manualmente.

## 🪜 Pasos
1. Escribe el SQL de features en `models/demand-forecast/_sql/demand_training.sql` (ventas por SKU×tienda×día,
   precio, tráfico). Revisa que sea SQL portable (sin funciones propietarias).
2. Escribe `train.py` que:
   - lea el SQL vía `get_warehouse().query(sql)`;
   - haga un feature engineering simple (ej. lags, media móvil);
   - entrene un regresor (empieza con algo simple de scikit-learn: árbol/boosting);
   - calcule MAPE contra un holdout.
3. Define el contrato `models/demand-forecast/model.yaml` (nombre, owner, tipo=batch, métrica, umbral,
   features, compliance.processes_pan=false). Este contrato es la futura interfaz self-service.
4. Corre `python -m models.demand_forecast.train` y mira la métrica.

## ✅ Checkpoint
- El script corre de principio a fin e imprime un MAPE.
- `train.py` NO importa duckdb/bigquery directamente (solo el adaptador).
- Puedes explicar qué es MAPE y por qué un umbral de promoción (ej. 25%).

## 🎓 Qué aprendiste
Flujo de entrenamiento; feature engineering básico; métricas de regresión; el concepto de *contrato de
modelo* (`model.yaml`); champion/threshold.

## ➡️ Qué sigue y por qué
El modelo entrena pero no queda registrado: ¿qué versión es?, ¿con qué datos?, ¿es mejor que la anterior?
Para eso existe el **registro de modelos** (MLflow).

---

# M5 — Experiment tracking + registro de modelos (MLflow)

## 🎯 Objetivo
Cada entrenamiento queda registrado en MLflow con sus params, métricas, el artefacto del modelo y un hash del
dataset. Con capacidad de promover versiones por *stages* (Staging → Production).

## 🧠 Por qué ahora
En cuanto entrenas más de una vez, necesitas responder: *¿qué modelo está en prod?, ¿con qué datos se
entrenó?, ¿puedo volver atrás?*. Sin registro, ML no es reproducible. Lo añadimos justo después del primer
entrenamiento, cuando el dolor es evidente.

## 🪜 Pasos
1. Levanta MLflow en local (primero el modo más simple: backend en SQLite/archivo; luego, en M6, con Postgres
   + MinIO vía docker-compose). Entiende la diferencia entre *tracking* (experimentos) y *registry*
   (versiones con stages).
2. Escribe `models/_common/registry.py` con el mismo patrón adaptador que el warehouse: interfaz `Registry` +
   `MLflowRegistry` + fábrica `get_registry()`. (Deja esbozado el hook a Vertex/SageMaker para el track paid.)
3. Añade a `train.py` la llamada `get_registry().log_model(model, name, metrics, dataset_hash(df))`.
4. Entiende el **dataset hash**: misma data → mismo hash → reproducibilidad y trazabilidad.
5. Entrena 2–3 veces y mira en la UI de MLflow las corridas y las versiones.

## ✅ Checkpoint
- La UI de MLflow (http://localhost:5000) muestra tus corridas con métricas.
- Hay un modelo registrado con al menos una versión.
- Puedes explicar la diferencia entre tracking y registry, y qué son los stages.

## 🎓 Qué aprendiste
Reproducibilidad en ML; experiment tracking; registro y versionado de modelos; promoción por stages; por qué
el patrón adaptador se reutiliza (consistencia de diseño).

## ➡️ Qué sigue y por qué
Entrenas y registras a mano. Un modelo de producción debe reentrenarse **solo**, en horario. Toca el
**orquestador**: Airflow.

---

# M6 — Orquestación con Airflow + docker-compose

## 🎯 Objetivo
La plataforma local completa levantada con `docker compose up` (Airflow, Postgres, MinIO, Redis, MLflow,
Prometheus, Grafana, Metabase) y un DAG que entrena el modelo de demanda en horario.

## 🧠 Por qué ahora
Ya tienes las piezas de datos/modelo/registro; ahora las "pegas" con un orquestador y las empaquetas para que
todo arranque con un comando. Esto convierte scripts sueltos en una **plataforma**.

## 🪜 Pasos
1. Escribe `platform/local/docker-compose.yml` levantando los servicios. Para cada servicio, escribe un
   comentario con su equivalente de pago (BigQuery, Composer/MWAA, New Relic…). Entiende qué hace cada uno:
   - Postgres (metadatos + warehouse free), Redis (feature store online), MinIO (artefactos S3-compatible),
     MLflow, Airflow (scheduler+webserver), Prometheus+Grafana (métricas), Metabase (BI).
2. Escribe un `Makefile` con `up/down/seed/train/logs` para no memorizar comandos largos.
3. Escribe tu primer DAG `pipelines/airflow/dags/train_demand_forecast.py`: una tarea de validación de datos →
   una tarea de entrenamiento (llama al `train.py`). Usa Airflow **estándar** (sin nada específico de un
   proveedor) para que luego se copie tal cual a Composer/MWAA.
4. `make up`, entra a Airflow (http://localhost:8080), activa el DAG y dispáralo a mano una vez.

## ✅ Checkpoint
- `make up` levanta todos los contenedores sanos (`docker compose ps` todos `healthy`).
- El DAG aparece en Airflow, corre y el entrenamiento queda en MLflow.
- Puedes explicar qué es un DAG, una task, y por qué validamos datos ANTES de entrenar.

## 🎓 Qué aprendiste
Orquestación con DAGs; contenedores y docker-compose; la idea de "infra local reproducible"; gates de calidad
de datos; por qué los DAGs deben ser portables.

## ➡️ Qué sigue y por qué
El modelo realtime (recomendaciones) necesita *features* consistentes entre entrenamiento y servicio. Para
evitar el bug nº1 de ML (train/serve skew) añadimos un **feature store**: Feast.

---

# M7 — Feature store (Feast)

## 🎯 Objetivo
Definir *feature views* en Feast con store offline (histórico) y online (Redis), materializadas por un DAG.

## 🧠 Por qué ahora
Lo introducimos justo antes del modelo realtime, porque es ahí donde el feature store brilla: el modelo
entrena con el histórico (offline) y sirve con features frescas de baja latencia (online). Si fueran fuentes
distintas, habría *skew* ([ADR-0005](adr/0005-feature-store-feast.md)).

## 🪜 Pasos
1. Entiende los dos conceptos clave: **point-in-time correctness** (no usar datos del futuro al entrenar =
   evitar data leakage) y **online vs offline store**.
2. Define feature views en `models/_features/` (ej. `user_activity_7d`, `product_popularity_7d`).
3. Configura Feast: offline = DuckDB/Postgres, online = Redis. (En paid: BigQuery + Bigtable.)
4. Añade un DAG `materialize_features` que empuja features al store online.
5. Prueba `get_historical_features` (para entrenar) y `get_online_features` (para servir).

## ✅ Checkpoint
- Puedes recuperar features históricas y online para un usuario de ejemplo.
- Puedes explicar qué es training/serving skew y cómo el feature store lo evita.
- Entiendes por qué un point-in-time join mal hecho causa data leakage.

## 🎓 Qué aprendiste
Feature store; online/offline; point-in-time correctness; data leakage; materialización orquestada.

## ➡️ Qué sigue y por qué
Con features consistentes, construimos el **segundo modelo (recomendaciones)** y lo exponemos como una **API**
de baja latencia.

---

# M8 — Modelo realtime + API de serving (FastAPI)

## 🎯 Objetivo
`models/recommendations/{train.py,predict.py}` + una API FastAPI (`serving/`) que recibe un usuario y devuelve
top-N productos leyendo features online de Redis.

## 🧠 Por qué ahora
Es el caso realtime, más exigente que el batch (latencia p99 < 150 ms). Lo hacemos después de dominar el
batch y el feature store, porque suma dificultad (servicio vivo, latencia, carga del modelo desde el
registro).

## 🪜 Pasos
1. Escribe el `model.yaml` de recomendaciones (tipo=realtime, SLOs de latencia, autoscale, features online).
2. Escribe `train.py` (ej. co-ocurrencia o ALS simple) y regístralo en MLflow.
3. Escribe `predict.py` + una app FastAPI con endpoints: `GET /healthz` (para probes) y
   `POST /recommendations` (lee features online → modelo → top-N).
4. La app debe **cargar el modelo desde MLflow** por su stage (ej. "Production"), no desde un archivo
   hardcodeado.
5. Corre la API en local (`uvicorn`) y pruébala con `curl`/Swagger (http://localhost:8000/docs).

## ✅ Checkpoint
- `POST /recommendations` devuelve una lista de productos para un usuario.
- `GET /healthz` responde 200 (lo necesitarás para Kubernetes).
- Mides el tiempo de respuesta y entiendes qué es p99 y por qué importa en retail.

## 🎓 Qué aprendiste
Serving de ML; APIs con FastAPI; SLOs de latencia; cargar modelos desde un registry por stage; features
online.

## ➡️ Qué sigue y por qué
La API corre en tu máquina, pero producción necesita escalar y auto-recuperarse. La llevamos a
**Kubernetes** con un chart de Helm reutilizable.

---

# M9 — Kubernetes local (kind) + Helm

## 🎯 Objetivo
Un único chart de Helm `platform/helm/atelier-model` que despliega **cualquier** modelo, corriendo en un
clúster local `kind` con `values-local.yaml`.

## 🧠 Por qué ahora
Es el salto técnico más grande y valioso del proyecto (dedícale tiempo). Lo hacemos cuando ya tienes una API
que funciona: ahora aprendes a **operarla** (escalar, probes, un solo artefacto para muchas nubes —
[ADR-0003](adr/0003-dual-cloud-eks-gke.md)).

## 🪜 Pasos
1. Aprende lo mínimo de Kubernetes: Pod, Deployment, Service, probes (readiness/liveness), HPA. Entiende el
   *por qué* de cada uno (un Pod se cae → el Deployment lo recrea; readiness → no manda tráfico a algo no
   listo).
2. Empaqueta tu API en una imagen Docker (`serving/Dockerfile`).
3. Crea el chart `atelier-model` genérico parametrizado por `model.yaml`: `Chart.yaml`, `values.yaml`,
   `templates/deployment.yaml`, `service.yaml`, `hpa.yaml`. La clave: **un chart, varios `values-*.yaml`**
   (local/gke/eks). Las probes son obligatorias (gate de observabilidad, [ADR-0006](adr/0006-observability-otel-newrelic.md)).
4. `kind create cluster`, carga la imagen, `helm install ... -f values-local.yaml`.
5. Prueba la API dentro del clúster (port-forward) y simula la caída de un pod para ver cómo se recupera.

## ✅ Checkpoint
- `kubectl get pods` muestra tu modelo corriendo en kind.
- Matas un pod y Kubernetes lo recrea solo.
- `helm` despliega el modelo con un comando; puedes explicar qué hace cada recurso del chart.

## 🎓 Qué aprendiste
Kubernetes (Pods, Deployments, Services, probes, HPA); empaquetado en Helm; por qué un chart genérico es lo
que hace la plataforma self-service; autorecuperación.

## ➡️ Qué sigue y por qué
El modelo corre, pero "a ciegas". Regla de la plataforma: nada se despliega sin observabilidad. Añadimos
**métricas y drift**.

---

# M10 — Observabilidad (OpenTelemetry + Prometheus/Grafana)

## 🎯 Objetivo
La API emite métricas RED (Rate, Errors, Duration) vía OpenTelemetry; Prometheus las recoge y Grafana las
grafica. Dashboards y alertas de New Relic quedan definidos como código (para el track paid).

## 🧠 Por qué ahora
Es requisito de admisión ([ADR-0006](adr/0006-observability-otel-newrelic.md)): justo después de tener algo
desplegado, lo hacemos observable. Usamos **OpenTelemetry** (neutral) para que pasar a New Relic luego sea
cambiar una variable, no reinstrumentar.

## 🪜 Pasos
1. Entiende las métricas **RED** y qué es un **SLO**.
2. Instrumenta la API con OpenTelemetry (OTLP). Exporta a un colector que manda a Prometheus.
3. Crea un dashboard en Grafana con rate, error rate y p99 de latencia.
4. Define la alerta de SLO como código (ej. "p99 > 150ms por 5 min").
5. Deja en `monitoring/newrelic/` los dashboards/alertas como JSON+NRQL (sin conectar; se activan en paid).

## ✅ Checkpoint
- Grafana muestra tráfico real de tu API.
- Una alerta se dispara si violas el SLO (pruébalo metiendo latencia artificial).
- Puedes explicar RED y por qué OTel te da portabilidad de observabilidad.

## 🎓 Qué aprendiste
Observabilidad; métricas RED; SLOs y alertas; OpenTelemetry; observabilidad como código.

## ➡️ Qué sigue y por qué
Ya ves si el modelo responde bien. Pero un modelo puede responder rápido y aun así **equivocarse más con el
tiempo** (drift). Añadimos detección de drift y reentrenamiento.

---

# M11 — Drift + reentrenamiento automático

## 🎯 Objetivo
Un DAG `monitor_<model>` que calcula drift (Evidently, PSI/KS) sobre logs de predicción y, si supera el
umbral, dispara el reentrenamiento. La promoción a prod sigue siendo manual (gate).

## 🧠 Por qué ahora
Cierra el ciclo de vida de ML (el círculo del mapa). Es lo que diferencia "un modelo desplegado" de "un
sistema de ML que se mantiene vivo".

## 🪜 Pasos
1. Entiende **data drift** vs **concept drift** y las métricas **PSI** y **KS**.
2. Haz que la API registre sus predicciones (logs) para poder compararlas con la distribución de
   entrenamiento.
3. Escribe el DAG `monitor_recommendations`: calcula drift con Evidently → si supera umbral, abre incidente y
   dispara `train_recommendations`.
4. **Prueba inyectando drift sintético** (cambia la distribución de los datos) y verifica que la plataforma lo
   detecta y reentrena.
5. Lee el runbook [`retrain-on-drift.md`](runbooks/retrain-on-drift.md) y entiende por qué la promoción a prod
   NO es automática.

## ✅ Checkpoint
- Inyectas drift y el DAG lo detecta y dispara reentrenamiento.
- Puedes explicar PSI/KS a alto nivel y la diferencia data vs concept drift.
- Entiendes por qué el humano aprueba la promoción final (gobierno/PCI).

## 🎓 Qué aprendiste
Detección de drift; cierre del ciclo MLOps; automatización con gate humano; Evidently.

## ➡️ Qué sigue y por qué
Todo funciona a mano. Para que sea seguro y repetible, automatizamos la entrega con **CI/CD y gates de
calidad/seguridad**.

---

# M12 — CI/CD + gates de calidad y seguridad

## 🎯 Objetivo
GitHub Actions que en cada PR corre: lint, tests, equivalencia de SQL (DuckDB vs BigQuery), escaneo anti-PAN,
build de imagen, escaneo de vulnerabilidades (Trivy), y deploy a staging. Promoción a prod con aprobación.

## 🧠 Por qué ahora
Cuando ya hay varias piezas, la entrega manual se vuelve peligrosa. CI/CD garantiza que nada llega a prod sin
pasar los controles. Replica los stages de Standard Pipeline para que la migración luego sea 1:1
([runbook](runbooks/promote-to-standard-pipeline.md)).

## 🪜 Pasos
1. Escribe tests unitarios básicos (del adaptador, del feature engineering, del contrato `model.yaml`).
2. Escribe el gate **anti-PAN**: un test que escanea los datasets de features buscando patrones de tarjeta
   (regex + algoritmo de Luhn) y falla si encuentra ([ADR-0007](adr/0007-pci-and-compliance-boundaries.md)).
3. Escribe el gate de **equivalencia SQL**: corre la misma consulta en DuckDB y (mock de) BigQuery y compara.
4. Crea `.github/workflows/ci.yml` con los stages. Entiende cada stage y por qué está.
5. Añade el gate de admisión: sin métricas + monitor de drift + alertas, el deploy falla.

## ✅ Checkpoint
- Un PR dispara el pipeline y todos los checks pasan en verde.
- Si metes un número de tarjeta en los datos de prueba, el pipeline **falla** (el gate funciona).
- Puedes mapear cada stage a su equivalente en Standard Pipeline.

## 🎓 Qué aprendiste
CI/CD; gates de calidad y seguridad; testing; cumplimiento automatizado; por qué la seguridad se verifica en
el pipeline, no "después".

## ➡️ Qué sigue y por qué
Todo corre gratis en local. Hora de demostrar la promesa estrella: activar el **track paid dual-cloud** con
Terraform, de forma efímera y barata.

---

# M13 — IaC + dual-cloud (track paid efímero)

## 🎯 Objetivo
Terraform que provisiona GKE (`nsk-barge`) + BigQuery + GCS en GCP y EKS (`nsk-oxtail`) + S3 en AWS; el mismo
chart desplegado en ambas nubes; telemetría a New Relic. Y `terraform destroy` al final (coste de horas).

## 🧠 Por qué ahora
Es el último paso y el más caro: solo tiene sentido cuando todo lo demás ya funciona en local. Lo haces en
**modo demo efímero** (apply → demo → destroy) para pagar horas, no meses ([two-track §5](two-track-strategy.md)).

## 🪜 Pasos
1. Aprende lo mínimo de Terraform: provider, resource, variable, state, `plan`/`apply`/`destroy`.
2. Escribe módulos separados `terraform/gcp` y `terraform/aws`. Entiende las diferencias de identidad:
   **Workload Identity** (GCP) vs **IRSA** (AWS) — nunca claves estáticas.
3. Autentícate (`gcloud auth login`, `aws sso login` — en esta sesión puedes usar el prefijo `!`).
4. `terraform apply` en ambas nubes. Conecta kubectl a los dos clústeres.
5. Despliega el mismo chart con `values-gke.yaml` y `values-eks.yaml`. Pon `ATELIER_PROFILE=cloud` para que
   el warehouse use BigQuery.
6. Verifica telemetría en New Relic (free tier).
7. **`terraform destroy` en ambas** cuando termines la demo. Sigue el runbook
   [`activate-paid-track.md`](runbooks/activate-paid-track.md).

## ✅ Checkpoint
- El mismo modelo responde en GKE **y** EKS a la vez.
- BigQuery tiene los datasets; New Relic recibe métricas.
- `terraform destroy` deja todo limpio (verifica que no quedan recursos facturando).
- Puedes explicar por qué el código del modelo no cambió nada entre free y paid.

## 🎓 Qué aprendiste
Infrastructure as Code; Terraform; dual-cloud; identidad sin claves (Workload Identity/IRSA); control de
coste; la prueba tangible de la portabilidad free↔paid.

## ➡️ Qué sigue y por qué
Queda cerrar la madurez de plataforma: gobierno de datos, BI y el paquete de portafolio para presentar.

---

# M14 — Gobierno, BI y cierre de portafolio

## 🎯 Objetivo
Catálogo de datos con clasificación y propietarios; modelo LookML + dashboard (definidos para activar con
Looker/Tableau); runbooks completos; diagrama C4 renderizado; y un guion/video de demo.

## 🧠 Por qué ahora
Es el acabado: lo que convierte un proyecto técnico en un **portafolio presentable** y demuestra que entiendes
gobierno y comunicación, no solo código.

## 🪜 Pasos
1. Escribe un catálogo de datos: cada dataset con clasificación (público/interno/restringido), propietario y
   retención ([ADR-0007](adr/0007-pci-and-compliance-boundaries.md)).
2. Define un modelo LookML (`bi/lookml/`) y un dashboard conceptual (para activar con Looker/Tableau).
3. Completa y prueba los runbooks: simula un incidente y resuélvelo siguiéndolos.
4. Renderiza el diagrama C4 de [`architecture.md`](architecture.md) (ej. con Mermaid o draw.io).
5. Graba una demo de 5–10 min recorriendo el ciclo completo: subir un `model.yaml` → PR → deploy → métricas →
   drift → reentrenamiento.
6. Escribe un `PORTFOLIO.md`: problema, arquitectura, decisiones (ADRs), qué demuestra, cómo correrlo.

## ✅ Checkpoint
- Un tercero puede clonar el repo, leer el `PORTFOLIO.md` y correr el track free siguiendo el README.
- Puedes defender cada decisión de arquitectura en una entrevista (lee tus propios ADRs en voz alta).
- La demo muestra el ciclo MLOps completo end-to-end.

## 🎓 Qué aprendiste
Gobierno de datos; BI; documentación de portafolio; comunicación técnica; cómo presentar un proyecto para una
entrevista de Platform/MLOps Engineer.

## ➡️ Qué sigue y por qué
¡Terminaste la construcción! Lo que sigue es **practicar la defensa**: para cada módulo, prepárate a responder
"¿por qué lo hiciste así?" y "¿qué alternativa descartaste?". Ahí es donde este proyecto te hace pasar de
junior a mid.

---

## Checklist global de progreso

Marca cada módulo al cerrarlo (todos sus checkpoints en verde):

- [ ] M0 — Entorno y herramientas
- [ ] M1 — Esqueleto del repo + git
- [ ] M2 — Warehouse local con datos de retail
- [ ] M3 — Adaptador portable (free↔paid)
- [ ] M4 — Primer modelo batch entrena
- [ ] M5 — MLflow (tracking + registry)
- [ ] M6 — Airflow + docker-compose
- [ ] M7 — Feature store (Feast)
- [ ] M8 — Modelo realtime + API de serving
- [ ] M9 — Kubernetes (kind) + Helm
- [ ] M10 — Observabilidad (OTel + Prometheus/Grafana)
- [ ] M11 — Drift + reentrenamiento
- [ ] M12 — CI/CD + gates
- [ ] M13 — IaC + dual-cloud (paid efímero)
- [ ] M14 — Gobierno, BI y cierre de portafolio

> Consejo final: no pases al siguiente módulo hasta poder **explicarle a alguien** lo que hiciste en el actual.
> Si no puedes explicarlo, no lo entendiste todavía — y ese es justo el objetivo de este proyecto.
