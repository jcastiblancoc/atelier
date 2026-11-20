# Arquitectura de Atelier

## 1. Propósito y alcance

Atelier es una **plataforma MLOps self-service**. Su cliente no es el usuario final del retailer, sino el
**científico/ingeniero de datos** que necesita poner un modelo en producción de forma repetible, observable y
cumpliendo las reglas de la casa (seguridad, PCI, gobierno de datos).

La plataforma cubre el ciclo de vida completo:

```
   Datos  ─▶  Features  ─▶  Entrenamiento  ─▶  Registro  ─▶  Despliegue  ─▶  Inferencia
     ▲                                                                            │
     │                                                                            ▼
     └────────────  Reentrenamiento  ◀──  Detección de drift  ◀──  Monitoreo  ◀──┘
```

## 2. Vista de contexto (C4 nivel 1)

```
                         ┌─────────────────────────────────────────────┐
                         │                 ATELIER                      │
   Data Scientist  ────▶ │  (plataforma MLOps self-service, dual-cloud) │
   (sube model.yaml)     │                                              │
                         │   ┌──────────┐  ┌──────────┐  ┌───────────┐  │
   Platform Eng    ────▶ │   │ Pipelines│  │ Registry │  │  Serving  │  │ ───▶ Apps del retailer
   (opera, SRE)          │   │ (Airflow)│  │ (MLflow) │  │ (K8s/API) │  │      (web, tienda, app)
                         │   └──────────┘  └──────────┘  └───────────┘  │
   Analista BI     ────▶ │   ┌──────────┐  ┌──────────┐  ┌───────────┐  │
   (Looker/Metabase)     │   │ Warehouse│  │  Feature │  │Monitoring │  │ ───▶ Observabilidad
                         │   │ (BQ/Duck)│  │  Store   │  │ (NR/Graf) │  │      (New Relic)
                         │   └──────────┘  └──────────┘  └───────────┘  │
                         └─────────────────────────────────────────────┘
```

Actores:
- **Data Scientist** — consumidor principal del *paved road*. Interactúa vía `model.yaml` + PR.
- **Platform Engineer / SRE** — opera la plataforma, responde incidentes, gestiona capacidad y cumplimiento.
- **Analista de negocio** — consume métricas y predicciones vía BI.
- **Aplicaciones del retailer** — llaman a los endpoints de inferencia (recomendaciones en el PDP, forecast
  en planificación de inventario).

## 3. Vista de componentes (C4 nivel 2)

| Componente | Responsabilidad | Track FREE | Track PAID |
|---|---|---|---|
| **Ingesta / Warehouse** | Fuente de verdad analítica | DuckDB + Postgres | BigQuery |
| **Feature Store** | Features consistentes train/serve, online + offline | Feast (PG + Redis) | Feast sobre BigQuery + Bigtable |
| **Orquestador** | DAGs de entrenamiento, backfill, monitoreo, reentrenamiento | Airflow (compose) | Cloud Composer + MWAA |
| **Experiment Tracking + Registry** | Versiones, métricas, artefactos, *stages* (Staging/Prod) | MLflow + MinIO | Vertex AI Registry + SageMaker Registry |
| **Serving** | Exponer modelo como API HTTP/gRPC, autoscaling, canary | FastAPI + KServe en kind | KServe/Seldon en GKE+EKS |
| **Monitoring** | Latencia, errores, throughput, drift, data quality | Prometheus + Grafana + Evidently | New Relic APM + dashboards |
| **CI/CD** | Build, test, scan, deploy, promoción entre entornos | GitHub Actions | Standard Pipeline |
| **IaC** | Clúster, red, buckets, IAM, segmentación | Terraform (estado local) | Terraform + remote state |
| **Secretos** | Credenciales, tokens, claves | SOPS + sealed-secrets | Vault + Secret Manager |

## 4. Flujo de datos detallado

### 4.1 Entrenamiento (batch, orquestado por Airflow)

```
1. [Airflow DAG: train_<model>] se dispara (schedule o manual)
2. Extrae datos del warehouse (SQL idéntico en DuckDB/BigQuery via sqlglot)
3. Materializa features con Feast (point-in-time correct)
4. Entrena el modelo (código en models/<model>/train.py)
5. Evalúa contra el holdout y contra el modelo en Prod (champion/challenger)
6. Registra en MLflow: params, metrics, artefacto, firma, dataset hash
7. Si supera el umbral y al champion → promueve a 'Staging'
8. Gate de aprobación (manual o automático) → 'Production'
9. Dispara el pipeline de despliegue
```

### 4.2 Inferencia (según el modelo)

- **Recomendaciones** → *online, baja latencia*. Request del PDP → API lee features online (Redis) →
  modelo → top-N productos. SLO p99 < 150 ms.
- **Demanda** → *batch*. DAG diario genera forecast por SKU×tienda → escribe al warehouse → BI y
  planificación de inventario lo consumen.

### 4.3 Monitoreo y reentrenamiento

```
Inferencia ──▶ logs de predicción ──▶ Evidently/NR calcula drift (PSI, KS)
                                           │
                        drift > umbral  ───┤
                                           ▼
                             [Airflow DAG: monitor_<model>] abre incidente
                             y dispara train_<model> (reentrenamiento)
```

## 5. Despliegue dual-cloud

El mismo chart de Helm `platform/helm/atelier-model` se despliega en:

- **GKE** — clúster `nsk-barge` (alias GCP). Primario para cargas analíticas (cercanía a BigQuery).
- **EKS** — clúster `nsk-oxtail` (alias AWS). Primario para cargas de baja latencia / resiliencia multi-nube.

```
                       ┌──────────── GitOps / Standard Pipeline ────────────┐
                       │                                                    │
             ┌─────────▼─────────┐                        ┌─────────────────▼───┐
             │  GKE  (nsk-barge) │                        │   EKS (nsk-oxtail)  │
             │  ns: atelier-prod │                        │   ns: atelier-prod  │
             │  KServe + model   │                        │   KServe + model    │
             └─────────┬─────────┘                        └─────────┬───────────┘
                       │  New Relic APM + Prometheus (federado)      │
                       └────────────────────┬───────────────────────┘
                                             ▼
                                   Dashboards + Alerts
```

Namespaces y aislamiento:
- `atelier-system` — componentes de plataforma (controladores, registry proxy).
- `atelier-staging` / `atelier-prod` — cargas de modelos por entorno.
- Zona **PCI**: namespace aislado con NetworkPolicies default-deny; los modelos NO procesan PAN
  (número de tarjeta). Ver [ADR-0007](adr/0007-pci-and-compliance-boundaries.md).

## 6. Decisiones transversales

- **Contrato único de modelo** (`model.yaml`): declara nombre, tipo (realtime/batch), features, recursos,
  SLOs, propietario. Es la única interfaz que un DS necesita. Ver [`model-onboarding.md`](model-onboarding.md).
- **SQL portable**: todo el SQL se escribe una vez y se transpila (DuckDB ↔ BigQuery) para garantizar que
  el track free y el paid producen los mismos features (ADR-0004).
- **Promoción por *stages*** en el registro (None → Staging → Production → Archived), con aprobación y
  trazabilidad hacia un CR (ServiceNow en paid / plantilla en free).
- **Observabilidad como requisito de admisión**: ningún modelo se despliega sin métricas de latencia/errores
  y un monitor de drift configurado (ADR-0006).

## 7. Atributos de calidad (requisitos no funcionales)

| Atributo | Objetivo | Cómo se logra |
|---|---|---|
| Disponibilidad | 99.9% serving realtime | multi-nube, HPA, readiness probes, PDB |
| Latencia | p99 < 150 ms (recos) | features online en Redis, modelo ligero, autoscaling |
| Reproducibilidad | 100% | dataset hash + params + artefacto versionados en MLflow |
| Portabilidad | free↔paid sin cambiar código | backends tras interfaz, SQL transpilado, Helm único |
| Seguridad/PCI | segmentación + sin PAN en modelos | NetworkPolicies, Vault, zona PCI aislada |
| Trazabilidad | todo cambio ligado a un CR | gate de promoción + ServiceNow/plantilla |

Ver también: [`two-track-strategy.md`](two-track-strategy.md) · [`roadmap.md`](roadmap.md) · [`adr/`](adr/)
