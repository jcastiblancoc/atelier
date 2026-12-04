# Atelier — Plataforma MLOps self-service para retail

> **Atelier** es una plataforma MLOps *self-service* y *dual-cloud* que permite a un equipo de ciencia de
> datos llevar un modelo desde el notebook hasta producción (entrenar → registrar → desplegar → monitorear →
> reentrenar) sin tocar infraestructura. Se demuestra hospedando **dos modelos de referencia de retail**:
> un motor de **recomendaciones en tiempo real** y un **pronóstico de demanda por SKU/tienda**.

Este repositorio es un proyecto de portafolio diseñado para demostrar competencias de **MLOps Platform
Engineering** equivalentes a las de un entorno de retail a gran escala (tipo Nordstrom): Kubernetes
dual-cloud, Airflow, almacén analítico, feature store, registro de modelos, serving sobre K8s,
observabilidad, CI/CD y gobierno (cumplimiento PCI, gestión de cambios).

---

## ✍️ ¿Por qué se llama "Atelier"?

**Atelier** (se pronuncia *a-te-lié*) es una palabra francesa que significa **taller de un artista o de un
modista** — el lugar donde se diseña y se confecciona la alta costura. El nombre se eligió por tres razones:

1. **Encaja con el dominio (moda/retail).** El proyecto imita el stack de un retailer de moda. Un *atelier*
   es exactamente donde se crea la moda: conecta el nombre con el negocio que la plataforma sirve.
2. **Describe lo que ES la plataforma.** Un atelier no fabrica **un** vestido: es el **taller** donde
   cualquier diseñador entra a confeccionar el suyo con las mismas herramientas, patrones y maquinaria. Esta
   plataforma no sirve **un** modelo: es el taller donde cualquier científico de datos entra a llevar el suyo
   a producción con las mismas herramientas (el *paved road*). Esa es la idea central (ver
   [ADR-0001](docs/adr/0001-platform-not-model.md): "una plataforma, no un modelo").
3. **Transmite oficio y cuidado.** La alta costura se asocia a precisión, calidad y hechura a medida — los
   mismos valores que una buena plataforma MLOps: reproducibilidad, observabilidad y cumplimiento, no
   improvisación.

> En una frase: **Atelier es el taller donde los modelos se confeccionan con oficio y salen listos para
> vestir producción.**

---

## 🎯 La idea clave: arquitectura de doble vía (free hoy / paid mañana)

No hay presupuesto para plataformas de pago, pero **no se obvian**: quedan **diseñadas, configuradas y
documentadas** para activarse con un cambio de variable cuando haya presupuesto. Cada capacidad tiene una
implementación OSS que corre gratis en local **y** su equivalente gestionado de pago, detrás de la misma
interfaz.

| Capacidad | 🟢 Track FREE (corre hoy, local/OSS) | 💳 Track PAID (diseñado, se activa con presupuesto) |
|---|---|---|
| Orquestación | Apache Airflow en `docker-compose` | Cloud Composer (GCP) + MWAA (AWS) |
| Almacén analítico | DuckDB + Postgres | **BigQuery** |
| Feature store | Feast (Postgres offline + Redis online) | Feast sobre BigQuery + Vertex / Bigtable |
| Tracking + registro de modelos | MLflow (local, backend Postgres + MinIO) | Vertex AI Model Registry + SageMaker Model Registry |
| Serving | FastAPI + KServe sobre `kind` | KServe/Seldon en **GKE** + **EKS**, Vertex/SageMaker Endpoints |
| Clúster de cómputo | `kind` / `minikube` | **GKE (`nsk-barge`)** + **EKS (`nsk-oxtail`)** |
| CI/CD | GitHub Actions | **Standard Pipeline** (interno) |
| IaC | Terraform con estado local | Terraform + remote state (GCS / S3 + DynamoDB lock) |
| Observabilidad | Prometheus + Grafana + Evidently | **New Relic** (APM, dashboards, alerts) |
| Almacén de objetos | MinIO (S3 compatible) | GCS + S3 |
| Secretos | SOPS + sealed-secrets | HashiCorp Vault + Secret Manager / AWS Secrets Manager |
| BI / consumo | Metabase | **Looker / LookML + Tableau** |
| Gestión de cambios | PR de Git + plantilla CR | **ServiceNow** CR + Jira/Confluence |

> **Regla de oro:** el código de los modelos y los DAGs **no cambian** al pasar de free a paid. Solo cambian
> variables de entorno y backends (ver [`docs/two-track-strategy.md`](docs/two-track-strategy.md)). Esto es
> precisamente lo que demuestra madurez de *plataforma*: la portabilidad es un rasgo de diseño, no un parche.

---

## 🏗️ ¿Qué demuestra este proyecto?

1. **Ingeniería de plataforma**, no un solo modelo. Lo valioso es el *paved road*: un científico de datos
   añade un modelo nuevo rellenando un `model.yaml` y la plataforma se encarga del resto.
2. **Dual-cloud real** (AWS + GCP), que es la realidad de muchos retailers. Mismo chart de Helm, dos nubes.
3. **Portabilidad free↔paid** como decisión de arquitectura explícita (ADR-0002).
4. **Cumplimiento desde el diseño**: segmentación PCI, gestión de secretos, trazabilidad de cambios,
   gobierno de datos (ver [ADR-0007](docs/adr/0007-pci-and-compliance-boundaries.md)).
5. **El ciclo MLOps completo**: datos → features → entrenamiento → registro → despliegue → monitoreo →
   detección de drift → reentrenamiento automático.

---

## 📁 Estructura del repo

```
atelier-mlops-platform/
├── README.md                     ← estás aquí
├── Makefile                      ← `make up`, `make seed`, `make train`, `make deploy`, `make down`
├── docs/
│   ├── architecture.md           ← arquitectura C4, flujo de datos, componentes
│   ├── two-track-strategy.md     ← cómo se activa el track de pago (el corazón del proyecto)
│   ├── roadmap.md                ← fases y milestones
│   ├── model-onboarding.md       ← cómo un DS añade un modelo nuevo (self-service)
│   ├── adr/                      ← Architecture Decision Records
│   └── runbooks/                 ← operación: incidentes, reentrenamiento, rollback
├── platform/
│   ├── local/docker-compose.yml  ← TODO el track free levanta con un comando
│   ├── helm/atelier-model/       ← chart genérico para servir cualquier modelo
│   └── terraform/{gcp,aws}/      ← IaC del track paid (GKE/EKS, buckets, IAM)
├── pipelines/airflow/dags/       ← DAGs de entrenamiento y monitoreo
├── models/
│   ├── recommendations/          ← modelo de referencia 1 (tiempo real)
│   └── demand-forecast/          ← modelo de referencia 2 (batch)
├── serving/                      ← API de inferencia (FastAPI) empaquetada en Helm
├── monitoring/                   ← Prometheus, Grafana, Evidently (drift)
└── .github/workflows/            ← CI/CD track free (espejo de Standard Pipeline)
```

---

## 🚀 Quickstart (track FREE — 100% gratis, en tu portátil)

Requisitos: Docker, `kind` o `minikube`, `kubectl`, `helm`, `make`, Python 3.11.

Para trabajar en el esquema de datos local (M2), instala sus dependencias en un entorno aislado:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p 'test_schema.py' -v
```

El esquema de `products`, `transactions`, `inventory` y `store_traffic` está definido en
`pipelines/schema.py`; todavía no crea una base de datos persistente ni carga datos. El resto del
quickstart describe objetivos de las fases siguientes.

```bash
# 1. Levanta toda la plataforma local (Airflow, MLflow, MinIO, Postgres, Redis, Feast, Metabase)
make up

# 2. Carga datos sintéticos de retail (transacciones, catálogo, inventario)
make seed

# 3. Entrena y registra los dos modelos de referencia en MLflow
make train

# 4. Despliega los modelos como servicios de inferencia en el clúster kind
make deploy

# 5. Lanza tráfico de prueba y abre Grafana + Evidently para ver métricas y drift
make smoke-test
```

Luego:
- Airflow → http://localhost:8080
- MLflow → http://localhost:5000
- Grafana → http://localhost:3000
- Evidently (drift) → http://localhost:8085
- API de inferencia → http://localhost:8000/docs

## 💳 Activar el track PAID (cuando haya presupuesto)

No hay que reescribir nada. Ver la guía paso a paso en
[`docs/two-track-strategy.md`](docs/two-track-strategy.md). Resumen:

```bash
# Provisiona GKE (nsk-barge) y EKS (nsk-oxtail) + buckets + IAM
cd platform/terraform/gcp && terraform apply
cd platform/terraform/aws && terraform apply

# Cambia el perfil de backend a 'cloud' (BigQuery, GCS/S3, New Relic, Vertex registry)
export ATELIER_PROFILE=cloud
make deploy-cloud
```

---

## 📚 Por dónde seguir leyendo

| Si quieres entender… | Lee |
|---|---|
| **Cómo construir esto paso a paso (empieza aquí)** | [`docs/build-guide.md`](docs/build-guide.md) |
| El diseño completo y por qué | [`docs/architecture.md`](docs/architecture.md) |
| Cómo se activa lo de pago | [`docs/two-track-strategy.md`](docs/two-track-strategy.md) |
| Las decisiones de arquitectura | [`docs/adr/`](docs/adr/) |
| Cómo se opera en producción | [`docs/runbooks/`](docs/runbooks/) |
| Cómo un DS sube un modelo | [`docs/model-onboarding.md`](docs/model-onboarding.md) |
| El plan por fases | [`docs/roadmap.md`](docs/roadmap.md) |

> 💡 **¿Primera vez?** Abre [`docs/build-guide.md`](docs/build-guide.md): es la guía de obra módulo a módulo
> (M0 → M14), donde cada módulo termina una feature funcionando y explica *qué hacer, cómo verificarlo y por
> qué va en ese orden*.
