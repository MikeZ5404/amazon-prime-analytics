#!/bin/bash
set -euo pipefail
for db in airflow mlflow metastore; do
  case "$db" in
    airflow) password="$AIRFLOW_DB_PASSWORD";;
    mlflow) password="$MLFLOW_DB_PASSWORD";;
    metastore) password="$HIVE_DB_PASSWORD";;
  esac
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=role="$db" --set=password="$password" <<'SQL'
CREATE USER :"role" WITH PASSWORD :'password';
CREATE DATABASE :"role" OWNER :"role";
SQL
done

