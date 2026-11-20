# ADR-0006: Observabilidad vía OpenTelemetry (Prometheus → New Relic)

- Estado: Aceptado
- Fecha: 2026-11-20
- Decisores: Platform Engineering, SRE

## Contexto

La plataforma debe observarse en dos tracks: Prometheus/Grafana (free) y New Relic (paid). Si instrumentamos
el código contra un SDK concreto, cambiar de track implica reinstrumentar todo.

## Decisión

Todo el serving y los DAGs se instrumentan con **OpenTelemetry (OTLP)**, que es neutral. Un colector OTel
enruta la telemetría:
- Free → Prometheus (métricas) + Loki/Tempo opcional (logs/traces) + Grafana.
- Paid → endpoint OTLP de New Relic (`OTEL_EXPORTER_OTLP_ENDPOINT` + `NEW_RELIC_LICENSE_KEY`).

Cambiar de track = cambiar la variable del exportador. **Cero cambios de código.**

**Admisión obligatoria:** ningún modelo se despliega sin: (1) métricas RED (Rate, Errors, Duration),
(2) un monitor de drift (Evidently/NR), (3) alertas de SLO definidas como código. Esto es un *gate* en CI.

Los dashboards y alertas de New Relic se versionan como código en `monitoring/newrelic/` (JSON + NRQL),
listos para importar cuando se active el track paid.

## Consecuencias

- **+** Un solo esfuerzo de instrumentación sirve para ambos tracks.
- **+** Observabilidad es requisito de admisión → no hay modelos "ciegos" en prod.
- **−** Operar un colector OTel añade complejidad.
- **−** Las NRQL y los dashboards hay que mantenerlos alineados con las métricas emitidas.
