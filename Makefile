.PHONY: help up seed train deploy down logs clean test

DOCKER_COMPOSE := docker compose -f platform/local/docker-compose.yml
PYTHON := python3.11
VENV := .venv

help:
	@echo "Atelier MLOps Platform — Fase 0 (Track FREE, 100% local)"
	@echo ""
	@echo "Comandos disponibles:"
	@echo "  make up          Levanta toda la plataforma (Airflow, MLflow, MinIO, Postgres, Redis, Metabase)"
	@echo "  make seed        Carga datos sintéticos de retail en Postgres"
	@echo "  make train       Entrena los dos modelos de referencia (demanda, recomendaciones)"
	@echo "  make deploy      Despliega los modelos como servicios en Kubernetes (kind)"
	@echo "  make down        Detiene todos los servicios"
	@echo "  make logs        Muestra logs del docker-compose"
	@echo "  make test        Ejecuta tests unitarios del esquema"
	@echo "  make clean       Elimina volúmenes y datos persistentes"
	@echo ""
	@echo "Quickstart:"
	@echo "  $$ make up       # Espera ~1 min hasta que todos los servicios estén healthy"
	@echo "  $$ make seed     # Carga datos de prueba"
	@echo "  $$ make test     # Verifica esquema"
	@echo ""
	@echo "URLs de acceso (una vez que todo esté up):"
	@echo "  Airflow:   http://localhost:8080  (admin/admin)"
	@echo "  MLflow:    http://localhost:5500  (registry de modelos)"
	@echo "  MinIO:     http://localhost:9001  (almacén S3, atelier/atelier123)"
	@echo "  Metabase:  http://localhost:3000  (BI)"
	@echo "  Redis:     localhost:6379"
	@echo "  Postgres:  localhost:5432 (atelier/atelier)"

# ============================================================================
# UP: Levanta toda la plataforma local
# ============================================================================
up:
	@echo "🚀 Levantando plataforma Atelier (track FREE)..."
	$(DOCKER_COMPOSE) up -d
	@echo ""
	@echo "⏳ Esperando a que todos los servicios estén healthy..."
	@echo "   (Esto toma ~60 segundos en la primera ejecución)"
	@echo ""
	@sleep 10
	@until $(DOCKER_COMPOSE) ps | grep -q "healthy" && ! $(DOCKER_COMPOSE) ps | grep -q "starting"; do \
		sleep 5; \
		echo "   ⏳ Todavía levantando..."; \
	done
	@echo ""
	@echo "✅ Plataforma lista. Endpoints:"
	@echo "   Airflow:   http://localhost:8080  (admin/admin)"
	@echo "   MLflow:    http://localhost:5500"
	@echo "   MinIO:     http://localhost:9001  (atelier/atelier123)"
	@echo "   Metabase:  http://localhost:3000"
	@echo "   Postgres:  localhost:5432"
	@echo ""

# ============================================================================
# SEED: Carga datos sintéticos de retail
# ============================================================================
seed: .venv
	@echo "🌱 Cargando datos sintéticos de retail..."
	. $(VENV)/bin/activate && python scripts/generate_data.py
	@echo "✅ Datos cargados en Postgres (products, transactions, inventory, store_traffic)"

# ============================================================================
# TRAIN: Entrena modelos de Fase 1
# ============================================================================
train: .venv
	@echo "🤖 Entrenando modelo de demanda (Fase 1)..."
	. $(VENV)/bin/activate && python -m models.demand_forecast.train
	@echo "✅ Entrenamiento completado"
	@echo ""
	@echo "Resultados disponibles en:"
	@echo "   MLflow:    http://localhost:5500  (consulta experimento 'demand-forecast')"
	@echo "   Postgres:  tabla 'forecast_predictions'"

# ============================================================================
# PREDICT: Hace predicciones con el modelo entrenado
# ============================================================================
predict: .venv
	@echo "🔮 Haciendo predicciones (Fase 1)..."
	. $(VENV)/bin/activate && python -m models.demand_forecast.predict
	@echo "✅ Predicciones completadas"
	@echo ""
	@echo "Predicciones guardadas en:"
	@echo "   Postgres:  tabla 'forecast_predictions'""

# ============================================================================
# DEPLOY: Despliega modelos en Kubernetes (kind)
# ============================================================================
deploy:
	@echo "☸️  Desplegando modelos en Kubernetes (kind, Fase 2 — todavía no implementado)..."
	@echo "   Cuando Fase 2 esté lista, aquí irá:"
	@echo "   - Verificar que kind está corriendo"
	@echo "   - helm install atelier-recommendations ./platform/helm/atelier-model --values values-local.yaml"
	@echo "   - helm install atelier-demand-forecast ./platform/helm/atelier-model --values values-local.yaml"
	@echo ""
	@echo "   Para crear un clúster kind de prueba:"
	@echo "   $$ kind create cluster --name atelier"

# ============================================================================
# DOWN: Detiene todos los servicios
# ============================================================================
down:
	@echo "🛑 Deteniendo plataforma..."
	$(DOCKER_COMPOSE) down
	@echo "✅ Plataforma detenida"

# ============================================================================
# LOGS: Muestra logs del docker-compose
# ============================================================================
logs:
	$(DOCKER_COMPOSE) logs -f

# ============================================================================
# TEST: Ejecuta tests unitarios
# ============================================================================
test: .venv
	@echo "🧪 Ejecutando tests del esquema..."
	. $(VENV)/bin/activate && python -m unittest discover -s tests -p 'test_schema.py' -v
	@echo "✅ Tests completados"

# ============================================================================
# VENV: Crea entorno virtual de Python
# ============================================================================
.venv:
	@echo "📦 Creando entorno virtual Python..."
	$(PYTHON) -m venv $(VENV)
	. $(VENV)/bin/activate && pip install --upgrade pip setuptools
	. $(VENV)/bin/activate && pip install -r requirements.txt
	@echo "✅ Entorno virtual listo: source .venv/bin/activate"

# ============================================================================
# CLEAN: Elimina volúmenes y datos persistentes (⚠️ DESTRUCTIVO)
# ============================================================================
clean:
	@echo "🗑️  ADVERTENCIA: Esto eliminará TODOS los datos persistentes de los contenedores."
	@echo "   Presiona Ctrl+C en los próximos 5 segundos para cancelar..."
	@sleep 5
	@echo ""
	@echo "Eliminando volúmenes y datos..."
	$(DOCKER_COMPOSE) down -v
	rm -rf data/atelier.duckdb
	@echo "✅ Limpieza completada"

# ============================================================================
# SHELL: Abre bash en el contenedor de Airflow
# ============================================================================
shell-airflow:
	$(DOCKER_COMPOSE) exec airflow-webserver bash

# ============================================================================
# DB: Accede directamente a Postgres
# ============================================================================
db:
	$(DOCKER_COMPOSE) exec postgres psql -U atelier -d atelier

# ============================================================================
# STATUS: Muestra estado de los servicios
# ============================================================================
status:
	@echo "Estado de los servicios:"
	$(DOCKER_COMPOSE) ps
