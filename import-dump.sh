#!/bin/bash
# ==============================================================================
# import-dump.sh — Importação de dump no Diário de Obras PROINFRA UFSM (DDO-UFSM)
# Restaura: Banco de dados PostgreSQL + Arquivos de mídia/anexos do MinIO
# Uso: ./import-dump.sh <caminho_do_arquivo.tar.gz> [-y|--yes]
#      make import-dump <caminho_do_arquivo.tar.gz>
#      make import-dump FILE=<caminho_do_arquivo.tar.gz>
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

# 2. Processa argumentos
INPUT_FILE=""
FORCE_YES=0

for arg in "$@"; do
  case "$arg" in
    -y|--yes|-f|--force)
      FORCE_YES=1
      ;;
    *)
      if [ -z "$INPUT_FILE" ]; then
        INPUT_FILE="$arg"
      fi
      ;;
  esac
done

if [ -n "$FORCE" ] && [ "$FORCE" = "1" ]; then
  FORCE_YES=1
fi

# 3. Validação do arquivo de entrada
if [ -z "$INPUT_FILE" ]; then
  log_error "Nenhum arquivo de dump informado."
  echo ""
  echo -e "${BOLD}Uso:${RESET}"
  echo -e "  ./import-dump.sh <arquivo.tar.gz>"
  echo -e "  make import-dump <arquivo.tar.gz>"
  echo -e "  make import-dump FILE=<arquivo.tar.gz>"
  echo ""
  if [ -d "dumps" ] && [ $(find dumps -name "*.tar.gz" 2>/dev/null | wc -l) -gt 0 ]; then
    echo -e "${BOLD}Arquivos disponíveis na pasta dumps/:${RESET}"
    for f in dumps/*.tar.gz; do
      [ -f "$f" ] && echo -e "  - ${CYAN}$f${RESET} ($(du -h "$f" | cut -f1))"
    done
    echo ""
  fi
  exit 1
fi

# Se não encontrou no caminho direto, tenta dentro de dumps/
if [ ! -f "$INPUT_FILE" ] && [ -f "dumps/$INPUT_FILE" ]; then
  INPUT_FILE="dumps/$INPUT_FILE"
fi

if [ ! -f "$INPUT_FILE" ]; then
  log_error "Arquivo de dump não encontrado: ${INPUT_FILE}"
  exit 1
fi

# Converte para caminho absoluto
INPUT_FILE_ABS="$(cd "$(dirname "$INPUT_FILE")" && pwd)/$(basename "$INPUT_FILE")"

# 4. Verifica containers em execução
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

echo -e "\n${BOLD}=== Importação de Dados DDO-UFSM ===${RESET}\n"
log_info "Arquivo de origem: ${BOLD}${INPUT_FILE}${RESET}"

# 5. Confirmação do usuário (se interativo)
if [ $FORCE_YES -eq 0 ] && [ -t 0 ]; then
  echo -e "\n${YELLOW}${BOLD}ATENÇÃO:${RESET} Esta operação irá ${RED}${BOLD}SOBRESCREVER${RESET} todos os dados existentes no banco (${DB_NAME}) e MinIO (${MINIO_BUCKET})."
  read -p "Deseja continuar com a importação? [s/N]: " CONFIRM
  case "$CONFIRM" in
    [sS]|[sS][iI][mM]|[yY]|[yY][eE][sS])
      ;;
    *)
      log_warn "Operação cancelada pelo usuário."
      exit 0
      ;;
  esac
fi

# 6. Extração em diretório temporário
TMP_DIR=$(mktemp -d -t ddo_import_XXXXXX)
trap 'rm -rf "$TMP_DIR"' EXIT

log_info "Extraindo pacote de dump..."
tar -xzf "$INPUT_FILE_ABS" -C "$TMP_DIR"

if [ ! -f "$TMP_DIR/database.sql" ]; then
  log_error "Pacote de dump inválido: arquivo database.sql não encontrado no pacote."
  exit 1
fi

# Exibe manifesto se existir
if [ -f "$TMP_DIR/manifest.json" ]; then
  log_info "Informações do dump:"
  cat "$TMP_DIR/manifest.json" | grep -E '"created_at"|"version"' || true
fi

# 7. Restaura banco de dados PostgreSQL
log_info "Restaurando banco de dados PostgreSQL (${DB_NAME})..."

# Encerra conexões ativas com o banco para permitir recriação limpa
docker compose exec -T db psql -U "$DB_USER" -d postgres -c "
  SELECT pg_terminate_backend(pid) 
  FROM pg_stat_activity 
  WHERE datname = '$DB_NAME' AND pid <> pg_backend_pid();
" >/dev/null 2>&1 || true

# Recria o banco de dados limpo
docker compose exec -T db psql -U "$DB_USER" -d postgres -c "DROP DATABASE IF EXISTS $DB_NAME;" >/dev/null 2>&1
docker compose exec -T db psql -U "$DB_USER" -d postgres -c "CREATE DATABASE $DB_NAME OWNER $DB_USER;" >/dev/null 2>&1

# Importa o arquivo SQL
if docker compose exec -T db psql -U "$DB_USER" -d "$DB_NAME" -q >/dev/null < "$TMP_DIR/database.sql"; then
  log_ok "Banco de dados restaurado com sucesso."
else
  log_error "Erro ao restaurar banco de dados PostgreSQL."
  exit 1
fi

# 8. Restaura arquivos no Storage (RustFS)
log_info "Restaurando arquivos no Storage (${STORAGE_SVC}, bucket: ${S3_BUCKET})..."

# Garante que o bucket exista
if [ -f "./create_bucket.sh" ]; then
  ./create_bucket.sh >/dev/null 2>&1 || true
fi

# Localiza diretório de arquivos no dump (suporta novo padrão s3_data ou legado minio_data)
STORAGE_SOURCE=""
for cand in "$TMP_DIR/s3_data/${S3_BUCKET}" "$TMP_DIR/minio_data/${S3_BUCKET}" "$TMP_DIR/s3_data" "$TMP_DIR/minio_data"; do
  if [ -d "$cand" ] && [ "$(ls -A "$cand" 2>/dev/null)" ]; then
    STORAGE_SOURCE="$cand"
    break
  fi
done

if [ -n "$STORAGE_SOURCE" ] && [ -d "$STORAGE_SOURCE" ]; then
  RESTORED_FILES=$(find "$STORAGE_SOURCE" -type f | wc -l)
  # Cria estrutura do bucket no storage
  docker compose exec -T "$STORAGE_SVC" sh -c "mkdir -p '/data/${S3_BUCKET}'" >/dev/null 2>&1 || true
  
  # Copia arquivos restaurados para o storage
  if docker compose cp "${STORAGE_SOURCE}/." "${STORAGE_SVC}:/data/${S3_BUCKET}/" >/dev/null 2>&1; then
    log_ok "Arquivos de storage restaurados com sucesso (${RESTORED_FILES} arquivos)."
  else
    log_warn "Aviso ao copiar arquivos para o storage."
  fi
else
  log_warn "Nenhum arquivo de mídia encontrado no dump para restauração."
fi

# 9. Reinicia backend e celery para limpar conexões e caches
log_info "Reiniciando serviços backend e celery para atualizar conexões..."
docker compose restart backend celery celery-beat >/dev/null 2>&1

echo ""
echo -e "${GREEN}${BOLD}✓ Importação concluída com sucesso!${RESET}"
echo -e "  Todos os dados do banco e arquivos foram restaurados."
echo ""
