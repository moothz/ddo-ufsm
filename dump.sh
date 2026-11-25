#!/bin/bash
# ==============================================================================
# dump.sh — Exportação completa do Diário de Obras PROINFRA UFSM (DDO-UFSM)
# Exporta: Banco de dados PostgreSQL + Arquivos de mídia/anexos do MinIO
# Uso: ./dump.sh [caminho_do_arquivo.tar.gz]
#      make dump [FILE=caminho_do_arquivo.tar.gz]
# ==============================================================================
set -e

GREEN="\033[0;32m"
RED="\033[0;31m"
YELLOW="\033[0;33m"
CYAN="\033[0;36m"
BOLD="\033[1m"
RESET="\033[0m"

log_info()  { echo -e "${CYAN}[INFO]${RESET} $1"; }
log_ok()    { echo -e "${GREEN}[OK]${RESET} $1"; }
log_warn()  { echo -e "${YELLOW}[AVISO]${RESET} $1"; }
log_error() { echo -e "${RED}[ERRO]${RESET} $1"; }

# 1. Carrega variáveis de ambiente (.env)
if [ -f .env ]; then
  set -a
  source .env 2>/dev/null || true
  set +a
fi

DB_NAME="${DB_NAME:-ddo_ufsm}"
DB_USER="${DB_USER:-ddo_user}"
S3_BUCKET="${S3_STORAGE_BUCKET:-${STORAGE_BUCKET:-${MINIO_BUCKET:-ddo-ufsm}}}"

# Suporte à flag --remote
UPLOAD_REMOTE=0
OUTPUT_FILE=""

for arg in "$@"; do
  case "$arg" in
    --remote|-r)
      UPLOAD_REMOTE=1
      ;;
    *)
      if [ -z "$OUTPUT_FILE" ]; then
        OUTPUT_FILE="$arg"
      fi
      ;;
  esac
done

if [ "${REMOTE_BACKUP_ENABLED,,}" = "true" ] || [ "${REMOTE_BACKUP_ENABLED}" = "1" ]; then
  if [ -n "${REMOTE_BACKUP_S3_BUCKET}" ] && [ -n "${REMOTE_BACKUP_S3_ENDPOINT}" ]; then
    UPLOAD_REMOTE=1
  else
    log_warn "REMOTE_BACKUP_ENABLED=True, mas REMOTE_BACKUP_S3_BUCKET/ENDPOINT não definidos no .env — mantendo apenas backup local."
  fi
fi

# 2. Verifica se containers necessários estão rodando
if ! docker compose ps db 2>/dev/null | grep -q "running\|Up"; then
  log_error "Container do banco de dados (db) não está em execução."
  echo "Inicie o sistema com: make up"
  exit 1
fi

STORAGE_SVC="minio"
if docker compose ps rustfs 2>/dev/null | grep -q "running\|Up"; then
  STORAGE_SVC="rustfs"
elif ! docker compose ps minio 2>/dev/null | grep -q "running\|Up"; then
  log_error "Nenhum container de storage (rustfs ou minio) está em execução."
  echo "Inicie o sistema com: make up"
  exit 1
fi

# 3. Define diretório e nome do arquivo de saída
if [ -z "$OUTPUT_FILE" ]; then
  mkdir -p dumps
  TIMESTAMP=$(date +%Y%m%d_%H%M%S)
  OUTPUT_FILE="dumps/ddo_dump_${TIMESTAMP}.tar.gz"
else
  # Garante diretório pai se especificado
  OUT_DIR=$(dirname "$OUTPUT_FILE")
  [ -n "$OUT_DIR" ] && mkdir -p "$OUT_DIR"
  case "$OUTPUT_FILE" in
    *.tar.gz|*.tgz) ;;
    *) OUTPUT_FILE="${OUTPUT_FILE}.tar.gz" ;;
  esac
fi

# Converte OUTPUT_FILE para caminho absoluto se necessário para tar
OUTPUT_FILE_ABS="$(cd "$(dirname "$OUTPUT_FILE")" && pwd)/$(basename "$OUTPUT_FILE")"

echo -e "\n${BOLD}=== Exportação de Dados DDO-UFSM (Dump) ===${RESET}\n"
log_info "Destino: ${BOLD}${OUTPUT_FILE}${RESET}"

# 4. Cria diretório temporário para agrupar arquivos
TMP_DIR=$(mktemp -d -t ddo_dump_XXXXXX)
trap 'rm -rf "$TMP_DIR"' EXIT

# 5. Exporta banco de dados PostgreSQL
log_info "Exportando banco de dados PostgreSQL (${DB_NAME})..."
if docker compose exec -T db pg_dump -U "$DB_USER" -d "$DB_NAME" --clean --if-exists --no-owner --no-privileges > "$TMP_DIR/database.sql"; then
  DB_SIZE=$(du -h "$TMP_DIR/database.sql" | cut -f1)
  log_ok "Banco de dados exportado com sucesso (${DB_SIZE})."
else
  log_error "Falha ao exportar banco de dados."
  exit 1
fi

# 6. Exporta arquivos do Storage (RustFS)
log_info "Exportando arquivos do Storage (${STORAGE_SVC}, bucket: ${S3_BUCKET})..."
mkdir -p "$TMP_DIR/s3_data"

# Verifica se o diretório do bucket existe no container
if docker compose exec -T "$STORAGE_SVC" sh -c "[ -d '/data/${S3_BUCKET}' ]" 2>/dev/null; then
  # Copia arquivos do bucket para o diretório temporário
  if docker compose cp "${STORAGE_SVC}:/data/${S3_BUCKET}" "$TMP_DIR/s3_data/" >/dev/null 2>&1; then
    STORAGE_COUNT=$(find "$TMP_DIR/s3_data" -type f | wc -l)
    STORAGE_SIZE=$(du -sh "$TMP_DIR/s3_data" | cut -f1)
    log_ok "Arquivos de storage exportados com sucesso (${STORAGE_COUNT} arquivos, ${STORAGE_SIZE})."
  else
    log_warn "Não foi possível copiar os arquivos do bucket via docker cp. Prosseguindo apenas com dados disponíveis."
  fi
else
  log_warn "Diretório do bucket /data/${S3_BUCKET} não encontrado no ${STORAGE_SVC}. Criando backup sem arquivos de mídia."
fi

# 7. Gera manifesto com metadados
cat <<EOF > "$TMP_DIR/manifest.json"
{
  "app": "ddo-ufsm",
  "version": "1.0",
  "created_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "storage_service": "$STORAGE_SVC",
  "database": {
    "name": "$DB_NAME",
    "user": "$DB_USER"
  },
  "storage": {
    "bucket": "$S3_BUCKET"
  }
}
EOF

# 8. Compacta tudo em um único arquivo .tar.gz
log_info "Compactando pacote final em ${OUTPUT_FILE}..."
tar -czf "$OUTPUT_FILE_ABS" -C "$TMP_DIR" database.sql s3_data manifest.json

FINAL_SIZE=$(du -h "$OUTPUT_FILE_ABS" | cut -f1)

echo ""
echo -e "${GREEN}${BOLD}✓ Dump local gerado com sucesso!${RESET}"
echo -e "  Arquivo: ${CYAN}${OUTPUT_FILE}${RESET}"
echo -e "  Tamanho: ${BOLD}${FINAL_SIZE}${RESET}\n"

# 9. Retenção local de backups (7 dias padrão)
LOCAL_RETENTION="${LOCAL_BACKUP_RETENTION_DAYS:-7}"
if [ "$LOCAL_RETENTION" -gt 0 ] && [ -d "dumps" ]; then
  log_info "Aplicando política de retenção local (${LOCAL_RETENTION} dias)..."
  find dumps/ -name "ddo_dump_*.tar.gz" -type f -mtime "+${LOCAL_RETENTION}" -delete 2>/dev/null || true
fi

# 10. Envio para S3 remoto (Backblaze B2 / Cloudflare R2), se habilitado ou requisitado via flag
if [ "$UPLOAD_REMOTE" -eq 1 ]; then
  log_info "Iniciando upload para o bucket S3 remoto configurado no .env..."
  DUMP_BASENAME=$(basename "$OUTPUT_FILE")
  if docker compose exec -T backend python manage.py backup_to_s3 --file "/app/dumps/${DUMP_BASENAME}" --retention-days 7; then
    log_ok "Backup remoto finalizado com sucesso no S3!"
  else
    log_error "Falha no envio do backup para o S3 remoto."
    exit 1
  fi
fi

echo -e "${BOLD}Como transferir e restaurar no servidor remoto:${RESET}"
echo -e "  1. Copie o arquivo para o servidor remoto:"
echo -e "     ${CYAN}scp ${OUTPUT_FILE} usuario@servidor:/caminho/ddo-ufsm/${RESET}"
echo -e "  2. No servidor remoto, execute:"
echo -e "     ${CYAN}make import-dump $(basename "$OUTPUT_FILE")${RESET}"
echo ""
