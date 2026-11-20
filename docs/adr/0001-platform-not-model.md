# ADR-0001: Construir una plataforma, no un modelo

- Estado: Aceptado
- Fecha: 2026-11-20
- Decisores: Platform Engineering

## Contexto

El objetivo del proyecto es demostrar competencias de **MLOps Platform Engineering** en un contexto de
retail a gran escala. Existe la tentación de construir "el mejor modelo de recomendaciones". Eso demostraría
habilidades de ciencia de datos, no de ingeniería de plataforma.

## Decisión

Construimos una **plataforma self-service** cuyo producto es el *paved road* (camino pavimentado) para
llevar cualquier modelo a producción. Los dos modelos de referencia (recomendaciones, demanda) existen solo
para **demostrar** la plataforma, no son el fin.

El criterio de éxito es: *un científico de datos añade un modelo nuevo rellenando un `model.yaml` y abriendo
un PR, sin tocar infraestructura*.

## Consecuencias

- **+** Demuestra la competencia correcta para el rol (plataforma, no modelado).
- **+** Los modelos son intercambiables; la plataforma es el activo reutilizable.
- **−** Requiere más trabajo de abstracción (contratos, adaptadores) que un modelo puntual.
- **−** El valor es menos "visible" para audiencias no técnicas → se mitiga con demo y diagramas.
