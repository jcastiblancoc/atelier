# ADR-0002: Portabilidad FREE↔PAID como propiedad de diseño

- Estado: Aceptado
- Fecha: 2026-11-20
- Decisores: Platform Engineering

## Contexto

No hay presupuesto para plataformas gestionadas de pago (BigQuery, GKE/EKS, Vertex, New Relic). Pero el
proyecto debe demostrar que se saben usar. Dos opciones malas:
1. Ignorar las plataformas de pago → no se demuestra competencia cloud.
2. Hardcodear contra una nube → se gasta dinero y se crea *vendor lock-in*.

## Decisión

Toda capacidad tiene **dos implementaciones tras una misma interfaz**: una OSS/local (free) y una gestionada
(paid). El track activo se elige con `ATELIER_PROFILE` y archivos `values-*.yaml`. La IaC del track paid
queda escrita y comentada, lista para `terraform apply`.

Mecanismos: variables de entorno, adaptadores (strategy pattern), y SQL transpilado con `sqlglot`.

## Consecuencias

- **+** Coste cero hoy; activación paid en minutos cuando haya presupuesto.
- **+** Demuestra aislamiento de proveedor y control de coste (competencia senior de plataforma).
- **+** Permite "modo demo efímero" (apply → demo → destroy) por unas pocas horas de coste.
- **−** Obliga a disciplina: prohibido importar SDKs de nube directamente en código de modelos.
- **−** El SQL debe mantenerse en un subconjunto transpilable (sin funciones propietarias) → ADR-0004.

## Alternativas descartadas

- **Solo free**: no demuestra cloud. Descartado.
- **Solo paid con free tier**: consume presupuesto y caduca. Descartado.
- **Abstracción total tipo "cloud agnostic framework"**: sobre-ingeniería. Usamos abstracción mínima y
  pragmática, solo en los puntos de integración.
