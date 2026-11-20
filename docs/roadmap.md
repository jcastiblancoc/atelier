# Roadmap de Atelier

El proyecto se construye en fases incrementales. Cada fase deja algo **funcionando end-to-end** (vertical
slice), no componentes sueltos. Esto permite demostrar valor desde la fase 1 y aprender de junior a mid
construyendo capa por capa.

## Fase 0 — Fundaciones (base del repo)
**Meta:** el repo levanta en local con un comando.
- [x] Estructura de repo, README, estrategia de doble vía, ADRs.
- [x] `docker-compose` con Airflow, Postgres, MinIO, Redis, MLflow, Metabase.
- [x] `Makefile` con `up/seed/train/deploy/down`.
- [x] Generador de datos sintéticos de retail (catálogo, transacciones, inventario).

**Entregable:** `make up && make seed` funciona. **Demuestra:** Docker, orquestación local, datos.

## Fase 1 — Primer modelo end-to-end (demanda, batch)
**Meta:** un modelo entrena, se registra y produce predicciones batch.
- [ ] `models/demand-forecast/train.py` leyendo del warehouse vía adaptador.
- [ ] Registro en MLflow con params, metrics, firma y dataset hash.
- [ ] DAG `train_demand_forecast` en Airflow.
- [ ] Salida escrita al warehouse; dashboard en Metabase.

**Entregable:** forecast diario visible en BI. **Demuestra:** Airflow, MLflow, SQL portable, feature eng.

## Fase 2 — Serving en tiempo real (recomendaciones)
**Meta:** un modelo se sirve como API sobre Kubernetes.
- [ ] `models/recommendations/{train,predict}.py` + feature views en Feast (Redis online).
- [ ] API FastAPI instrumentada con OpenTelemetry.
- [ ] Chart `atelier-model` desplegado en `kind` con `values-local.yaml`.
- [ ] HPA, readiness/liveness probes, carga de modelo desde MLflow.

**Entregable:** `POST /recommendations` responde top-N con p99 < 150 ms en local.
**Demuestra:** Kubernetes, Helm, KServe/FastAPI, feature store online, SLOs.

## Fase 3 — Observabilidad y drift
**Meta:** nada se despliega "a ciegas".
- [ ] Métricas RED en Prometheus + dashboards Grafana.
- [ ] Evidently calculando drift (PSI/KS) sobre logs de predicción.
- [ ] DAG `monitor_<model>` que abre incidente y dispara reentrenamiento ante drift.
- [ ] Dashboards y alertas New Relic como código (para el track paid).

**Entregable:** se inyecta drift sintético y la plataforma lo detecta y reentrena.
**Demuestra:** observabilidad, SRE, detección de drift, automatización.

## Fase 4 — CI/CD y gates de calidad
**Meta:** promoción automática con puertas de calidad.
- [ ] GitHub Actions: lint, test, build, scan (Trivy), equivalencia SQL, escaneo anti-PAN.
- [ ] Gate de admisión: sin métricas+drift+alertas, no hay deploy.
- [ ] Promoción Staging → Production con aprobación y ligada a CR.
- [ ] Runbook de migración a Standard Pipeline.

**Entregable:** un PR verde despliega a staging automáticamente. **Demuestra:** CI/CD, calidad, seguridad.

## Fase 5 — Activación dual-cloud (track paid, modo demo)
**Meta:** demostrar la portabilidad a nube real, de forma efímera y barata.
- [ ] `terraform/gcp` (GKE `nsk-barge`, BigQuery, GCS, Workload Identity).
- [ ] `terraform/aws` (EKS `nsk-oxtail`, S3, IRSA).
- [ ] Deploy del mismo chart en ambas nubes con `values-gke/eks`.
- [ ] New Relic recibiendo telemetría vía OTLP.
- [ ] `terraform destroy` tras la demo (coste de horas, no meses).

**Entregable:** el mismo modelo corriendo en GKE y EKS a la vez, observado en New Relic.
**Demuestra:** dual-cloud, Terraform, IAM cloud, control de coste.

## Fase 6 — Gobierno, BI y documentación final
**Meta:** cerrar el círculo de madurez de plataforma.
- [ ] Catálogo de datos con clasificación y propietarios.
- [ ] Modelo LookML + dashboard Tableau (definidos, para activar con Looker).
- [ ] Runbooks completos (incidente, rollback, reentrenamiento, onboarding).
- [ ] Documento de arquitectura final + diagrama C4 renderizado + video demo.

**Entregable:** paquete de portafolio listo para presentar. **Demuestra:** gobierno, comunicación, cierre.

---

## Orden recomendado de aprendizaje (junior → mid)

Fases 0-1 enseñan **datos + orquestación**. Fase 2 enseña **Kubernetes** (la pieza más valiosa y difícil).
Fase 3 enseña **SRE/observabilidad**. Fase 4 enseña **CI/CD y seguridad**. Fase 5 enseña **cloud real**. No
saltar fases: cada una depende de la anterior. Dedica más tiempo a la Fase 2 — es donde está el mayor salto.
