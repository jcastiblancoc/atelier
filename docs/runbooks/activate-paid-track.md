# Runbook: activar el track PAID (GKE + EKS + BigQuery + New Relic)

- **Cuándo:** hay presupuesto, o se quiere una demo en nube real (modo efímero).
- **Objetivo:** encender la nube sin reescribir código y, en modo demo, apagarla al terminar.

## Pre-requisitos

- `gcloud` y `aws` CLI autenticados (`gcloud auth login`, `aws configure`).
- Permisos para crear GKE/EKS, buckets, IAM.
- `terraform >= 1.6`, `kubectl`, `helm`.

> Si necesitas autenticarte, en esta sesión puedes escribir en el prompt:
> `! gcloud auth login` y `! aws sso login` para que la salida llegue aquí.

## 1. Provisionar infraestructura

```bash
# GCP: GKE (nsk-barge) + BigQuery + GCS + Workload Identity
cd platform/terraform/gcp
terraform init
terraform apply -var="project_id=$GCP_PROJECT"

# AWS: EKS (nsk-oxtail) + S3 + IRSA
cd ../aws
terraform init
terraform apply -var="region=us-west-2"
```

## 2. Conectar kubectl a ambos clústeres

```bash
gcloud container clusters get-credentials nsk-barge --region us-central1
aws eks update-kubeconfig --name nsk-oxtail --region us-west-2
kubectl config get-contexts        # deben aparecer ambos
```

## 3. Cambiar el perfil de backend

```bash
export ATELIER_PROFILE=cloud
export GCP_PROJECT=<tu-proyecto>
export NEW_RELIC_LICENSE_KEY=<tu-key>         # free tier: 100 GB/mes gratis
export OTEL_EXPORTER_OTLP_ENDPOINT=https://otlp.nr-data.net:4317
```

## 4. Desplegar en ambas nubes

```bash
# GKE
helm --kube-context gke_..._nsk-barge -n atelier-prod \
  upgrade --install recommendations platform/helm/atelier-model \
  -f platform/helm/atelier-model/values-gke.yaml

# EKS
helm --kube-context arn:...:cluster/nsk-oxtail -n atelier-prod \
  upgrade --install recommendations platform/helm/atelier-model \
  -f platform/helm/atelier-model/values-eks.yaml
```

## 5. Verificación

- El mismo modelo responde en GKE y EKS.
- New Relic recibe APM + métricas (buscar el servicio `recommendations`).
- BigQuery contiene los datasets de features y las predicciones batch.

## 6. Apagado (modo demo efímero — ¡importante para el coste!)

```bash
cd platform/terraform/aws && terraform destroy
cd ../gcp && terraform destroy
# Coste = horas de uso, no meses. Ver estimación en docs/two-track-strategy.md §5.
```
