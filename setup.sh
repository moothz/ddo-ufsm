#!/bin/bash
# ==============================================================================
# setup.sh — Assistente guiado de configuração inicial do Sistema Diário de Obras
# Uso: ./setup.sh  (ou via: make setup)
# ==============================================================================
set -e

GREEN="\033[0;32m"
RED="\033[0;31m"
YELLOW="\033[0;33m"
CYAN="\033[0;36m"
BOLD="\033[1m"
RESET="\033[0m"

info()  { echo -e "${CYAN}[INFO]${RESET} $1"; }
ok()    { echo -e "${GREEN}[OK]${RESET} $1"; }
warn()  { echo -e "${YELLOW}[AVISO]${RESET} $1"; }
err()   { echo -e "${RED}[ERRO]${RESET} $1"; }

gen_secret() {
  local length="${1:-40}"
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex "$((length / 2))" | head -c "$length"
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c "import secrets; print(secrets.token_hex($((length / 2))))" | head -c "$length"
  else
    tr -dc 'A-Za-z0-9' </dev/urandom | head -c "$length"
  fi
}

ask() {
  local prompt="$1"
  local default="$2"
  local answer=""
  if [ -n "$default" ]; then
    read -r -p "  ${prompt} [${default}]: " answer
    echo "${answer:-$default}"
  else
    read -r -p "  ${prompt}: " answer
    echo "$answer"
  fi
}

ask_secret() {
  local prompt="$1"
  local default="$2"
  local answer=""
  if [ -n "$default" ]; then
    read -r -s -p "  ${prompt} [Enter para usar sugestão gerada]: " answer
    echo "" >&2
    echo "${answer:-$default}"
  else
    read -r -s -p "  ${prompt}: " answer
    echo "" >&2
    echo "$answer"
  fi
}

ask_yes_no() {
  local prompt="$1"
  local default="${2:-n}"
  local hint="[s/N]"
  [ "$default" = "s" ] && hint="[S/n]"
  local answer=""
  read -r -p "  ${prompt} ${hint}: " answer
  answer=$(echo "${answer:-$default}" | tr '[:upper:]' '[:lower:]')
  [[ "$answer" == "s" || "$answer" == "sim" || "$answer" == "y" || "$answer" == "yes" ]]
}

escape_env() {
  # Escapa aspas duplas para gravação segura em .env
  printf '%s' "$1" | sed 's/"/\\"/g'
}

echo ""
echo -e "${BOLD}${GREEN}==================================================================${RESET}"
echo -e "${BOLD}${GREEN}  Sistema Diário de Obras (DDO) — Configuração Inicial Guiada${RESET}"
echo -e "${BOLD}${GREEN}==================================================================${RESET}"
echo ""

# 1. Pré-requisitos
if ! command -v docker >/dev/null 2>&1; then
  err "Docker não encontrado. Instale o Docker antes de prosseguir."
  exit 1
fi
if ! docker compose version >/dev/null 2>&1; then
  err "Docker Compose v2 não encontrado (docker compose)."
  exit 1
fi
ok "Docker e Docker Compose disponíveis."
echo ""

# 2. Checklist inicial
echo -e "${BOLD}Antes de começar, tenha em mãos os seguintes dados:${RESET}"
echo ""
echo -e "  ${BOLD}Obrigatórios (ou aceite os padrões sugeridos):${RESET}"
echo "   • Nome e sigla da instituição (ex: Universidade Federal de Exemplo / UFEX)"
echo "   • Nome e sigla do órgão responsável (ex: Pró-Reitoria de Infraestrutura / PROINFRA)"
echo "   • Domínio ou IP de acesso e porta (ex: obras.instituicao.edu.br ou localhost:6005)"
echo "   • Usuário, nome, e-mail e senha do administrador inicial"
echo ""
echo -e "  ${BOLD}Opcionais (podem ser pulados agora e configurados depois):${RESET}"
echo "   • Credenciais SMTP (Google Workspace / Gmail / servidor institucional) para envio de e-mails"
echo "   • Credenciais de bucket S3 externo (Cloudflare R2 / Backblaze B2 / AWS S3) para backup remoto"
echo "   • Logo/brasão da instituição (você poderá enviar diretamente pela tela Configurações no painel web)"
echo ""
echo -e "  ${CYAN}Nota:${RESET} Chaves de segurança (SECRET_KEY, senha do banco e S3 local) serão geradas automaticamente."
echo ""

if ! ask_yes_no "Deseja prosseguir com a configuração?" "s"; then
  echo "Configuração cancelada."
  exit 0
fi
echo ""

# Verifica .env existente
if [ -f .env ]; then
  warn "Já existe um arquivo .env neste diretório!"
  if ask_yes_no "Fazer backup automático do .env atual e criar um novo?" "n"; then
    BACKUP_NAME=".env.backup.$(date +%Y%m%d_%H%M%S)"
    cp .env "$BACKUP_NAME"
    ok "Backup salvo em ${BACKUP_NAME}"
  else
    echo "Operação cancelada para preservar o .env existente."
    exit 0
  fi
  echo ""
fi

# ==============================================================================
# BLOCO 1: Identidade da Instituição
# ==============================================================================
echo -e "${BOLD}[1/5] Identidade da Instituição${RESET}"
INSTITUICAO_NOME=$(ask "Nome completo da instituição" "Universidade Federal de Exemplo")
INSTITUICAO_SIGLA=$(ask "Sigla da instituição" "UFEX")
ORGAO_NOME=$(ask "Nome do órgão / pró-reitoria" "Pró-Reitoria de Infraestrutura")
ORGAO_SIGLA=$(ask "Sigla do órgão (também aparece na aba admin)" "PROINFRA")
SETOR_NOME=$(ask "Nome do setor/coordenação (opcional, Enter para pular)" "")
INSTITUICAO_CAMPUS_PADRAO=$(ask "Localização/campus padrão (opcional)" "Campus ${INSTITUICAO_SIGLA}")
COR_PRIMARIA=$(ask "Cor primária em hexadecimal (#RRGGBB)" "#21376b")
if ! [[ "$COR_PRIMARIA" =~ ^#[0-9a-fA-F]{6}$ ]]; then
  warn "Cor inválida '${COR_PRIMARIA}', usando padrão #21376b."
  COR_PRIMARIA="#21376b"
fi
TIME_ZONE=$(ask "Fuso horário (IANA)" "America/Sao_Paulo")
echo ""

# ==============================================================================
# BLOCO 2: Rede, Domínio e Ambiente
# ==============================================================================
echo -e "${BOLD}[2/5] Rede e Acesso${RESET}"
HOST=$(ask "Domínio ou IP de acesso (sem http://)" "localhost")
PORT=$(ask "Porta HTTP exposta pelo Nginx" "6005")
USA_HTTPS="n"
if [ "$HOST" != "localhost" ] && [ "$HOST" != "127.0.0.1" ]; then
  if ask_yes_no "O sistema será acessado via HTTPS (proxy reverso com SSL)?" "s"; then
    USA_HTTPS="s"
  fi
fi

if [ "$USA_HTTPS" = "s" ]; then
  SITE_URL="https://${HOST}"
  DEBUG_VAL="False"
  DJANGO_SETTINGS_LINE="DJANGO_SETTINGS_MODULE=config.settings.production"
  SECURITY_BLOCK="SECURE_SSL_REDIRECT=False\nSESSION_COOKIE_SECURE=True\nCSRF_COOKIE_SECURE=True"
else
  if [ "$PORT" = "80" ]; then
    SITE_URL="http://${HOST}"
  else
    SITE_URL="http://${HOST}:${PORT}"
  fi
  DEBUG_VAL="False"
  DJANGO_SETTINGS_LINE="# DJANGO_SETTINGS_MODULE=config.settings.production"
  SECURITY_BLOCK="# SECURE_SSL_REDIRECT=False\n# SESSION_COOKIE_SECURE=True\n# CSRF_COOKIE_SECURE=True"
fi

ALLOWED_HOSTS="localhost,127.0.0.1,backend,nginx"
if [ "$HOST" != "localhost" ] && [ "$HOST" != "127.0.0.1" ]; then
  ALLOWED_HOSTS="${ALLOWED_HOSTS},${HOST}"
fi
CORS_ALLOWED_ORIGINS="http://localhost:${PORT},http://localhost:8080,http://localhost:8085,http://127.0.0.1:8080,http://localhost,${SITE_URL}"

SIGLA_LOWER=$(echo "$INSTITUICAO_SIGLA" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9')
[ -z "$SIGLA_LOWER" ] && SIGLA_LOWER="inst"
DB_NAME=$(ask "Nome do banco PostgreSQL" "ddo_${SIGLA_LOWER}")
S3_BUCKET=$(ask "Nome do bucket S3 local (letras minúsculas e hífen)" "ddo-${SIGLA_LOWER}")
echo ""

# ==============================================================================
# BLOCO 3: Administrador Inicial
# ==============================================================================
echo -e "${BOLD}[3/5] Administrador Inicial${RESET}"
ADMIN_USERNAME=$(ask "Login do administrador" "proinfra")
ADMIN_NAME=$(ask "Nome exibido do administrador" "Administrador ${ORGAO_SIGLA}")
ADMIN_EMAIL=$(ask "E-mail do administrador" "admin@${SIGLA_LOWER}.edu.br")
SUGGESTED_PASS=$(gen_secret 14)
ADMIN_PASSWORD=$(ask_secret "Senha inicial do administrador" "$SUGGESTED_PASS")
if [ "$ADMIN_PASSWORD" = "$SUGGESTED_PASS" ]; then
  info "Senha forte gerada automaticamente para '${ADMIN_USERNAME}' (será exibida ao final)."
fi
echo ""

# ==============================================================================
# BLOCO 4: E-mail / SMTP (Opcional)
# ==============================================================================
echo -e "${BOLD}[4/5] Envio de E-mails / SMTP (Opcional)${RESET}"
EMAIL_HOST="smtp.gmail.com"
EMAIL_PORT="587"
EMAIL_USE_TLS="True"
EMAIL_HOST_USER=""
EMAIL_HOST_PASSWORD=""
DEFAULT_FROM_EMAIL="Diário de Obras ${ORGAO_SIGLA} <noreply@localhost>"

if ask_yes_no "Deseja configurar servidor SMTP para envio de e-mails agora?" "n"; then
  EMAIL_HOST=$(ask "Servidor SMTP (EMAIL_HOST)" "smtp.gmail.com")
  EMAIL_PORT=$(ask "Porta SMTP (EMAIL_PORT)" "587")
  EMAIL_HOST_USER=$(ask "Usuário / e-mail SMTP (EMAIL_HOST_USER)" "")
  EMAIL_HOST_PASSWORD=$(ask_secret "Senha SMTP / Senha de App (EMAIL_HOST_PASSWORD)" "")
  if [ -n "$EMAIL_HOST_USER" ]; then
    DEFAULT_FROM_EMAIL="Diário de Obras ${ORGAO_SIGLA} <${EMAIL_HOST_USER}>"
  fi
else
  info "SMTP pulado — o sistema funcionará normalmente com notificações in-app. Você pode configurar depois no .env."
fi
echo ""

# ==============================================================================
# BLOCO 5: Backup S3 Remoto Off-Site (Opcional)
# ==============================================================================
echo -e "${BOLD}[5/5] Backup Remoto S3 Off-Site (Opcional)${RESET}"
echo "  (Backups completos locais em ./dumps/ já rodam automaticamente às 12h e 21h)"
REMOTE_BACKUP_ENABLED="False"
REMOTE_BACKUP_S3_ENDPOINT=""
REMOTE_BACKUP_S3_REGION="auto"
REMOTE_BACKUP_S3_BUCKET=""
REMOTE_BACKUP_S3_ACCESS_KEY=""
REMOTE_BACKUP_S3_SECRET_KEY=""

if ask_yes_no "Deseja configurar envio automático de backups para um S3 remoto (R2 / Backblaze B2 / AWS S3)?" "n"; then
  REMOTE_BACKUP_ENABLED="True"
  REMOTE_BACKUP_S3_ENDPOINT=$(ask "Endpoint S3 remoto (ex: https://s3.us-east-005.backblazeb2.com)" "")
  REMOTE_BACKUP_S3_REGION=$(ask "Região S3" "auto")
  REMOTE_BACKUP_S3_BUCKET=$(ask "Nome do bucket remoto" "")
  REMOTE_BACKUP_S3_ACCESS_KEY=$(ask "Access Key ID" "")
  REMOTE_BACKUP_S3_SECRET_KEY=$(ask_secret "Secret Access Key" "")
else
  info "Backup remoto pulado — apenas backup local diário ficará ativo."
fi
echo ""

# Geração de segredos internos
SECRET_KEY=$(gen_secret 50)
DB_USER="ddo_user"
DB_PASSWORD=$(gen_secret 24)
S3_ACCESS_KEY="s3admin_${SIGLA_LOWER}"
S3_SECRET_KEY=$(gen_secret 28)

# Resumo antes de gravar
echo -e "${BOLD}==================== RESUMO DA CONFIGURAÇÃO ====================${RESET}"
echo "  Instituição:      ${INSTITUICAO_NOME} (${INSTITUICAO_SIGLA})"
echo "  Órgão:            ${ORGAO_NOME} (${ORGAO_SIGLA})"
echo "  Cor primária:     ${COR_PRIMARIA}"
echo "  URL de acesso:    ${SITE_URL} (porta Nginx: ${PORT})"
echo "  Banco / Bucket:   ${DB_NAME} / ${S3_BUCKET}"
echo "  Admin inicial:    ${ADMIN_USERNAME} (${ADMIN_NAME} — ${ADMIN_EMAIL})"
echo "  SMTP configurado: $([ -n "$EMAIL_HOST_PASSWORD" ] && echo "Sim (${EMAIL_HOST_USER})" || echo "Não (opcional)")"
echo "  Backup remoto S3: $([ "$REMOTE_BACKUP_ENABLED" = "True" ] && echo "Sim (${REMOTE_BACKUP_S3_BUCKET})" || echo "Não (apenas local)")"
echo -e "${BOLD}================================================================${RESET}"
echo ""

if ! ask_yes_no "Gravar o arquivo .env com estas configurações?" "s"; then
  echo "Operação cancelada. Nenhum arquivo foi gravado."
  exit 0
fi

cat > .env <<EOF
# ==============================================================================
# Sistema Diário de Obras (DDO) — Gerado por setup.sh em $(date '+%Y-%m-%d %H:%M:%S')
# ==============================================================================

# === Identidade Institucional ===
INSTITUICAO_NOME="$(escape_env "$INSTITUICAO_NOME")"
INSTITUICAO_SIGLA="$(escape_env "$INSTITUICAO_SIGLA")"
ORGAO_NOME="$(escape_env "$ORGAO_NOME")"
ORGAO_SIGLA="$(escape_env "$ORGAO_SIGLA")"
SETOR_NOME="$(escape_env "$SETOR_NOME")"
INSTITUICAO_CAMPUS_PADRAO="$(escape_env "$INSTITUICAO_CAMPUS_PADRAO")"
SISTEMA_NOME="Controle de Obras"
COR_PRIMARIA=${COR_PRIMARIA}
TIME_ZONE=${TIME_ZONE}

# === Django ===
SECRET_KEY=${SECRET_KEY}
DEBUG=${DEBUG_VAL}
HOST=${HOST}
PORT=${PORT}
SITE_URL=${SITE_URL}
ALLOWED_HOSTS=${ALLOWED_HOSTS}

# === Banco de Dados (PostgreSQL) ===
DB_NAME=${DB_NAME}
DB_USER=${DB_USER}
DB_PASSWORD=${DB_PASSWORD}
DB_HOST=db
DB_PORT=5432

# === Redis ===
REDIS_URL=redis://redis:6379/0

# === Storage S3 Local (RustFS) ===
S3_STORAGE_ENDPOINT=http://rustfs:9000
S3_STORAGE_PUBLIC_URL=/s3/
S3_STORAGE_ACCESS_KEY=${S3_ACCESS_KEY}
S3_STORAGE_SECRET_KEY=${S3_SECRET_KEY}
S3_STORAGE_BUCKET=${S3_BUCKET}
S3_STORAGE_API_PORT=9100
S3_STORAGE_CONSOLE_PORT=9101

# Aliases de compatibilidade
STORAGE_ENDPOINT=http://rustfs:9000
STORAGE_PUBLIC_URL=/s3/
STORAGE_ACCESS_KEY=${S3_ACCESS_KEY}
STORAGE_SECRET_KEY=${S3_SECRET_KEY}
STORAGE_BUCKET=${S3_BUCKET}
STORAGE_API_PORT=9100
STORAGE_CONSOLE_PORT=9101

# === Backup Automático (Local + Off-Site S3 opcional via Celery Beat) ===
LOCAL_BACKUP_RETENTION_DAYS=7
REMOTE_BACKUP_ENABLED=${REMOTE_BACKUP_ENABLED}
REMOTE_BACKUP_S3_ENDPOINT=${REMOTE_BACKUP_S3_ENDPOINT}
REMOTE_BACKUP_S3_REGION=${REMOTE_BACKUP_S3_REGION}
REMOTE_BACKUP_S3_BUCKET=${REMOTE_BACKUP_S3_BUCKET}
REMOTE_BACKUP_S3_ACCESS_KEY=${REMOTE_BACKUP_S3_ACCESS_KEY}
REMOTE_BACKUP_S3_SECRET_KEY=${REMOTE_BACKUP_S3_SECRET_KEY}
REMOTE_BACKUP_RETENTION_DAYS=7

# === Frontend Dev Port ===
FRONTEND_DEV_PORT=8085

# === E-mail / SMTP ===
EMAIL_HOST=${EMAIL_HOST}
EMAIL_PORT=${EMAIL_PORT}
EMAIL_USE_TLS=${EMAIL_USE_TLS}
EMAIL_HOST_USER=${EMAIL_HOST_USER}
EMAIL_HOST_PASSWORD=${EMAIL_HOST_PASSWORD}
DEFAULT_FROM_EMAIL="$(escape_env "$DEFAULT_FROM_EMAIL")"

# === CORS ===
CORS_ALLOWED_ORIGINS=${CORS_ALLOWED_ORIGINS}

# === JWT Authentication ===
ACCESS_TOKEN_LIFETIME_MINUTES=15
REFRESH_TOKEN_LIFETIME_DAYS=7

# === Admin Inicial ===
ADMIN_USERNAME=${ADMIN_USERNAME}
ADMIN_NAME="$(escape_env "$ADMIN_NAME")"
ADMIN_PASSWORD=${ADMIN_PASSWORD}
ADMIN_EMAIL=${ADMIN_EMAIL}

# === Upload de Arquivos ===
MAX_UPLOAD_SIZE_MB=50

# === Celery ===
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# === Segurança (Produção) ===
$(echo -e "$SECURITY_BLOCK")
${DJANGO_SETTINGS_LINE}
EOF

chmod 600 .env
ok "Arquivo .env gravado com permissão 600."
echo ""

if ask_yes_no "Deseja compilar e inicializar os containers agora (build + migrate + superadmin + bucket)?" "s"; then
  info "Construindo e iniciando containers..."
  docker compose up -d --build

  info "Aguardando banco de dados e storage ficarem prontos..."
  for i in $(seq 1 30); do
    if docker compose exec -T backend python manage.py check >/dev/null 2>&1; then
      break
    fi
    sleep 2
  done

  info "Aplicando migrations..."
  docker compose exec -T backend python manage.py migrate --noinput

  info "Criando usuário administrador inicial..."
  docker compose exec -T backend python manage.py create_admin

  info "Coletando arquivos estáticos..."
  docker compose exec -T backend python manage.py collectstatic --noinput

  if [ -x ./create_bucket.sh ]; then
    info "Garantindo criação do bucket S3 (${S3_BUCKET})..."
    ./create_bucket.sh || warn "Não foi possível criar o bucket automaticamente; execute ./create_bucket.sh depois."
  fi

  docker compose restart backend celery celery-beat nginx
  ok "Sistema inicializado com sucesso!"
fi

echo ""
echo -e "${BOLD}${GREEN}===================== TUDO PRONTO! =====================${RESET}"
echo -e "  URL de acesso:   ${CYAN}${SITE_URL}${RESET}"
echo -e "  Login Admin:     ${BOLD}${ADMIN_USERNAME}${RESET}"
echo -e "  Senha Admin:     ${BOLD}${ADMIN_PASSWORD}${RESET}"
echo ""
echo "  Próximos passos recomendados:"
echo "   1. Acesse o painel como administrador e vá em 'Configurações'"
echo "   2. Envie o logo/brasão da sua instituição (aparece no sistema e nos PDFs)"
echo "   3. Cadastre os fiscais (matrícula), empresas e obras"
echo -e "${BOLD}${GREEN}========================================================${RESET}"
echo ""
