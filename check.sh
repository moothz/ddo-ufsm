#!/bin/bash
# check.sh — Verificação pré-deploy do Diário de Obras PROINFRA UFSM
set -e

GREEN="\033[0;32m"; RED="\033[0;31m"; YELLOW="\033[0;33m"; BOLD="\033[1m"; RESET="\033[0m"
ERRORS=0
ok()   { echo -e "${GREEN}[OK]${RESET} $1"; }
warn() { echo -e "${YELLOW}[WARN]${RESET} $1"; }
fail() { echo -e "${RED}[FAIL]${RESET} $1"; ERRORS=$((ERRORS+1)); }

echo -e "${BOLD}=== Verificação pré-deploy DDO-UFSM ===${RESET}\n"

# 1. .env existe?
[ -f .env ] && ok ".env encontrado" || fail ".env não encontrado (copie .env.example)"

# 2. Sintaxe Python
echo "Verificando sintaxe Python..."
TMP_PYC=$(mktemp -d)
PYTHONPYCACHEPREFIX="$TMP_PYC" find backend -name "*.py" -exec python3 -m py_compile {} + && rm -rf "$TMP_PYC" && ok "Sintaxe Python OK" || { rm -rf "$TMP_PYC"; fail "Erro de sintaxe Python"; }

# 3. requirements.txt
[ -f backend/requirements.txt ] && ok "requirements.txt OK" || fail "requirements.txt ausente"

# 4. Variáveis obrigatórias
if [ -f .env ]; then
  set -a
  source .env 2>/dev/null || true
  set +a
fi
for var in SECRET_KEY DB_NAME DB_USER DB_PASSWORD MINIO_ENDPOINT MINIO_ACCESS_KEY MINIO_SECRET_KEY; do
  [ -n "${!var}" ] && ok "$var definida" || fail "$var ausente no .env"
done

# 5. package.json
[ -f frontend/package.json ] && ok "frontend/package.json OK" || fail "frontend/package.json ausente"

# 6. Dockerfiles
for f in backend/Dockerfile frontend/Dockerfile nginx/Dockerfile; do
  [ -f "$f" ] && ok "$f OK" || fail "$f ausente"
done

# 7. docker-compose válido
docker compose config > /dev/null 2>&1 && ok "docker-compose.yml válido" || fail "docker-compose.yml inválido"

# 8. docker-compose.dev válido
docker compose -f docker-compose.dev.yml config > /dev/null 2>&1 && ok "docker-compose.dev.yml válido" || fail "docker-compose.dev.yml inválido"

echo ""
if [ $ERRORS -eq 0 ]; then
  echo -e "${GREEN}${BOLD}✓ Todas as verificações passaram. Pronto para deploy!${RESET}"
  if [ "$1" == "run" ]; then
    echo -e "${YELLOW}Iniciando containers em segundo plano...${NC}"
    docker compose up -d --build
  fi
  exit 0
else
  echo -e "${RED}${BOLD}✗ $ERRORS erro(s). Corrija antes de fazer deploy.${RESET}"
  exit 1
fi
