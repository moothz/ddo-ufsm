# ==============================================================================
# Makefile — Diário de Obras PROINFRA UFSM (DDO-UFSM)
# ==============================================================================

# Suporte a argumentos posicionais para comandos como import-dump
ifeq (import-dump,$(firstword $(MAKECMDGOALS)))
  IMPORT_ARGS := $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
  $(eval .PHONY: $(IMPORT_ARGS))
  $(eval $(IMPORT_ARGS):;@:)
endif

.PHONY: help setup up down restart build rebuild update-git frontend backend nginx restart-be restart-fe \
        migrate makemigrations collectstatic superadmin check check-fe check-be dev dev-down clean \
        dump dump-remote import-dump test-s3-remote docs docs-pdf \
        logs logs-backend logs-frontend logs-nginx logs-celery shell-backend test

# Cores para o help
CYAN  := \033[36m
GREEN := \033[32m
RESET := \033[0m

help: ## Exibe os comandos disponíveis
	@echo ""
	@echo "  $(GREEN)Sistema Diário de Obras (DDO) — Comandos Rápidos$(RESET)"
	@echo "  -------------------------------------------------"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)make %-18s$(RESET) %s\n", $$1, $$2}'
	@echo ""

setup: ## Assistente interativo de configuração inicial para novas instituições (gera .env e sobe o sistema)
	@./setup.sh

# --- Ciclo de Vida do Sistema (Docker Compose Principal) ---

up: ## Inicia todos os containers em segundo plano
	docker compose up -d

down: ## Para e remove os containers ativos
	docker compose down

restart: ## Reinicia todos os containers sem rebuild
	docker compose restart

build: ## Rebuild total e reinicialização de todos os serviços
	docker compose up -d --build

rebuild: build ## Atalho para build completo

update-git: ## Puxa atualizações do GitHub, verifica conflitos, roda testes e recompila tudo se OK
	@echo "=== [1/4] Buscando atualizações do GitHub e verificando conflitos ==="
	@if [ -n "$$(git ls-files -u)" ]; then \
		echo "[ERRO] Existem conflitos de merge pendentes no repositório. Resolva-os antes de continuar."; \
		exit 1; \
	fi
	git fetch origin
	@BRANCH=$$(git rev-parse --abbrev-ref HEAD); \
	if ! git merge-base --is-ancestor HEAD origin/$$BRANCH; then \
		echo "[AVISO] Branch local possui commits à frente ou divergentes de origin/$$BRANCH. Tentando git pull --no-rebase..."; \
	fi; \
	if ! git pull --no-rebase origin $$BRANCH; then \
		echo "[ERRO] Conflito detectado ao puxar atualizações do GitHub! Abortando merge para manter o servidor íntegro."; \
		git merge --abort 2>/dev/null || true; \
		exit 1; \
	fi
	@if [ -n "$$(git ls-files -u)" ]; then \
		echo "[ERRO] Conflitos detectados após o pull. Abortando."; \
		exit 1; \
	fi
	@echo "=== [2/4] Garantindo containers base ativos e executando testes automatizados ==="
	docker compose up -d db redis rustfs backend
	docker compose exec -T backend python manage.py migrate --noinput
	docker compose exec -T backend python manage.py test
	./check.sh
	@echo "=== [3/4] Testes aprovados! Recompilando imagens e atualizando containers ==="
	docker compose up -d --build
	docker compose up -d --force-recreate frontend
	docker compose exec -T backend python manage.py collectstatic --noinput
	docker compose restart backend celery celery-beat nginx
	@echo "=== [4/4] Atualização concluída com sucesso! ==="

# --- Rebuilds Específicos por Camada ---

frontend: ## Rebuild apenas do frontend SPA e sincroniza com Nginx
	docker compose build frontend
	docker compose up -d --force-recreate frontend
	docker compose restart nginx

backend: ## Rebuild do backend Django, Celery e Celery-Beat
	docker compose up -d --build backend celery celery-beat

nginx: ## Rebuild do proxy reverso Nginx
	docker compose up -d --build nginx

restart-be: ## Reinicia apenas os processos backend (Gunicorn + Celery)
	docker compose restart backend celery celery-beat

restart-fe: ## Re-sincroniza o volume do frontend e reinicia o Nginx
	docker compose up -d --force-recreate frontend
	docker compose restart nginx

# --- Banco de Dados, Backup e Migração ---

migrate: ## Aplica as migrations pendentes no banco
	docker compose exec backend python manage.py migrate

makemigrations: ## Gera novas migrations a partir das alterações nos models
	docker compose exec backend python manage.py makemigrations

collectstatic: ## Coleta arquivos estáticos do Django
	docker compose exec backend python manage.py collectstatic --noinput

superadmin: ## Cria ou atualiza o usuário superadmin inicial (create_admin)
	docker compose exec backend python manage.py create_admin

dump: ## Exporta banco de dados (PostgreSQL) e arquivos (S3) para arquivo .tar.gz (Uso: make dump [FILE=arquivo.tar.gz])
	@./dump.sh $(FILE)

dump-remote: ## Gera dump completo e faz upload para bucket S3 remoto (Cloudflare R2 / Backblaze B2)
	@./dump.sh --remote

import-dump: ## Importa dump completo (Uso: make import-dump <arquivo.tar.gz> ou make import-dump FILE=<arquivo.tar.gz>)
	@./import-dump.sh $(or $(FILE),$(IMPORT_ARGS))

test-s3-remote: ## Testa conexão e permissões com o bucket S3 remoto configurado no .env
	@docker compose exec backend python manage.py backup_to_s3 --test

test: ## Executa os testes automatizados do Django
	docker compose exec backend python manage.py test

shell-backend: ## Abre uma sessão bash interativa dentro do container backend
	docker compose exec backend bash

# --- Documentação e Relatórios ---

docs: ## Converte todos os arquivos .md do projeto para PDF formatados estilo GitHub na pasta docs/
	@python3 generate_docs_pdf.py

docs-pdf: docs ## Atalho para conversão de documentação em PDF

# --- Verificação e Qualidade ---

check: ## Executa a verificação pré-deploy do sistema (check.sh)
	./check.sh

check-fe: ## Executa o check e faz o rebuild do frontend
	./check.sh frontend

check-be: ## Executa o check e faz o rebuild do backend
	./check.sh backend

# --- Ambiente de Desenvolvimento Local (Hot-Reload) ---

dev: ## Sobe o ambiente de desenvolvimento com hot-reload (backend:8000, frontend:8085)
	docker compose -f docker-compose.dev.yml up

dev-down: ## Para o ambiente de desenvolvimento local
	docker compose -f docker-compose.dev.yml down

# --- Logs e Monitoramento ---

logs: ## Exibe os logs unificados de todos os containers
	docker compose logs -f

logs-backend: ## Exibe os logs do backend Django
	docker compose logs -f backend

logs-frontend: ## Exibe os logs de sincronização do frontend
	docker compose logs -f frontend

logs-nginx: ## Exibe os logs do proxy Nginx
	docker compose logs -f nginx

logs-celery: ## Exibe os logs dos workers Celery
	docker compose logs -f celery celery-beat

# --- Limpeza Total ---

clean: ## Para todos os containers e remove volumes (Atenção: limpa dados locais!)
	docker compose down -v
