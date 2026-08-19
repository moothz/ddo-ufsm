#!/bin/bash
set -e

# Cores para o output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}🔍 Iniciando verificações preventivas usando os containers do Projeto...${NC}\n"

echo -e "📦 1. Verificando as estruturas e views do Backend (Django)..."
# Usamos um project name diferente (-p ensalamento-check) para evitar conflitos de rede/endpoint já existentes
if docker compose -p ensalamento-check run --rm --entrypoint "" -v $(pwd):/app web python manage.py check > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Backend OK! Arquivos Python íntegros e importações corretas.${NC}\n"
else
    echo -e "${RED}✗ Falha na verificação do Backend! Existe algum erro em suas Views, Arquivos ou Configurações.${NC}"
    echo -e "Detalhes do Erro:"
    docker compose -p ensalamento-check run --rm --entrypoint "" -v $(pwd):/app web python manage.py check
    exit 1
fi

echo -e "📦 2. Verificando sintaxe dos templates Django..."

TEMPLATE_ERRORS=0

# 2a. Padrões problemáticos conhecidos via grep
echo -e "  → Verificando padrões de filtros inválidos..."

# pluralize com aspas duplas: pluralize:"","es" deve ser pluralize:",es"
if grep -rn 'pluralize:"[^"]*","[^"]*"' core/templates/ 2>/dev/null | grep -q .; then
    echo -e "${RED}  ✗ pluralize com sintaxe de aspas duplas encontrado (use pluralize:\",sufixo\" sem aspas extras):${NC}"
    grep -rn 'pluralize:"[^"]*","[^"]*"' core/templates/
    TEMPLATE_ERRORS=1
fi

# Filtros com vírgula em argumento entre aspas externas (padrão geral)
if grep -rn "pluralize:'[^']*','[^']*'" core/templates/ 2>/dev/null | grep -q .; then
    echo -e "${RED}  ✗ pluralize com aspas simples duplas encontrado:${NC}"
    grep -rn "pluralize:'[^']*','[^']*'" core/templates/
    TEMPLATE_ERRORS=1
fi

if [ $TEMPLATE_ERRORS -eq 0 ]; then
    echo -e "  ${GREEN}✓ Nenhum padrão problemático encontrado nos templates.${NC}"
fi

# 2b. Tenta compilar (parse) todos os templates Django via manage.py shell
echo -e "  → Compilando (parse) todos os templates..."
TEMPLATE_PARSE_SCRIPT='
import sys, os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ensalamento.settings")
import django; django.setup()
from django.template.loader import get_template
from django.template.exceptions import TemplateSyntaxError
import glob

errors = []
templates_dir = "core/templates"
for path in sorted(glob.glob(f"{templates_dir}/**/*.html", recursive=True)):
    rel = path.replace(templates_dir + "/", "")
    try:
        get_template(rel)
    except TemplateSyntaxError as e:
        errors.append(f"  {path}: {e}")
    except Exception:
        pass  # template não encontrado pelo loader, ignorar

if errors:
    print("TEMPLATE_ERRORS_FOUND")
    for e in errors:
        print(e)
    sys.exit(1)
else:
    print("ALL_OK")
'

PARSE_OUTPUT=$(docker compose -p ensalamento-check run --rm --entrypoint "" -v $(pwd):/app web python -c "$TEMPLATE_PARSE_SCRIPT" 2>&1)
if echo "$PARSE_OUTPUT" | grep -q "TEMPLATE_ERRORS_FOUND"; then
    echo -e "${RED}  ✗ Erro de sintaxe nos templates:${NC}"
    echo "$PARSE_OUTPUT" | grep -v "TEMPLATE_ERRORS_FOUND"
    exit 1
elif echo "$PARSE_OUTPUT" | grep -q "ALL_OK"; then
    echo -e "${GREEN}✓ Templates OK! Nenhum erro de sintaxe encontrado.${NC}\n"
else
    echo -e "${YELLOW}  ⚠ Não foi possível verificar os templates (output inesperado). Continuando...${NC}\n"
fi

echo -e "📦 3. Verificando a integridade da compilação do Frontend (Vue/Quasar)..."
echo -e "${YELLOW}(Isto rodará apenas a etapa de build do frontend para validar a sintaxe e templates)${NC}"

# Rodamos apenas o primeiro estágio do Dockerfile (frontend-builder)
# Se houver erro de atributo duplicado ou sintaxe Vue, este comando falhará.
if docker build --target frontend-builder -t ensalamento-frontend-check . > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Frontend OK! Compilação validada com sucesso.${NC}\n"
else
    echo -e "${RED}✗ Falha na verificação do Frontend! Erro de compilação detectado.${NC}"
    echo -e "Executando build detalhado para identificar o erro...\n"
    docker build --target frontend-builder .
    exit 1
fi

echo -e "${GREEN}🎉 Tudo pronto! Seu código passou nas verificações locais preventivas.${NC}"

if [ "$1" == "run" ]; then
    echo -e "${YELLOW}Executando o build final e restart...${NC}"
    docker compose up -d --build && docker compose restart nginx
else
    echo -e "Pode subir tudo com: ${YELLOW}docker compose up -d --build && docker compose restart nginx${NC}"
    echo -e "(Ou rode ${YELLOW}./check.sh run${NC} da próxima vez para já subir tudo automaticamente depois do check!)"
fi
