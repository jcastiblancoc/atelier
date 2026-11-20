# Architecture Decision Records (ADR)

Registro de las decisiones de arquitectura relevantes de Atelier. Cada ADR captura contexto, decisión y
consecuencias. Formato ligero inspirado en Michael Nygard.

| ADR | Título | Estado |
|---|---|---|
| [0001](0001-platform-not-model.md) | Construir una plataforma, no un modelo | Aceptado |
| [0002](0002-free-paid-portability.md) | Portabilidad FREE↔PAID como propiedad de diseño | Aceptado |
| [0003](0003-dual-cloud-eks-gke.md) | Dual-cloud sobre Kubernetes (EKS + GKE) | Aceptado |
| [0004](0004-portable-sql-sqlglot.md) | SQL portable con sqlglot | Aceptado |
| [0005](0005-feature-store-feast.md) | Feature Store con Feast | Aceptado |
| [0006](0006-observability-otel-newrelic.md) | Observabilidad vía OpenTelemetry | Aceptado |
| [0007](0007-pci-and-compliance-boundaries.md) | Fronteras PCI y gobierno | Aceptado |

## ¿Cómo añadir un ADR?

1. Copia el formato de un ADR existente.
2. Numera secuencialmente (`000N-titulo-corto.md`).
3. Estado: Propuesto → Aceptado → (Deprecado | Reemplazado por 000X).
4. Añádelo a esta tabla.
