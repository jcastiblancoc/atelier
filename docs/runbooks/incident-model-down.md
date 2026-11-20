# Runbook: endpoint de modelo caído o violando SLO

- **Síntoma:** alertas de error_rate alto, p99 por encima del SLO, o readiness probe fallando.
- **Impacto:** la app del retailer no recibe recomendaciones → degradación de experiencia / ventas.
- **Severidad:** SEV-2 (degradado) / SEV-1 (caído total en prod).

## 1. Triaje (primeros 5 minutos)

```bash
# ¿Qué pods están mal?
kubectl -n atelier-prod get pods -l app=recommendations
kubectl -n atelier-prod describe pod <pod>         # eventos: OOMKilled, CrashLoop, ImagePull

# ¿Qué dicen los logs?
kubectl -n atelier-prod logs <pod> --tail=200

# ¿Métricas RED? (free: Grafana / paid: New Relic)
#   - error_rate, p99_latency, request_rate
```

Decidir la causa probable:
- **OOMKilled** → el modelo pide más memoria que su límite → sube `resources.memory` en el `model.yaml`.
- **CrashLoopBackOff** → fallo al cargar el modelo → ¿artefacto de MLflow accesible? ¿versión correcta?
- **Latencia alta** → ¿feature store online (Redis) lento o caído? ¿HPA sin escalar?
- **ImagePullBackOff** → imagen no publicada o secret de registry mal.

## 2. Mitigación inmediata

Objetivo: restaurar servicio antes de buscar la causa raíz.

```bash
# Opción A: escalar si es saturación
kubectl -n atelier-prod scale deploy/recommendations --replicas=6

# Opción B: rollback a la versión anterior (ver rollback-model.md)
helm -n atelier-prod rollback recommendations

# Opción C: failover a la otra nube (dual-cloud)
#   mover tráfico de EKS (nsk-oxtail) a GKE (nsk-barge) en el balanceador global
```

## 3. Verificación

- `error_rate` vuelve bajo el umbral y p99 bajo el SLO durante 10 min.
- Readiness probes en verde; HPA estable.
- Confirmar con tráfico sintético: `make smoke-test`.

## 4. Postmortem (si fue SEV-1/2)

Abrir CR/incidente (ServiceNow en paid). Documentar: línea de tiempo, causa raíz, acción correctiva, acción
preventiva. Alimentar los hallazgos al runbook si faltaba un paso.
