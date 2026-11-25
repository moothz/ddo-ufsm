<div align="center">

<img src="https://www.ufsm.br/app/themes/ufsm/images/brasao.svg" width="80" alt="Brasão UFSM" />

# Diário de Obras PROINFRA UFSM

**Sistema de fiscalização e acompanhamento de obras da Universidade Federal de Santa Maria**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?style=flat-square&logo=django&logoColor=white)](https://djangoproject.com)
[![Vue.js](https://img.shields.io/badge/Vue-3.x-4FC08D?style=flat-square&logo=vue.js&logoColor=white)](https://vuejs.org)
[![Quasar](https://img.shields.io/badge/Quasar-2.x-1976D2?style=flat-square&logo=quasar&logoColor=white)](https://quasar.dev)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=flat-square&logo=postgresql&logoColor=white)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://docker.com)
[![License](https://img.shields.io/badge/License-Privado-red?style=flat-square)](.)

</div>

---

## 📌 Sobre o Projeto

O **Diário de Obras PROINFRA UFSM** é um sistema web desenvolvido para a Pró-Reitoria de Infraestrutura (PROINFRA) da Universidade Federal de Santa Maria, com o objetivo de digitalizar e centralizar a fiscalização de obras contratadas pela universidade.

O sistema permite que empresas contratadas publiquem diários de obra, medições e vistorias, enquanto engenheiros da PROINFRA fiscalizam, aprovam e geram relatórios — tudo em um ambiente seguro, rastreável e acessível via web e dispositivos móveis (PWA).

### Principais Funcionalidades

- 📒 **Diário de Obras Digital** — publicação diária com fotos, vídeos e áudios
- 📊 **Medições com fluxo de aprovação** — submissão pela empresa, aprovação pelo engenheiro
- 🏗️ **Importação de Orçamento e Cronograma** — via arquivos Excel exportados do OrcaFascio
- 📋 **Vistorias de campo** — publicação pelo engenheiro com fotos e registro de clima
- 📈 **Dashboards e KPIs** — % executado, valor acumulado, cronograma previsto vs real
- 🔔 **Notificações in-app + e-mail** — alertas para cada evento relevante
- 📄 **Exportação em PDF** — diário de obras, medições, orçamento e vistorias
- 🌐 **Painel público** — transparência com dados e fotos das obras sem necessidade de login

---

## 👥 Atores do Sistema

| Perfil | Login | Acesso |
|--------|-------|--------|
| **PROINFRA** | Username | Superadmin — cadastra tudo, vê tudo |
| **Engenheiro** | SIAPE | Vê todas as obras, edita apenas as vinculadas |
| **Empresa** | CNPJ | Vê e publica apenas nas obras vinculadas |
| **Público** | — | Dados básicos e fotos públicas (sem login) |

---

## 🛠️ Stack Tecnológica

### Backend
| Tecnologia | Versão | Uso |
|-----------|--------|-----|
| Python | 3.12+ | Runtime |
| Django | 5.x | Framework web |
| Django REST Framework | 3.15+ | API REST |
| simplejwt | 5.x | Autenticação JWT |
| Celery + Redis | 5.x / 7.x | Tarefas assíncronas e e-mails |
| WeasyPrint | latest | Geração de PDFs |
| openpyxl | latest | Importação de Excel |
| django-storages + RustFS | latest | Armazenamento de arquivos (S3-compatible) |
| PostgreSQL | 16+ | Banco de dados |

### Frontend
| Tecnologia | Versão | Uso |
|-----------|--------|-----|
| Vue 3 | 3.4+ | Framework reativo |
| Quasar Framework | 2.x | UI components + PWA |
| Pinia | 2.x | Estado global |
| Axios | latest | Cliente HTTP |
| Chart.js + vue-chartjs | latest | Gráficos e dashboards |

### Infraestrutura
| Tecnologia | Uso |
|-----------|-----|
| Docker + Docker Compose | Containerização |
| Nginx | Proxy reverso + servir frontend |
| RustFS | Armazenamento S3-compatible (self-hosted) |
| Redis | Broker Celery + cache |

---

## 🏛️ Arquitetura

```
                          ┌─────────────────┐
                          │      Nginx       │
                          │  :80 / :443      │
                          └────────┬────────┘
                                   │
                 ┌─────────────────┼─────────────────┐
                 │                 │                   │
        ┌────────▼────────┐  ┌────▼────┐     estáticos Vue
        │  Django (API)    │  │  /admin │     servidos pelo Nginx
        │  Gunicorn :8000  │  │         │
        └────────┬────────┘  └─────────┘
                 │
      ┌──────────┼──────────────────┐
      │          │                  │
  ┌───▼───┐ ┌────▼────┐  ┌────────▼────────┐
  │  PG   │ │  Redis  │  │     RustFS      │
  │  DB   │ │ +Celery │  │ (fotos, docs,    │
  └───────┘ └─────────┘  │  orçamentos)     │
                          └─────────────────┘
```

---

## 🚀 Instalação e Deploy

### Pré-requisitos

- [Docker](https://docs.docker.com/get-docker/) 24+
- [Docker Compose](https://docs.docker.com/compose/) 2.x
- Git

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/ddo-ufsm.git
cd ddo-ufsm
```

### 2. Configure o ambiente

```bash
cp .env.example .env
```

Edite o `.env` com suas configurações (veja a seção [Variáveis de Ambiente](#-variáveis-de-ambiente)).

### 3. Verifique antes de subir *(recomendado)*

```bash
chmod +x check.sh
./check.sh
```

### 4. Suba os containers

```bash
# Produção
docker compose up -d --build

# Desenvolvimento (com hot-reload)
docker compose -f docker-compose.dev.yml up -d
```

### 5. Inicialize o banco e o admin

```bash
# Aplicar migrations
docker compose exec backend python manage.py migrate

# Coletar estáticos
docker compose exec backend python manage.py collectstatic --noinput

# Criar usuário PROINFRA inicial (usa ADMIN_USERNAME, ADMIN_PASSWORD, ADMIN_EMAIL do .env)
docker compose exec backend python manage.py create_admin
```

### 6. (Opcional) Criar bucket no RustFS

```bash
# Executar script automatizado:
./create_bucket.sh
# Ou acessar console RustFS em http://localhost:9101
```

### 7. Acesse o sistema

| Serviço | URL padrão |
|---------|-----------|
| Frontend (produção) | `http://localhost:6005` ou `http://seu-dominio` |
| Frontend (dev) | `http://localhost:9000` |
| API Django | `http://localhost:6005/api/v1/` |
| Django Admin | `http://localhost:6005/django-admin/` |
| RustFS Console | `http://localhost:9101` |

---

## 🖥️ Desenvolvimento Frontend (sem Docker)

Para hot-reload no frontend com backend já rodando:

```bash
cd frontend
npm install
npm run dev
```

---

## 🔧 Variáveis de Ambiente

Copie `.env.example` para `.env` e ajuste os valores:

```dotenv
# ── Django ──────────────────────────────────────────────────────────────
SECRET_KEY=django-insecure-troque-em-producao
DEBUG=False
ALLOWED_HOSTS=obras.ufsm.br,localhost
HOST=localhost          # domínio usado no Nginx

# ── Banco de Dados ───────────────────────────────────────────────────────
DB_NAME=ddo_ufsm
DB_USER=ddo_user
DB_PASSWORD=senha_forte
DB_HOST=db
DB_PORT=5432

# ── Storage S3 Local (RustFS) ───────────────────────────────────────────
S3_STORAGE_ENDPOINT=http://rustfs:9000
S3_STORAGE_ACCESS_KEY=s3localadmin
S3_STORAGE_SECRET_KEY=s3localadmin
S3_STORAGE_BUCKET=ddo-ufsm

# ── E-mail (Google Workspace / Gmail @ufsm.br) ───────────────────────────
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=copaproinfra@ufsm.br
EMAIL_HOST_PASSWORD=sua_senha_de_app_16_digitos
DEFAULT_FROM_EMAIL=Diário de Obras PROINFRA <copaproinfra@ufsm.br>

# ── Celery ───────────────────────────────────────────────────────────────
CELERY_BROKER_URL=redis://redis:6379/0

# ── Admin inicial ────────────────────────────────────────────────────────
ADMIN_USERNAME=proinfra
ADMIN_PASSWORD=troque_em_producao
ADMIN_EMAIL=proinfra@ufsm.br

# ── Upload ───────────────────────────────────────────────────────────────
MAX_UPLOAD_SIZE_MB=50
```

---

### 📧 Configuração de E-mail Institucional (Google Workspace / Gmail UFSM)

Os endereços de e-mail institucionais `@ufsm.br` (como `copaproinfra@ufsm.br`) são hospedados na plataforma **Google Workspace**. Por segurança, o Google exige autenticação via **Senha de App** para envio de e-mails automatizados via protocolo SMTP.

#### Passo a Passo para Gerar a Senha de App:

1. **Acesse a Conta Google do E-mail Institucional:**
   - Faça login com a conta remetente (ex: `copaproinfra@ufsm.br`) em [https://myaccount.google.com/](https://myaccount.google.com/).
2. **Ative a Verificação em Duas Etapas (2FA):**
   - Acesse **Segurança** no menu lateral.
   - Certifique-se de que a **Verificação em duas etapas** está **Ativada**. (O Google só permite gerar senhas de app com 2FA ativo).
3. **Crie a Senha de App:**
   - Acesse diretamente: [https://myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
   - No campo **Nome do app**, digite: `DDO PROINFRA UFSM` (ou nome de sua preferência).
   - Clique em **Criar**.
   - O Google gerará uma senha de 16 caracteres (ex: `abcd efgh ijkl mnop`).
4. **Preencha o `.env` do Servidor:**
   - No arquivo `.env` na raiz do projeto:
     ```dotenv
     EMAIL_HOST=smtp.gmail.com
     EMAIL_PORT=587
     EMAIL_USE_TLS=True
     EMAIL_HOST_USER=copaproinfra@ufsm.br
     EMAIL_HOST_PASSWORD=abcdefghijklmnop
     DEFAULT_FROM_EMAIL=Diário de Obras PROINFRA <copaproinfra@ufsm.br>
     ```
     *(Dica: remova os espaços da senha gerada).*
5. **Reinicie os Serviços de E-mail:**
   ```bash
   make restart-be
   # ou: docker compose restart backend celery celery-beat
   ```
6. **Gerenciamento Global no Painel:**
   - Superadministradores PROINFRA podem ativar/desativar notificações por e-mail e ajustar os prazos de alerta em tempo real através do menu **Configurações** (`http://localhost:6005/admin/configuracoes`).

---

## ⚡ Comandos Rápidos (`Makefile` & `check.sh`)

O projeto possui um **`Makefile`** completo para gerenciar o ciclo de vida da aplicação e rebuilds direcionados:

### 🛠️ Tabela de Comandos `make`

| Comando | Descrição |
|---------|-----------|
| `make help` | Lista todos os comandos disponíveis |
| `make check` | Executa o script `./check.sh` |
| `make frontend` | Rebuild apenas do frontend SPA e sincronização com Nginx |
| `make backend` | Rebuild do backend Django, Celery e Celery-Beat |
| `make restart-be` | Reinicia processos backend sem rebuild |
| `make build` | Rebuild total de todas as imagens e containers |
| `make up` / `make down` | Inicia ou para todos os serviços em background |
| `make restart` | Reinicia todos os containers sem rebuild |
| `make migrate` | Aplica migrations pendentes no banco |
| `make makemigrations` | Cria novas migrations a partir dos models |
| `make superadmin` | Cria/atualiza o usuário PROINFRA inicial |
| `make dump` | Exporta banco PostgreSQL e arquivos de storage S3 para `.tar.gz` |
| `make dump-remote` | Gera dump local e faz upload imediato para S3 remoto (R2/B2) |
| `make test-s3-remote` | Testa conectividade e permissões no bucket S3 remoto |
| `make import-dump <arquivo>` | Restaura banco PostgreSQL e arquivos de storage a partir de dump |
| `make collectstatic` | Coleta arquivos estáticos do Django |
| `make docs` | Converte todos os arquivos `.md` do projeto em PDFs na pasta `docs/` |
| `make dev` | Sobe o ambiente de desenvolvimento local (hot-reload) |
| `make dev-down` | Para o ambiente de desenvolvimento |
| `make logs` | Exibe os logs unificados em tempo real |
| `make logs-backend` | Exibe logs do backend Django |
| `make logs-frontend` | Exibe logs do frontend |
| `make logs-nginx` | Exibe logs do proxy Nginx |
| `make shell-backend` | Abre terminal bash dentro do container backend |
| `make test` | Executa a suíte de testes Django |
| `make clean` | Para containers e remove volumes (reset completo) |

---

## ✅ Script `check.sh`

Execute para validar a integridade do projeto (sintaxe Python, `.env`, Dockerfiles, migrations e Django check):

```bash
# 1. Apenas verificar integridade:
./check.sh

# 2. Verificar e fazer rebuild total:
./check.sh run

# 3. Verificar e reconstruir apenas o frontend (atualiza volume e Nginx):
./check.sh frontend   # ou: ./check.sh fe

# 4. Verificar e reconstruir apenas o backend (Django + Celery):
./check.sh backend    # ou: ./check.sh be

# 5. Verificar e iniciar ambiente de desenvolvimento com hot-reload:
./check.sh dev
```

---

## 📁 Estrutura do Repositório

```
ddo-ufsm/
├── backend/
│   ├── config/                 # Settings Django (base, dev, prod)
│   └── apps/
│       ├── accounts/           # Usuários (PROINFRA, Engenheiro, Empresa)
│       ├── obras/              # Obras e documentos
│       ├── diarios/            # Diários, anexos, comentários
│       ├── medicoes/           # Medições e fluxo de aprovação
│       ├── orcamentos/         # Orçamento + importer Excel (OrcaFascio)
│       ├── cronogramas/        # Cronograma + importer Excel
│       ├── vistorias/          # Vistorias de campo
│       ├── colaboradores/      # Colaboradores da empresa
│       ├── notificacoes/       # Notificações in-app + e-mail (Celery)
│       └── relatorios/         # Geração PDF (WeasyPrint)
├── frontend/
│   └── src/
│       ├── layouts/            # MainLayout, AuthLayout, PublicLayout
│       ├── pages/
│       │   ├── admin/          # Páginas PROINFRA
│       │   ├── engenheiro/     # Páginas Engenheiro
│       │   ├── empresa/        # Páginas Empresa
│       │   └── publico/        # Painel público sem login
│       ├── stores/             # Pinia (auth, obras, notificacoes)
│       └── services/           # Axios wrappers por recurso
├── nginx/nginx.conf
├── docker-compose.yml          # Produção
├── docker-compose.dev.yml      # Desenvolvimento
├── .env.example
├── check.sh                    # Verificação pré-deploy
├── AGENTS.md                   # Guidelines para agentes de IA
├── PROJECT.md                  # Especificação técnica completa
└── TODOLIST.md                 # Lista de tarefas por fase
```

---

## 📚 Documentação

| Arquivo | Conteúdo |
|---------|----------|
| [`PROJECT.md`](./PROJECT.md) | Especificação técnica completa: modelos, API, frontend, infra, identidade visual |
| [`TODOLIST.md`](./TODOLIST.md) | Lista de tarefas em 13 fases para implementação do sistema |
| [`AGENTS.md`](./AGENTS.md) | Guidelines e convenções para agentes de IA que trabalharão no projeto |

---

## 📊 Formato Excel OrcaFascio

Os arquivos de orçamento e cronograma são exportados pelo **OrcaFascio** (software de orçamentação da UFSM).

### Orçamento (`example-assets/Orcamento_exemplo.xlsx`)

- **Linhas 4–5:** cabeçalho da tabela
- **A partir da linha 6:** dados dos itens
- **Colunas identificadas por cabeçalho** (case-insensitive, tolerante a variações):
  - `Código`, `Descrição`, `Un.`, `Qtd.`, `P. Unit.`, `Total`, `MO`, `MAT.`, `BDI`
- **Hierarquia:** itens sem ponto (`1`, `2`) são **itens pai**; itens com ponto (`1.1`, `1.2`) são **subitens**
- **Medições** só permitem lançar quantidade em **subitens** (itens folha)

### Cronograma (`example-assets/Cronograma_exemplo.xlsx`)

- Estrutura similar ao orçamento
- Colunas mensais identificadas por padrão de data no cabeçalho
- O campo `dados_mensais` armazena percentuais/valores por coluna de período

### Exemplo de importação

```bash
# Via interface web (PROINFRA ou Engenheiro vinculado):
# → Acesse a obra → Orçamento → Importar Planilha

# Via API diretamente:
curl -X POST "http://localhost/api/v1/obras/{id}/orcamento/importar/" \
  -H "Authorization: Bearer <token>" \
  -F "arquivo=@example-assets/Orcamento_exemplo.xlsx"
```

---

## 🗃️ Backup, Dump e Migração (Local ↔ Remoto)

### Como funciona a arquitetura de backup

O sistema gera pacotes unificados (`.tar.gz`) contendo **tudo o que é necessário para reconstruir o ambiente**:

- `database.sql` — dump completo do PostgreSQL (`pg_dump --clean --if-exists --no-owner --no-privileges`)
- `s3_data/` — todos os arquivos do bucket local no **RustFS** (fotos, vídeos, áudios, documentos, orçamentos, medições)
- `manifest.json` — metadados do dump (data UTC, banco, bucket, serviço de storage)

O fluxo envolve dois componentes distintos:

1. **Script de host (`./dump.sh`):** executa `pg_dump` no container `db`, copia os arquivos do container `rustfs`, gera `dumps/ddo_dump_YYYYMMDD_HHMMSS.tar.gz`, aplica a retenção local e — com `--remote` ou `REMOTE_BACKUP_ENABLED=True` — aciona o comando `backup_to_s3` dentro do container `backend`.
2. **Management command (`python manage.py backup_to_s3`):** envia o `.tar.gz` para o bucket S3 remoto (prefixo `ddo_backups/`) e expurga arquivos remotos mais antigos que `REMOTE_BACKUP_RETENTION_DAYS`.

> **⚠️ ATENÇÃO CRÍTICA (Celery Beat vs. Crontab):**  
> A task agendada do **Celery Beat** (`apps.auditoria.tasks.executar_backup_remoto_agendado`, às 12:00 e 21:00 BRT) **apenas executa `backup_to_s3`**, ou seja, faz upload do arquivo `.tar.gz` mais recente já existente em `dumps/`. **Ela não gera um dump novo.**  
> Sem o **crontab no servidor host** executando `./dump.sh --remote`, o Celery ficará reenviando indefinidamente o mesmo dump antigo. **Configurar o cron no host é obrigatório em produção.**

---

### Variáveis de Ambiente (`.env`)

Defina as variáveis abaixo no `.env` na raiz do projeto (e reinicie o backend com `make restart-be` após alterar):

```dotenv
# ── Backup Remoto Off-Site (Backblaze B2 / Cloudflare R2 / AWS S3) ───────
REMOTE_BACKUP_ENABLED=True
REMOTE_BACKUP_S3_ENDPOINT=https://s3.us-east-005.backblazeb2.com
REMOTE_BACKUP_S3_REGION=us-east-005
REMOTE_BACKUP_S3_BUCKET=seu-bucket-backup
REMOTE_BACKUP_S3_ACCESS_KEY=sua_access_key_ou_keyID
REMOTE_BACKUP_S3_SECRET_KEY=sua_secret_key_ou_applicationKey
REMOTE_BACKUP_RETENTION_DAYS=7

# Opcional — retenção dos arquivos locais em dumps/ (padrão: 7 dias)
LOCAL_BACKUP_RETENTION_DAYS=7
```

#### Referência de Variáveis e Endpoints S3

| Variável | Obrigatória | Descrição / Formato |
|----------|-------------|---------------------|
| `REMOTE_BACKUP_ENABLED` | Sim | `True` habilita upload automático no `dump.sh` e agenda o envio no Celery Beat. |
| `REMOTE_BACKUP_S3_ENDPOINT` | Sim | URL da API S3 do provedor (ver exemplos abaixo). |
| `REMOTE_BACKUP_S3_REGION` | Sim | Região do bucket (ex.: `us-east-005` no Backblaze B2, `auto` no Cloudflare R2, `sa-east-1` na AWS). |
| `REMOTE_BACKUP_S3_BUCKET` | Sim | Nome exato do bucket remoto já criado no provedor. |
| `REMOTE_BACKUP_S3_ACCESS_KEY` | Sim | Chave de acesso da API S3 (`keyID` no Backblaze B2 / Access Key ID no R2 e AWS). |
| `REMOTE_BACKUP_S3_SECRET_KEY` | Sim | Chave secreta da API S3 (`applicationKey` no Backblaze B2 / Secret Access Key no R2 e AWS). |
| `REMOTE_BACKUP_RETENTION_DAYS` | Não | Dias de retenção no bucket remoto antes do expurgo automático (padrão: `7`). |
| `LOCAL_BACKUP_RETENTION_DAYS` | Não | Dias de retenção dos `.tar.gz` locais em `dumps/` (padrão: `7`). |

#### Exemplos de Endpoint por Provedor

| Provedor | `REMOTE_BACKUP_S3_ENDPOINT` | `REMOTE_BACKUP_S3_REGION` | Onde gerar credenciais |
|----------|-----------------------------|---------------------------|------------------------|
| **Backblaze B2** | `https://s3.<regiao>.backblazeb2.com` (ex.: `https://s3.us-east-005.backblazeb2.com`) | `<regiao>` (ex.: `us-east-005`) | Console B2 → *Application Keys* → *Add a New Application Key* (escopo no bucket, *Read and Write*) |
| **Cloudflare R2** | `https://<account_id>.r2.cloudflarestorage.com` | `auto` | Dashboard Cloudflare → *R2* → *Manage R2 API Tokens* (*Object Read & Write* no bucket) |
| **AWS S3** | `https://s3.<regiao>.amazonaws.com` | `<regiao>` (ex.: `sa-east-1`) | IAM → Usuário/Role com política de acesso ao bucket |

#### Permissões Mínimas da Chave S3

A chave configurada precisa das 4 permissões abaixo no bucket de destino (testadas automaticamente por `make test-s3-remote`):

- `s3:PutObject` (envio do `.tar.gz`)
- `s3:GetObject` (validação de leitura)
- `s3:ListBucket` (listagem para política de retenção)
- `s3:DeleteObject` (expurgo de backups antigos)

```bash
# Validar endpoint, credenciais e todas as 4 permissões acima:
make test-s3-remote
```

---

### Agendamento Obrigatório no Servidor (Crontab)

Para que **novos dumps** sejam gerados e enviados automaticamente todos os dias, configure o crontab do usuário que possui permissão para executar `docker` no servidor (`crontab -e`):

```cron
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# Backup diário DDO-UFSM (PostgreSQL + RustFS + upload S3 remoto)
# Atenção ao fuso do servidor: se o host estiver em UTC, 14:45/23:45 UTC = 11:45/20:45 BRT
45 14,23 * * * /usr/bin/flock -n /tmp/ddo-backup.lock /bin/bash -c "cd /opt/ddo-ufsm && echo \"=== \$(date -u +\%Y-\%m-\%dT\%H:\%M:\%SZ) ===\" && ./dump.sh --remote" >> /opt/ddo-ufsm/dumps/backup-cron.log 2>&1
```

**Boas práticas aplicadas nessa linha:**
- `PATH` explícito garante que `docker` e `flock` sejam encontrados pelo daemon `cron`.
- `flock -n /tmp/ddo-backup.lock` impede execução simultânea caso um dump anterior ainda esteja rodando.
- Horário **15 minutos antes** do Celery Beat (`11:45` e `20:45` BRT vs. `12:00` e `21:00` BRT) evita concorrência de leitura/escrita no arquivo `.tar.gz`.
- Verifique o fuso horário do servidor com `timedatectl` antes de definir as horas (se o host estiver em `America/Sao_Paulo`, use `45 11,20 * * *`).
- Confirme que o serviço está ativo com `systemctl is-active cron`.

---

### Operação Manual, Restauração e Verificação

#### Exportação e Restauração Unificada

```bash
# 1. Gerar dump completo local (cria dumps/ddo_dump_YYYYMMDD_HHMMSS.tar.gz)
make dump

# 2. Gerar dump e enviar imediatamente para o bucket S3 remoto
make dump-remote

# 3. Enviar um dump específico já existente para o S3 remoto
docker compose exec backend python manage.py backup_to_s3 --file /app/dumps/ddo_dump_YYYYMMDD_HHMMSS.tar.gz --retention-days 7

# 4. Restaurar dump completo (PostgreSQL + RustFS) no ambiente local ou remoto
make import-dump ddo_dump_YYYYMMDD_HHMMSS.tar.gz
# ou passando o caminho completo:
make import-dump dumps/ddo_dump_YYYYMMDD_HHMMSS.tar.gz
```

#### Verificação e Monitoramento

```bash
# Verificar últimos logs do cron de backup
tail -n 50 dumps/backup-cron.log

# Conferir dumps locais recentes e tamanhos
ls -lh dumps/

# Conferir crontab ativo
crontab -l

# Testar conectividade/permissões S3 remoto
make test-s3-remote
```

#### Backup Manual por Camada (Emergência)

```bash
# PostgreSQL — exportar
docker compose exec -T db pg_dump -U "$DB_USER" "$DB_NAME" > backup_$(date +%Y%m%d).sql

# PostgreSQL — restaurar
cat backup_YYYYMMDD.sql | docker compose exec -T db psql -U "$DB_USER" "$DB_NAME"

# Storage S3 Local (RustFS) — exportar volume
docker run --rm -v ddo-ufsm_s3_data:/data -v "$(pwd)/dumps:/backup" alpine tar czf /backup/s3_data_$(date +%Y%m%d).tar.gz -C /data .
```

---

## ⚙️ Management Commands

```bash
# Criar usuário PROINFRA inicial
docker compose exec backend python manage.py create_admin

# Verificar configuração Django
docker compose exec backend python manage.py check

# Listar tarefas Celery agendadas
docker compose exec backend python manage.py celery_beat list
```

---

## 🎨 Identidade Visual

O sistema segue a identidade visual oficial da UFSM (extraída do CSS oficial em `ufsm.br`):

| Token | Hex | Uso |
|-------|-----|-----|
| Primary — Azul Marinho | `#21376b` | Navbar, botões, destaques |
| Secondary — Azul Info | `#007abb` | Links, informações |
| Positive — Verde | `#198754` | Aprovado, sucesso |
| Negative — Vermelho | `#dc3545` | Erro, cancelado |
| Warning — Amarelo | `#ffc107` | Alerta, retornado |

**Fonte:** [Rawline](https://rawline.netlify.app/) (fonte oficial da UFSM, SIL OFL 1.1)

---

## 🤝 Contribuindo

Este é um sistema interno da UFSM/PROINFRA. Para contribuir:

1. Leia [`AGENTS.md`](./AGENTS.md) e [`PROJECT.md`](./PROJECT.md) antes de qualquer alteração
2. Consulte [`TODOLIST.md`](./TODOLIST.md) para ver o que está pendente
3. Execute `./check.sh` antes de qualquer commit
4. Siga as convenções de código descritas no `AGENTS.md`

---

## 📄 Licença

Sistema de uso interno — Universidade Federal de Santa Maria / PROINFRA.  
Todos os direitos reservados.

---

<div align="center">
  <sub>Desenvolvido para a Pró-Reitoria de Infraestrutura (PROINFRA) — UFSM • Santa Maria, RS</sub>
</div>
