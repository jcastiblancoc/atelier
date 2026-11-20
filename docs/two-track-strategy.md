# Estrategia de doble vía: FREE hoy, PAID cuando haya presupuesto

Este es el documento central del proyecto. Explica **cómo** la plataforma corre 100% gratis hoy y **cómo**
se activan las plataformas de pago sin reescribir código. La portabilidad no es accidental: es una decisión
de arquitectura (ver [ADR-0002](adr/0002-free-paid-portability.md)).

## 1. El principio: un solo código, dos backends

Todo componente de Atelier habla con una **interfaz**, no con un proveedor concreto. El proveedor se elige
por configuración (`ATELIER_PROFILE=local|cloud`). Esto se implementa con tres mecanismos:

1. **Variables de entorno / perfiles** — endpoints, credenciales y buckets vienen de config, nunca hardcoded.
2. **Adaptadores (patrón strategy)** — p.ej. `warehouse.query(sql)` resuelve a DuckDB o BigQuery.
3. **SQL transpilado** — una sola consulta escrita en dialecto estándar, transpilada con `sqlglot` al motor
   activo. Garantiza que los features son idénticos en ambos tracks.

```python
# models/_common/warehouse.py  (pseudocódigo ilustrativo)
def get_warehouse():
    if os.environ["ATELIER_PROFILE"] == "cloud":
        return BigQueryWarehouse(project=cfg.gcp_project)   # 💳 PAID
    return DuckDBWarehouse(path=cfg.duckdb_path)            # 🟢 FREE
```

El `train.py` de un modelo **nunca** importa `bigquery` ni `duckdb` directamente. Solo llama a
`get_warehouse().query(sql)`. Cambiar de track = cambiar una variable.

## 2. Mapa de equivalencias y cómo se activa cada una

### 2.1 Almacén analítico: DuckDB → BigQuery

| | FREE | PAID |
|---|---|---|
| Motor | DuckDB (archivo local) | BigQuery |
| Activación | `ATELIER_PROFILE=local` (default) | `ATELIER_PROFILE=cloud` + `GCP_PROJECT` |
| Qué queda listo | esquema SQL en `models/_sql/`, cargador de datos | dataset + tablas Terraform en `terraform/gcp/bigquery.tf` (comentado, listo) |

**Para activar:** descomentar `bigquery.tf`, `terraform apply`, poner `ATELIER_PROFILE=cloud`. El SQL no
cambia (se transpila). Coste estimado: ver §5.

### 2.2 Registro de modelos: MLflow → Vertex / SageMaker

El track free usa MLflow (gratis, OSS) con backend Postgres + artefactos en MinIO. En paid, MLflow puede
seguir como *tracking* **o** sincronizarse con Vertex AI Model Registry / SageMaker Model Registry mediante
un hook de post-registro ya escrito (`pipelines/airflow/dags/_hooks/registry_sync.py`, stub). La promoción
por stages es idéntica.

### 2.3 Serving: KServe en kind → KServe en GKE/EKS

El chart `platform/helm/atelier-model` es **el mismo**. Lo único que cambia es el `values-*.yaml`:
- `values-local.yaml` → clúster kind, `imagePullPolicy: Never`, sin TLS.
- `values-gke.yaml` / `values-eks.yaml` → ingress gestionado, TLS, HPA, PDB, node selectors de la nube.

### 2.4 Observabilidad: Prometheus/Grafana → New Relic

La app de inferencia expone **OpenTelemetry**. En free, un colector OTel manda a Prometheus. En paid, el
mismo OTLP apunta al endpoint de New Relic (`OTEL_EXPORTER_OTLP_ENDPOINT`). **Cero cambios de código**: solo
la variable del exportador. Los dashboards de New Relic quedan definidos como código en
`monitoring/newrelic/` (JSON + NRQL) listos para importar.

### 2.5 CI/CD: GitHub Actions → Standard Pipeline

Los workflows de GitHub Actions (`.github/workflows/`) replican los stages de Standard Pipeline
(build → test → scan → publish → deploy → promote). La migración a Standard Pipeline es un mapeo 1:1
documentado en [`runbooks/promote-to-standard-pipeline.md`](runbooks/promote-to-standard-pipeline.md).

### 2.6 Orquestación: Airflow local → Composer/MWAA

Los DAGs son **Airflow estándar**, sin dependencias de un proveedor. Se copian tal cual a Cloud Composer
(GCP) o MWAA (AWS). Solo cambian las conexiones (definidas en `pipelines/airflow/connections.yaml`).

## 3. Matriz de activación (checklist)

| # | Capacidad | Variable / archivo para activar paid | Estado del track paid |
|---|---|---|---|
| 1 | Warehouse → BigQuery | `ATELIER_PROFILE=cloud`, `terraform/gcp/bigquery.tf` | Diseñado + IaC comentada |
| 2 | Clúster → GKE | `terraform/gcp/gke.tf`, `values-gke.yaml` | Diseñado + IaC comentada |
| 3 | Clúster → EKS | `terraform/aws/eks.tf`, `values-eks.yaml` | Diseñado + IaC comentada |
| 4 | Registry → Vertex/SageMaker | `registry_sync.py`, `REGISTRY_BACKEND=vertex` | Stub + hook listo |
| 5 | Observabilidad → New Relic | `OTEL_EXPORTER_OTLP_ENDPOINT`, `NEW_RELIC_LICENSE_KEY` | Dashboards como código |
| 6 | CI/CD → Standard Pipeline | runbook de migración | Mapeo documentado |
| 7 | Secretos → Vault/Secret Manager | `SECRETS_BACKEND=vault` | Adaptador listo |
| 8 | BI → Looker/Tableau | modelo LookML en `bi/lookml/` | Definido, no conectado |

## 4. Lo que SÍ cambia y lo que NO al pasar a paid

**NO cambia:** el código de los modelos (`train.py`, `predict.py`), los DAGs, el chart de Helm, el SQL,
los contratos `model.yaml`.

**SÍ cambia:** variables de entorno, `values-*.yaml`, el estado de Terraform (local → remoto), y se
descomenta la IaC de la nube. Todo esto está aislado para que el *blast radius* de activar paid sea mínimo.

## 5. Estimación de coste del track paid (para justificar el presupuesto)

Valores de orden de magnitud para un entorno de demo/pre-prod (no producción masiva):

| Servicio | Config mínima | Coste aprox. mensual |
|---|---|---|
| GKE (nsk-barge) | 3× e2-standard-4, autopilot opcional | ~150–250 USD |
| EKS (nsk-oxtail) | 3× t3.large + control plane | ~150–250 USD |
| BigQuery | on-demand, <1 TB escaneado/mes | ~5–30 USD |
| New Relic | plan free hasta 100 GB/mes | 0 USD (free tier) |
| Almacenamiento (GCS+S3) | <100 GB | ~5 USD |
| **Total demo** | | **~310–535 USD/mes** |

> El track paid se puede encender **solo durante una demo** (`terraform apply` → demo → `terraform destroy`)
> para que el coste sea de horas, no de meses. Esto queda documentado como "modo demo efímero".

## 6. Por qué esto importa para un rol de plataforma

Un ingeniero de plataforma senior no entrega "un modelo en la nube". Entrega **portabilidad, aislamiento de
proveedor y control de coste** como propiedades del sistema. Esta estrategia de doble vía es la prueba
tangible de esas competencias.
