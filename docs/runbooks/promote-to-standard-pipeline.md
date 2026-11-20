# Runbook: migrar de GitHub Actions a Standard Pipeline

- **Cuándo:** al activar el track paid en la organización, el CI/CD pasa de GitHub Actions al pipeline
  interno (Standard Pipeline).
- **Objetivo:** mapeo 1:1 de stages sin perder ningún gate de calidad/seguridad.

## Mapeo de stages

| Stage en GitHub Actions (`.github/workflows/ci.yml`) | Equivalente en Standard Pipeline |
|---|---|
| `lint` (ruff, yamllint) | stage de linting |
| `test` (pytest) | stage de pruebas unitarias |
| `sql-equivalence` (DuckDB vs BigQuery) | stage de pruebas de datos |
| `scan-pan` (anti-PAN) | stage de compliance/seguridad |
| `build` (imagen OCI) | stage de build/publish de artefacto |
| `scan-image` (Trivy) | stage de escaneo de vulnerabilidades |
| `deploy-staging` (helm) | stage de deploy a pre-prod |
| `promote-prod` (gate + CR) | stage de aprobación + deploy a prod |

## Pasos

1. Crear el descriptor de Standard Pipeline reflejando los stages de arriba.
2. Mover secretos de GitHub a la gestión de secretos interna (Vault/Secret Manager).
3. Conectar el gate de promoción a **ServiceNow CR** (en vez de la plantilla de CR de git).
4. Mantener GitHub Actions en modo "solo PR checks" (lint+test) y delegar deploy/promote a Standard Pipeline.
5. Validar en un modelo de prueba (demand-forecast) antes de migrar recommendations.

## Verificación

- Un PR de prueba pasa todos los checks en Standard Pipeline.
- El deploy a staging y la promoción a prod funcionan con el CR ligado.
- Ningún gate de calidad/seguridad quedó sin equivalente.

## Rollback de la migración

Si Standard Pipeline falla, GitHub Actions sigue funcional (no se borra hasta validar). Se revierte
apuntando el deploy de nuevo a GitHub Actions.
