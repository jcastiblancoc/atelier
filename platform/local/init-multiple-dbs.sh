#!/bin/bash
# Crea las bases de datos que necesitan los componentes de plataforma dentro
# del mismo Postgres compartido. Lo ejecuta Postgres una sola vez al inicializar
# el volumen (docker-entrypoint-initdb.d).
set -euo pipefail

for db in airflow mlflow metabase; do
  echo "  creando base de datos '$db'"
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    SELECT 'CREATE DATABASE $db'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$db')\gexec
EOSQL
done
echo "Bases de datos de plataforma listas: airflow, mlflow, metabase"
