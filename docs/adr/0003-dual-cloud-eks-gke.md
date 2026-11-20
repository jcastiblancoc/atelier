# ADR-0003: Dual-cloud sobre Kubernetes (EKS + GKE)

- Estado: Aceptado
- Fecha: 2026-11-20
- Decisores: Platform Engineering

## Contexto

Los retailers grandes operan en más de una nube por resiliencia, poder de negociación y requisitos de
distintos equipos. El entorno de referencia tiene dos clústeres: `nsk-oxtail` (EKS/AWS) y `nsk-barge`
(GKE/GCP). La plataforma debe ser **portable entre ambos** sin bifurcar el código.

## Decisión

Kubernetes es la capa de portabilidad. Toda carga de modelo se empaqueta en un **único chart de Helm**
(`platform/helm/atelier-model`) y se despliega en ambos clústeres con `values-gke.yaml` / `values-eks.yaml`.
Las diferencias de nube (ingress, storage class, node selectors, IAM/IRSA vs Workload Identity) se aíslan en
los values y en módulos de Terraform separados (`terraform/gcp`, `terraform/aws`).

Reparto de responsabilidades:
- **GKE (`nsk-barge`)** — primario para cargas analíticas/batch (cercanía a BigQuery).
- **EKS (`nsk-oxtail`)** — primario para serving de baja latencia y failover.

## Consecuencias

- **+** Resiliencia multi-nube y sin lock-in de serving.
- **+** Un solo artefacto (imagen + chart) para ambas nubes.
- **−** Doble IaC y doble gestión de identidad (IRSA en AWS, Workload Identity en GCP).
- **−** La observabilidad debe federarse entre nubes → se resuelve con New Relic (paid) o Prometheus
  federado (free).

## Notas de implementación

- Identidad de workloads: IRSA (EKS) y Workload Identity (GKE), nunca claves estáticas.
- Ingress: AWS Load Balancer Controller (EKS) y GCE Ingress / Gateway API (GKE).
- Las NetworkPolicies default-deny son idénticas en ambos (Cilium/Calico).
