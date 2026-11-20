# Runbook: rollback de un modelo

- **Síntoma:** una versión recién promovida degrada métricas de negocio o viola SLOs.
- **Impacto:** variable; rollback es la vía rápida y segura.
- **Severidad:** según impacto. El rollback en sí es de bajo riesgo (volvemos a algo ya probado).

## Por qué el rollback es barato en Atelier

Cada versión de modelo está **inmutablemente versionada** en MLflow (artefacto + firma + dataset hash) y cada
despliegue es una *release* de Helm. Volver atrás es determinista.

## Procedimiento

```bash
# 1. Ver el historial de releases
helm -n atelier-prod history recommendations

# 2. Rollback a la revisión anterior (o a una concreta)
helm -n atelier-prod rollback recommendations        # revisión anterior
helm -n atelier-prod rollback recommendations 7      # revisión específica

# 3. Alternativa a nivel de registro: re-promover la versión previa
#    En MLflow, mover el stage 'Production' de nuevo a la versión N-1.
```

## Dual-cloud

Hacer el rollback en **ambos** clústeres (GKE `nsk-barge` y EKS `nsk-oxtail`) para evitar servir versiones
distintas según la nube. Verificar que el balanceador global no deje tráfico en una versión huérfana.

## Verificación

- Métricas de negocio y SLOs vuelven a valores previos a la mala release.
- La versión activa en MLflow (`Production`) coincide con la desplegada en ambos clústeres.

## Seguimiento

Registrar en el CR qué versión se retiró y por qué. Abrir tarea para arreglar el challenger antes de
reintentar la promoción. No volver a promover la versión mala sin corregir la causa.
