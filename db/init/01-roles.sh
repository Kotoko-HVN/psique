#!/bin/sh
# Roda só no primeiro boot do Postgres (volume vazio).
# Cria o usuário restrito da aplicação e o banco de testes.
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<SQL
CREATE ROLE psique_app LOGIN PASSWORD '${APP_DB_PASSWORD}';
CREATE DATABASE psique_test OWNER ${POSTGRES_USER};
SQL
