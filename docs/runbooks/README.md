# Runbooks de operación

Procedimientos operativos de Atelier. Un runbook responde: *¿qué hago cuando pasa X?* en pasos concretos,
sin improvisar durante un incidente.

| Runbook | Cuándo usarlo |
|---|---|
| [incident-model-down.md](incident-model-down.md) | Un endpoint de modelo no responde o viola su SLO |
| [retrain-on-drift.md](retrain-on-drift.md) | Se detectó drift y hay que reentrenar/rollback |
| [rollback-model.md](rollback-model.md) | Hay que volver a la versión anterior de un modelo |
| [promote-to-standard-pipeline.md](promote-to-standard-pipeline.md) | Migrar de GitHub Actions a Standard Pipeline |
| [activate-paid-track.md](activate-paid-track.md) | Encender el track paid (GKE/EKS/BigQuery/New Relic) |

## Convenciones

- Cada runbook empieza con **síntoma**, **impacto** y **severidad**.
- Los pasos son copy-paste cuando se puede.
- Al final: **verificación** (cómo sé que se resolvió) y **postmortem** (si aplica).
