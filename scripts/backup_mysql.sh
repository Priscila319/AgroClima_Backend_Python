#!/usr/bin/env bash
# Backup lógico do MySQL de produção (Railway) do AgroClima.
#
# Por que existe:
#   - O Flyway versiona o SCHEMA (recria as tabelas a partir de db/migration/),
#     mas não os DADOS. Este script gera o dump dos dados.
#   - O Railway não oferece PITR (point-in-time recovery) no plano Hobby;
#     backups lógicos agendados são a rede de segurança.
#
# Uso (fora do repositório, ex.: cron do time ou estação segura):
#   export MYSQL_HOST=... MYSQL_PORT=3306 MYSQL_USER=agroclima MYSQL_PASSWORD=... MYSQL_DATABASE=agroclima
#   ./scripts/backup_mysql.sh /caminho/para/backups
#
# Retenção: apaga dumps mais antigos que RETENTION_DAYS (padrão 14) no diretório informado.
# Restauração (em um MySQL limpo, com o schema já criado pelo Flyway):
#   gunzip -c agroclima-2026-12-01T030000Z.sql.gz | mysql -h "$MYSQL_HOST" -P "$MYSQL_PORT" -u "$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"
#
# IMPORTANTE: o dump contém dados pessoais (telefones são cifrados com AES-256-GCM, mas
# e-mails e plantações não são). Guarde o diretório com permissões restritas (700)
# e NUNCA versione os .sql.gz. Este script não envia nada para fora da máquina.
set -euo pipefail

DEST_DIR="${1:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

: "${MYSQL_HOST:?defina MYSQL_HOST}"
: "${MYSQL_USER:?defina MYSQL_USER}"
: "${MYSQL_PASSWORD:?defina MYSQL_PASSWORD}"
: "${MYSQL_DATABASE:?defina MYSQL_DATABASE}"
MYSQL_PORT="${MYSQL_PORT:-3306}"

mkdir -p "$DEST_DIR"
chmod 700 "$DEST_DIR"

STAMP="$(date -u +%Y-%m-%dT%H%M%SZ)"
OUT="$DEST_DIR/${MYSQL_DATABASE}-${STAMP}.sql.gz"

echo "Gerando dump de $MYSQL_DATABASE em $OUT ..."
# MYSQL_PWD evita expor a senha na lista de processos.
MYSQL_PWD="$MYSQL_PASSWORD" mysqldump \
  --host="$MYSQL_HOST" --port="$MYSQL_PORT" --user="$MYSQL_USER" \
  --single-transaction --routines --triggers --events \
  --set-gtid-purged=OFF \
  "$MYSQL_DATABASE" | gzip -9 > "$OUT"
chmod 600 "$OUT"

echo "Dump concluído: $(du -h "$OUT" | cut -f1)"

find "$DEST_DIR" -name '*.sql.gz' -type f -mtime "+${RETENTION_DAYS}" -delete
echo "Retenção aplicada: dumps com mais de ${RETENTION_DAYS} dias foram removidos."
