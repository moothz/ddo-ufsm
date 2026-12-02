#!/bin/bash
# check.sh — Verificação pré-deploy do Diário de Obras PROINFRA UFSM
# Uso: ./check.sh               → apenas verifica integridade
#      ./check.sh run           → verifica e faz rebuild total dos containers
#      ./check.sh frontend (fe) → verifica e faz rebuild apenas do frontend + restart nginx
#      ./check.sh backend (be)  → verifica e faz rebuild apenas do backend + celery
#      ./check.sh dev           → verifica e sobe o ambiente de desenvolvimento local
set -e

GREEN="\033[0;32m"; RED="\033[0;31m"; YELLOW="\033[0;33m"; BOLD="\033[1m"; CYAN="\033[0;36m"; RESET="\033[0m"
ERRORS=0
WARNS=0

ok()   { echo -e "${GREEN}[OK]${RESET} $1"; }
warn() { echo -e "${YELLOW}[WARN]${RESET} $1"; WARNS=$((WARNS+1)); }
fail() { echo -e "${RED}[FAIL]${RESET} $1"; ERRORS=$((ERRORS+1)); }

echo -e "${BOLD}=== Verificação pré-deploy DDO ===${RESET}\n"

# 1. .env existe?
if [ -f .env ]; then
  ok ".env encontrado"
else
  fail ".env não encontrado — rode 'make setup' ou copie .env.example e configure"
fi

# 2. Sintaxe Python (rápida, sem containers)
echo "Verificando sintaxe Python..."
TMP_PYC=$(mktemp -d)
if PYTHONPYCACHEPREFIX="$TMP_PYC" find backend -name "*.py" -not -path "*/__pycache__/*" -exec python3 -m py_compile {} +; then
  rm -rf "$TMP_PYC"
  ok "Sintaxe Python OK"
else
  rm -rf "$TMP_PYC"
  fail "Erro de sintaxe Python encontrado"
fi

# 3. requirements.txt
[ -f backend/requirements.txt ] && ok "requirements.txt encontrado" || fail "backend/requirements.txt ausente"

# 4. Variáveis obrigatórias
if [ -f .env ]; then
  set -a
  source .env 2>/dev/null || true
  set +a
fi
S3_EP="${S3_STORAGE_ENDPOINT:-${STORAGE_ENDPOINT:-$MINIO_ENDPOINT}}"
S3_AK="${S3_STORAGE_ACCESS_KEY:-${STORAGE_ACCESS_KEY:-$MINIO_ACCESS_KEY}}"
S3_SK="${S3_STORAGE_SECRET_KEY:-${STORAGE_SECRET_KEY:-$MINIO_SECRET_KEY}}"

VARS_OBRIGATORIAS=(SECRET_KEY DB_NAME DB_USER DB_PASSWORD)
for var in "${VARS_OBRIGATORIAS[@]}"; do
  if [ -n "${!var}" ]; then
    ok "$var definida"
  else
    fail "$var ausente ou vazia no .env"
  fi
done

[ -n "$S3_EP" ] && ok "S3_STORAGE_ENDPOINT definida" || fail "S3_STORAGE_ENDPOINT ausente no .env"
[ -n "$S3_AK" ] && ok "S3_STORAGE_ACCESS_KEY definida" || fail "S3_STORAGE_ACCESS_KEY ausente no .env"
[ -n "$S3_SK" ] && ok "S3_STORAGE_SECRET_KEY definida" || fail "S3_STORAGE_SECRET_KEY ausente no .env"

# 5. SECRET_KEY segura?
if [ -n "$SECRET_KEY" ] && echo "$SECRET_KEY" | grep -q "insecure"; then
  warn "SECRET_KEY parece ser um valor de desenvolvimento inseguro — troque em produção"
fi

# 6. DEBUG em produção?
if [ "${DEBUG}" = "False" ] || [ "${DEBUG}" = "false" ] || [ "${DEBUG}" = "0" ]; then
  ok "DEBUG=False (modo produção)"
elif [ "${DEBUG}" = "True" ] || [ "${DEBUG}" = "true" ] || [ "${DEBUG}" = "1" ]; then
  warn "DEBUG=True — certifique-se de que é ambiente de desenvolvimento"
fi

# 7. package.json
[ -f frontend/package.json ] && ok "frontend/package.json encontrado" || fail "frontend/package.json ausente"

# 8. Dockerfiles
for f in backend/Dockerfile frontend/Dockerfile nginx/Dockerfile; do
  [ -f "$f" ] && ok "$f encontrado" || fail "$f ausente"
done

# 9. docker-compose.yml válido
if docker compose config > /dev/null 2>&1; then
  ok "docker-compose.yml válido"
else
  fail "docker-compose.yml inválido ou docker compose não disponível"
fi

# 10. docker-compose.dev.yml válido
if docker compose -f docker-compose.dev.yml config > /dev/null 2>&1; then
  ok "docker-compose.dev.yml válido"
else
  fail "docker-compose.dev.yml inválido"
fi

# 11. Migrations e checks Django (requer containers rodando)
if docker compose ps backend 2>/dev/null | grep -q "running\|Up"; then
  echo "Container backend ativo — verificando migrations..."
  if docker compose exec -T backend python manage.py migrate --check 2>/dev/null; then
    ok "Todas as migrations aplicadas"
  else
    warn "Migrations pendentes — rode: docker compose exec backend python manage.py migrate"
  fi
  if docker compose exec -T backend python manage.py makemigrations --check --dry-run 2>/dev/null; then
    ok "Sem models sem migration"
  else
    warn "Existem models sem migration — rode makemigrations"
  fi
  if docker compose exec -T backend python manage.py check 2>/dev/null; then
    ok "Django system check OK"
  else
    fail "Django system check falhou"
  fi
else
  warn "Container backend não está rodando — pulando verificações de migrations e system check"
fi

# Resumo
echo ""
echo -e "---"
if [ $ERRORS -eq 0 ] && [ $WARNS -eq 0 ]; then
  echo -e "${GREEN}${BOLD}✓ Todas as verificações passaram. Pronto para deploy!${RESET}"
elif [ $ERRORS -eq 0 ]; then
  echo -e "${YELLOW}${BOLD}⚠ $WARNS aviso(s). Revise antes de ir para produção.${RESET}"
else
  echo -e "${RED}${BOLD}✗ $ERRORS erro(s) e $WARNS aviso(s). Corrija antes de fazer deploy.${RESET}"
  exit 1
fi

ACTION="$1"
case "$ACTION" in
  run|all)
    echo -e "\n${CYAN}Reconstruindo e iniciando todos os containers...${RESET}"
    docker compose up -d --build
    ;;
  frontend|fe)
    echo -e "\n${CYAN}Reconstruindo frontend e atualizando Nginx...${RESET}"
    docker compose build frontend
    docker compose up -d --force-recreate frontend
    docker compose restart nginx
    ;;
  backend|be)
    echo -e "\n${CYAN}Reconstruindo backend (Django + Celery)...${RESET}"
    docker compose up -d --build backend celery celery-beat
    ;;
  dev)
    echo -e "\n${CYAN}Iniciando ambiente de desenvolvimento (hot-reload)...${RESET}"
    docker compose -f docker-compose.dev.yml up
    ;;
  *)
    # Apenas verificação realizada
    ;;
esac

exit 0
