# Runbook: reentrenamiento ante drift

- **Síntoma:** el DAG `monitor_<model>` reporta drift por encima del umbral (PSI > 0.2 o KS significativo).
- **Impacto:** las predicciones degradan silenciosamente (no hay error, pero empeora recall/precisión).
- **Severidad:** SEV-3 (degradación gradual) → SEV-2 si el impacto de negocio es medible.

## 1. Confirmar que el drift es real (no un falso positivo)

```bash
# Abrir el reporte de Evidently del día
open http://localhost:8085        # free
# paid: dashboard de drift en New Relic

# Preguntas:
#  - ¿El drift es en features de entrada (data drift) o en la relación X→y (concept drift)?
#  - ¿Coincide con un evento conocido? (Black Friday, cambio de catálogo, bug de ingesta)
#  - ¿La calidad de datos está OK o es un problema upstream? (revisar DAG de ingesta)
```

Si es un problema de datos upstream → **no reentrenar**, arreglar la ingesta primero (reentrenar con datos
malos empeora el modelo).

## 2. Disparar reentrenamiento

```bash
# Manual (Airflow UI o CLI)
airflow dags trigger train_recommendations

# El DAG: extrae datos frescos → materializa features → entrena →
# evalúa challenger vs champion → si mejora, promueve a Staging
```

## 3. Validar el challenger antes de producción

- Comparar métricas challenger vs champion en MLflow (recall@10, etc.).
- Revisar que no haya *data leakage* (métrica sospechosamente alta).
- Shadow/canary: servir el challenger al 5% del tráfico y comparar métricas de negocio.

## 4. Promover

- Aprobar el gate de promoción (ligado a CR).
- `Staging → Production` en el registro → despliegue automático.

## 5. Verificación

- El drift vuelve bajo umbral tras unos ciclos de inferencia.
- Métricas de negocio (CTR de recomendaciones, p.ej.) estables o mejores.

## Automatización

Este flujo está semi-automatizado: `monitor_<model>` puede disparar `train_<model>` automáticamente, pero la
**promoción a producción siempre requiere aprobación humana** (gate), por gobierno y PCI (ADR-0007).
