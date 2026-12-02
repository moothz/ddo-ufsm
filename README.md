<div align="center">

<img src="https://www.ufsm.br/app/themes/ufsm/images/brasao.svg" width="80" alt="Brasão UFSM" />

# Sistema Diário de Obras (DDO)

**Instância oficial em produção (UFSM):** [controledeobras.ufsm.br](https://controledeobras.ufsm.br/)

Sistema web de fiscalização, medição e acompanhamento de obras públicas, desenvolvido pela Pró-Reitoria de Infraestrutura (PROINFRA) da Universidade Federal de Santa Maria (UFSM).

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?style=flat-square&logo=django&logoColor=white)](https://djangoproject.com)
[![Vue.js](https://img.shields.io/badge/Vue-3.x-4FC08D?style=flat-square&logo=vue.js&logoColor=white)](https://vuejs.org)
[![Quasar](https://img.shields.io/badge/Quasar-2.x-1976D2?style=flat-square&logo=quasar&logoColor=white)](https://quasar.dev)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=flat-square&logo=postgresql&logoColor=white)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://docker.com)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg?style=flat-square)](./LICENSE)

</div>

## Sobre o projeto

O Sistema Diário de Obras (DDO) foi desenvolvido pela Pró-Reitoria de Infraestrutura (PROINFRA) da Universidade Federal de Santa Maria para digitalizar e centralizar a fiscalização de obras contratadas. A aplicação permite implantação independente em outras universidades, institutos federais e órgãos públicos, com identidade visual, denominação institucional, cor primária e logomarca configuráveis por meio de variáveis de ambiente e do painel administrativo.

Empresas contratadas registram diários de obra, colaboradores e boletins de medição. Fiscais técnicos acompanham a execução em campo, registram vistorias, analisam medições e emitem relatórios em PDF. A aplicação funciona em navegadores de desktop e dispositivos móveis (PWA) e oferece portal público de transparência sem exigência de autenticação.

### Funcionalidades principais

- **Diário de obras digital:** registro de expediente, marcação de dia trabalhado/não trabalhado (com estatísticas no dashboard), condições climáticas, equipe presente, fotos, vídeos, áudios, visto fiscal, comentários restritos aos fiscais e botões de resposta rápida configuráveis.
- **Fluxo de medições:** estados de rascunho, submissão pela empresa, retorno com justificativa obrigatória, aprovação imutável e reabertura restrita ao fiscal vinculado; preenchimento por quantidade ou percentual e vínculo único com vistoria de pré-medição.
- **Orçamento, aditivos, reajustes e cronograma:** importação de planilhas Excel no padrão OrcaFascio (orçamento com subitens multinível, termos aditivos financeiros, reajustes contratuais com medições/PDFs dedicados e cronograma físico-financeiro) com cálculo dinâmico de saldo.
- **Vistorias e alertas em campo:** vistorias ordinárias e de pré-medição com pareceres individuais por fiscal, documentação fotográfica com privacidade por foto (privada por padrão) e botão para reportar problema em obra com alerta urgente por e-mail.
- **Mensagens e avisos por obra:** canais de comunicação separados (*somente fiscais* e *fiscais + empresa*) com exportação do histórico de conversas em PDF.
- **Efetivo e equipe da empresa:** cadastro de colaboradores alocados na obra, preposto, múltiplos e-mails de notificação, logomarca da empresa nos relatórios e acesso individual de membros da equipe por CPF.
- **Painéis gerenciais:** percentual executado, valor acumulado, estatísticas de dias trabalhados, dados da empresa/preposto e gráfico comparativo entre cronograma previsto e realizado.
- **Gestão documental:** organização em pastas com controle individual de visibilidade pública, links externos (ex.: Google Drive), importação/exportação em ZIP e controle de visibilidade das abas por obra.
- **Notificações inteligentes:** alertas internos na interface com filtro por obras sob fiscalização e envio opcional por e-mail para eventos de diário, medição, vistoria, problemas urgentes e diários em atraso.
- **Relatórios em PDF (WeasyPrint):** diário de obras, extrato de medições, orçamento acumulado, termos aditivos, demonstrativo de reajustes, vistorias e histórico de chat da obra, adaptados à logomarca e cor primária da instituição e à logo da empresa.
- **Portal público de transparência:** consulta aberta sem login às obras, foto principal, progresso físico-financeiro, diários públicos, galeria fotográfica filtrada por visibilidade e documentos liberados, respeitando as abas habilitadas por obra.
- **Multi-instituição, auditoria e backups:** personalização em tempo real de identidade visual pelo painel (nome, sigla, órgão, cor primária e brasão), assistente interativo de instalação (`setup.sh`), trilha de auditoria, acesso assistido pelo administrador para suporte a perfis e backup automático completo (PostgreSQL + RustFS/S3) com retenção local e envio opcional para S3 remoto.

## Perfis de acesso

| Perfil | Identificador de login | Escopo de atuação |
|--------|------------------------|-------------------|
| Administração (chave interna `proinfra`) | Nome de usuário (`ADMIN_USERNAME`) | Gerenciamento completo de obras, fiscais, empresas, auditoria e configurações institucionais |
| Engenheiro / Fiscal | Matrícula (campo `siape`) | Visualização de todas as obras cadastradas e edição restrita às obras em que está vinculado |
| Empresa contratada | CNPJ (14 dígitos) ou CPF de membro (11 dígitos) | Acesso e publicação restritos às obras vinculadas à própria empresa |
| Público | Sem autenticação | Consulta a dados básicos, fotos e documentos marcados como públicos |

## Stack tecnológica

### Backend

| Tecnologia | Versão | Finalidade |
|------------|--------|------------|
| Python | 3.12+ | Interpretador |
| Django | 5.x | Framework web |
| Django REST Framework | 3.15+ | API REST |
| djangorestframework-simplejwt | 5.x | Autenticação JWT com rotação e blacklist |
| Celery e Redis | 5.x / 7.x | Filas assíncronas, envio de e-mails e rotinas agendadas |
| WeasyPrint | latest | Geração de relatórios em PDF |
| openpyxl | latest | Leitura de planilhas Excel |
| django-storages e RustFS | latest | Armazenamento de objetos compatível com S3 |
| PostgreSQL | 16+ | Banco de dados relacional |

### Frontend

| Tecnologia | Versão | Finalidade |
|------------|--------|------------|
| Vue 3 | 3.4+ | Interface reativa |
| Quasar Framework | 2.x | Componentes de interface e suporte a PWA |
| Pinia | 2.x | Gerenciamento de estado |
| Axios | latest | Comunicação HTTP com renovação automática de token |
| Chart.js e vue-chartjs | latest | Gráficos de execução e cronograma |

### Infraestrutura

| Tecnologia | Finalidade |
|------------|------------|
| Docker e Docker Compose | Empacotamento e orquestração dos serviços |
| Nginx | Proxy reverso e distribuição dos arquivos estáticos do frontend |
| RustFS | Armazenamento S3 auto-hospedado para fotos, documentos e logomarcas |
| Redis | Broker do Celery e cache |

## Arquitetura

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

## Implantação para novas instituições

### Pré-requisitos

- [Docker](https://docs.docker.com/get-docker/) 24 ou superior
- [Docker Compose](https://docs.docker.com/compose/) v2 (`docker compose`)
- Git
- Utilitário `make` (opcional, utilizado para atalhos operacionais)

### Instalação guiada (recomendada)

O repositório inclui o assistente interativo `setup.sh`, acessível via `make setup`, para conduzir a primeira implantação sem edição manual do arquivo `.env`.

Antes de iniciar, reúna as seguintes informações:

- Dados obrigatórios: nome e sigla da instituição, nome e sigla do órgão responsável (padrão `PROINFRA`), domínio ou endereço IP de acesso, porta HTTP e credenciais do administrador inicial (login, nome exibido, e-mail e senha).
- Dados opcionais: credenciais SMTP para disparo de e-mails e credenciais de um bucket S3 externo (Cloudflare R2, Backblaze B2 ou AWS S3) para cópia remota de backups. Ambos podem ser omitidos na instalação inicial e configurados posteriormente.

Execute os comandos:

```bash
git clone https://github.com/moothz/ddo-ufsm.git
cd ddo-ufsm
make setup   # ou ./setup.sh caso não tenha make instalado
```

O assistente valida a presença do Docker, apresenta o checklist de dados, solicita confirmação para prosseguir e gera automaticamente segredos fortes para `SECRET_KEY`, `DB_PASSWORD` e `S3_STORAGE_SECRET_KEY`. Caso já exista um arquivo `.env`, o script oferece a criação de uma cópia de segurança com data e hora antes de sobrescrevê-lo.

Ao final da coleta, o `setup.sh` grava o arquivo `.env` com permissão `600` e oferece executar automaticamente a compilação das imagens, a inicialização dos containers, a aplicação das migrations, a criação do usuário administrador (`create_admin`), a coleta de estáticos e a criação do bucket no RustFS.

### Instalação manual

Para configurar o ambiente sem o assistente interativo:

1. Clone o repositório e copie o modelo de variáveis de ambiente:

```bash
git clone https://github.com/moothz/ddo-ufsm.git
cd ddo-ufsm
cp .env.example .env
```

2. Edite o arquivo `.env` com os dados da instituição, credenciais do banco, credenciais do RustFS e dados do administrador inicial.
3. Valide a configuração antes da compilação:

```bash
chmod +x check.sh
./check.sh
```

4. Construa e inicie os serviços:

```bash
# Produção
docker compose up -d --build

# Desenvolvimento (com hot-reload)
docker compose -f docker-compose.dev.yml up -d
```

5. Inicialize o banco de dados, os arquivos estáticos, o administrador e o bucket S3 local:

```bash
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py collectstatic --noinput
docker compose exec backend python manage.py create_admin
./create_bucket.sh
```

### URLs padrão após a inicialização

| Serviço | Endereço padrão |
|---------|-----------------|
| Interface web (produção) | `http://localhost:6005` ou endereço definido em `SITE_URL` |
| Interface web (desenvolvimento) | `http://localhost:8085` |
| API REST | `http://localhost:6005/api/v1/` |
| Identidade pública da instituição | `http://localhost:6005/api/v1/publico/identidade/` |
| Django Admin | `http://localhost:6005/django-admin/` |
| Console RustFS | `http://localhost:9101` |

### Personalização da identidade visual pelo painel administrativo

Após o primeiro acesso com a conta administrativa, abra o menu Configurações (`/admin/configuracoes`). Na seção Identidade Visual e Institucional é possível alterar em tempo real, sem recompilar containers:

- Logomarca ou brasão da instituição (PNG, JPG, WEBP, GIF ou SVG), armazenado no RustFS e exibido no cabeçalho da aplicação, na tela de login, no portal público e no cabeçalho de todos os relatórios PDF.
- Nome completo e sigla da instituição.
- Nome e sigla do órgão responsável (o valor de `orgao_sigla` define também o rótulo da aba administrativa na tela de login).
- Nome do setor ou coordenação utilizado em assinaturas de e-mail e localização padrão exibida quando uma obra não tiver endereço informado.
- Cor primária em formato hexadecimal (`#RRGGBB`), aplicada automaticamente aos menus, botões, gráficos, e-mails HTML e cabeçalhos dos PDFs.

Caso nenhuma logomarca seja enviada no painel, os relatórios PDF exibem um selo tipográfico com a sigla institucional definida. Para instalações configuradas com sigla `UFSM`, o brasão institucional incluso em `backend/apps/relatorios/assets/ufsm_brasao.png` atua como padrão até que outra imagem seja cadastrada.

### Integração com proxy reverso e HTTPS em produção

Em ambiente de produção acessível pela internet, recomenda-se manter um proxy reverso externo (Nginx, Caddy, Traefik ou Apache) terminando TLS/HTTPS e encaminhando requisições HTTP para a porta configurada em `PORT` no `.env` (por exemplo, `6005`), preservando os cabeçalhos `Host`, `X-Forwarded-For` e `X-Forwarded-Proto`.

No arquivo `.env` de produção, ajuste os parâmetros de domínio e segurança:

```dotenv
DEBUG=False
HOST=obras.instituicao.edu.br
PORT=6005
SITE_URL=https://obras.instituicao.edu.br
ALLOWED_HOSTS=localhost,127.0.0.1,backend,nginx,obras.instituicao.edu.br
CORS_ALLOWED_ORIGINS=https://obras.instituicao.edu.br
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
DJANGO_SETTINGS_MODULE=config.settings.production
```

A variável `SITE_URL` define o endereço base usado nos links dos e-mails enviados aos fiscais e às empresas contratadas.

## Variáveis de ambiente

O arquivo `.env.example` lista todos os parâmetros aceitos. Valores que contenham espaços ou caracteres especiais devem permanecer entre aspas duplas para compatibilidade com scripts shell (`check.sh`, `dump.sh` e `import-dump.sh`).

```dotenv
# ── Identidade Institucional (defaults iniciais) ────────────────────────
INSTITUICAO_NOME="Universidade Exemplo"
INSTITUICAO_SIGLA=UNIV
ORGAO_NOME="Pró-Reitoria de Infraestrutura"
ORGAO_SIGLA=PROINFRA
SETOR_NOME="Coordenação de Obras"
INSTITUICAO_CAMPUS_PADRAO="Campus Sede"
SISTEMA_NOME="Diário de Obras"
COR_PRIMARIA=#21376b
TIME_ZONE=America/Sao_Paulo

# ── Django e Rede ───────────────────────────────────────────────────────
SECRET_KEY=chave_aleatoria_forte
DEBUG=False
HOST=localhost
PORT=6005
SITE_URL=http://localhost:6005
ALLOWED_HOSTS=localhost,127.0.0.1,backend,nginx
CORS_ALLOWED_ORIGINS=http://localhost:6005

# ── Banco de Dados (PostgreSQL) ─────────────────────────────────────────
DB_NAME=ddo_db
DB_USER=ddo_user
DB_PASSWORD=senha_forte_banco
DB_HOST=db
DB_PORT=5432

# ── Storage S3 Local (RustFS) ───────────────────────────────────────────
S3_STORAGE_ENDPOINT=http://rustfs:9000
S3_STORAGE_PUBLIC_URL=/s3/
S3_STORAGE_ACCESS_KEY=s3localadmin
S3_STORAGE_SECRET_KEY=senha_forte_s3
S3_STORAGE_BUCKET=ddo-storage

# ── Admin Inicial (executado via make superadmin) ───────────────────────
ADMIN_USERNAME=proinfra
ADMIN_NAME="Administrador PROINFRA"
ADMIN_PASSWORD=troque_em_producao
ADMIN_EMAIL=admin@instituicao.gov.br

# ── E-mail / SMTP (opcional) ────────────────────────────────────────────
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
DEFAULT_FROM_EMAIL="Diário de Obras <noreply@localhost>"

# ── Celery e Upload ─────────────────────────────────────────────────────
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
MAX_UPLOAD_SIZE_MB=50
```

## Configuração de e-mail institucional (opcional)

O envio de e-mails é opcional. Quando `EMAIL_HOST_PASSWORD` permanece vazio, o Django utiliza `django.core.mail.backends.console.EmailBackend` automaticamente e o sistema opera normalmente com notificações internas na interface.

Para habilitar disparos SMTP em contas Google Workspace ou Gmail, o provedor exige autenticação por Senha de App:

1. Acesse [https://myaccount.google.com/](https://myaccount.google.com/) com a conta institucional remetente.
2. Em Segurança, ative a Verificação em duas etapas (2FA).
3. Acesse [https://myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords), informe um nome para o aplicativo (por exemplo, `Diario de Obras`) e gere a senha de 16 caracteres.
4. Preencha as variáveis no `.env` sem espaços na senha gerada:

```dotenv
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=obras@instituicao.edu.br
EMAIL_HOST_PASSWORD=abcdefghijklmnop
DEFAULT_FROM_EMAIL="Diário de Obras <obras@instituicao.edu.br>"
```

5. Reinicie os processos backend e Celery:

```bash
make restart-be
```

6. Valide o envio diretamente pela tela Configurações (`/admin/configuracoes`), na opção de teste de disparo SMTP. Instituições que utilizem Microsoft 365 ou servidor SMTP próprio devem ajustar `EMAIL_HOST`, `EMAIL_PORT` e `EMAIL_USE_TLS` conforme orientação da equipe de TI local.

## Desenvolvimento local

Para executar o frontend com hot-reload fora do Docker enquanto o backend permanece ativo:

```bash
cd frontend
npm install
npm run dev
```

Para iniciar o ambiente completo de desenvolvimento em containers:

```bash
make dev
```

## Comandos rápidos (`Makefile` e `check.sh`)

| Comando | Descrição |
|---------|-----------|
| `make help` | Lista todos os comandos disponíveis |
| `make setup` | Executa o assistente interativo de configuração inicial (`./setup.sh`) |
| `make check` | Executa as verificações de integridade (`./check.sh`) |
| `make update-git` | Obtém atualizações do repositório, executa migrations, testes, `check.sh` e recompila os containers |
| `make frontend` | Reconstrói o bundle SPA do frontend e reinicia o Nginx |
| `make backend` | Reconstrói os containers backend, Celery e Celery-Beat |
| `make restart-be` | Reinicia backend, Celery e Celery-Beat sem rebuild |
| `make build` | Reconstrução completa de todas as imagens e containers |
| `make up` / `make down` | Inicia ou encerra todos os serviços em segundo plano |
| `make restart` | Reinicia todos os containers sem rebuild |
| `make migrate` | Aplica migrations pendentes no PostgreSQL |
| `make makemigrations` | Gera novas migrations a partir dos models Django |
| `make superadmin` | Cria ou atualiza o usuário administrador inicial (`create_admin`) |
| `make collectstatic` | Coleta arquivos estáticos do Django |
| `make dump` | Exporta banco PostgreSQL e arquivos do RustFS para `.tar.gz` em `dumps/` |
| `make dump-remote` | Gera dump local e envia para o bucket S3 remoto configurado |
| `make test-s3-remote` | Valida conectividade e permissões no bucket S3 remoto |
| `make import-dump <arquivo>` | Restaura PostgreSQL e storage RustFS a partir de um arquivo `.tar.gz` |
| `make docs` | Converte os arquivos `.md` do projeto para PDF em `docs/` |
| `make dev` / `make dev-down` | Inicia ou encerra o ambiente de desenvolvimento com hot-reload |
| `make logs` | Exibe logs combinados de todos os containers |
| `make logs-backend` | Exibe logs do Django/Gunicorn |
| `make logs-nginx` | Exibe logs do Nginx |
| `make shell-backend` | Abre terminal bash no container backend |
| `make test` | Executa a suíte de testes automatizados do Django |
| `make clean` | Encerra containers e remove volumes locais |

### Uso do script `check.sh`

O script `./check.sh` verifica sintaxe Python, presença de variáveis obrigatórias no `.env`, validade dos arquivos Docker Compose, migrations pendentes e `manage.py check`:

```bash
# Somente verificação de integridade
./check.sh

# Verificação seguida de rebuild completo
./check.sh run

# Verificação seguida de rebuild apenas do frontend
./check.sh frontend   # ou: ./check.sh fe

# Verificação seguida de rebuild apenas do backend
./check.sh backend    # ou: ./check.sh be

# Verificação seguida de inicialização do ambiente de desenvolvimento
./check.sh dev
```

## Estrutura do repositório

```
ddo-ufsm/
├── backend/
│   ├── config/                 # Settings Django (base, development, production) e URLs
│   └── apps/
│       ├── accounts/           # Usuários, perfis (admin, engenheiro, empresa) e create_admin
│       ├── obras/              # Obras, documentos, pastas, mensagens e portal público
│       ├── diarios/            # Diários de obra, anexos, visto e comentários
│       ├── medicoes/           # Medições, itens e fluxo de aprovação
│       ├── orcamentos/         # Orçamentos, aditivos, reajustes e importador Excel
│       ├── cronogramas/        # Cronograma físico-financeiro e importador Excel
│       ├── vistorias/          # Vistorias de campo, pareceres e problemas reportados
│       ├── colaboradores/      # Efetivo / colaboradores das contratadas
│       ├── notificacoes/       # Notificações, ConfiguracaoSistema, identidade e e-mails
│       ├── relatorios/         # Geração de relatórios PDF (WeasyPrint)
│       └── auditoria/          # Trilhas de auditoria e rotinas de backup
├── frontend/
│   └── src/
│       ├── boot/               # Axios, Pinia e inicialização da identidade visual
│       ├── layouts/            # MainLayout, AuthLayout e PublicLayout
│       ├── pages/
│       │   ├── admin/          # Gestão de obras, fiscais, empresas e configurações
│       │   ├── engenheiro/     # Painel de fiscalização
│       │   ├── empresa/        # Painel da empresa contratada
│       │   └── publico/        # Portal público sem login
│       ├── stores/             # Pinia (auth, identidade, notificacoes, obras)
│       └── services/           # Cliente central de chamadas à API
├── nginx/nginx.conf
├── docker-compose.yml          # Produção
├── docker-compose.dev.yml      # Desenvolvimento
├── .env.example
├── setup.sh                    # Assistente guiado de configuração inicial
├── check.sh                    # Verificação pré-deploy
├── dump.sh / import-dump.sh    # Exportação e restauração completa
├── create_bucket.sh            # Criação inicial do bucket no RustFS
├── Makefile
├── AGENTS.md                   # Diretrizes técnicas do repositório
├── PROJECT.md                  # Especificação técnica completa
└── TODOLIST.md                 # Registro de entregas por fase
```

## Documentação complementar

| Arquivo | Conteúdo |
|---------|----------|
| [`PROJECT.md`](./PROJECT.md) | Especificação técnica de modelos, API, frontend, infraestrutura e identidade visual |
| [`TODOLIST.md`](./TODOLIST.md) | Planejamento de tarefas por fase de implementação |
| [`AGENTS.md`](./AGENTS.md) | Convenções de arquitetura, segurança e operação do repositório |

## Formato Excel OrcaFascio

Os arquivos de orçamento e cronograma seguem o formato exportado pelo OrcaFascio. Arquivos de referência estão disponíveis em `example-assets/`.

### Orçamento (`example-assets/Orcamento_exemplo.xlsx`)

As linhas 4 e 5 compõem o cabeçalho e os itens começam na linha 6. O importador identifica as colunas pelo texto do cabeçalho (`Código`, `Descrição`, `Un.`, `Qtd.`, `P. Unit.`, `Total`, `MO`, `MAT.`, `BDI`), sem depender da posição fixa das letras das colunas. Códigos sem ponto (`1`, `2`) representam grupos totalizadores (itens pai) e códigos com ponto (`1.1`, `1.2`) representam subitens executáveis. O lançamento de quantidades em medições é permitido somente nos subitens.

### Cronograma (`example-assets/Cronograma_exemplo.xlsx`)

Segue estrutura semelhante à do orçamento, com colunas mensais identificadas por padrão de data no cabeçalho. O campo `dados_mensais` armazena os percentuais e valores previstos por período.

### Exemplo de importação via API

```bash
curl -X POST "http://localhost:6005/api/v1/obras/{id}/orcamento/importar/" \
  -H "Authorization: Bearer <token>" \
  -F "arquivo=@example-assets/Orcamento_exemplo.xlsx"
```

## Backup, dump e migração

### Rotina automática integrada

A rotina de backup opera dentro do Docker Compose por meio do Celery Beat, sem necessidade de `crontab` externo no servidor host.

Diariamente às 12h00 e às 21h00 (conforme `TIME_ZONE`), o Celery Beat aciona `apps.auditoria.tasks.executar_backup_remoto_agendado`, que executa `python manage.py backup_to_s3 --generate --skip-remote-if-unconfigured`:

1. Gera um arquivo compactado em `dumps/ddo_dump_YYYYMMDD_HHMMSS.tar.gz` contendo `database.sql` (gerado via `pg_dump --clean --if-exists --no-owner --no-privileges`), `s3_data/<bucket>/` (cópia do volume RustFS montado em `/rustfs_data:ro`, com alternativa pela API S3) e `manifest.json`.
2. Remove arquivos locais `ddo_dump_*.tar.gz` mais antigos que `LOCAL_BACKUP_RETENTION_DAYS` (padrão de 7 dias).
3. Envia o arquivo para `s3://<REMOTE_BACKUP_S3_BUCKET>/ddo_backups/` e aplica retenção de `REMOTE_BACKUP_RETENTION_DAYS` quando `REMOTE_BACKUP_ENABLED=True` e as credenciais S3 remotas estiverem definidas. Caso contrário, encerra sem erro preservando o backup local.
4. Utiliza bloqueio em `/tmp/ddo_backup.lock` para impedir execuções simultâneas.

### Variáveis de backup no `.env`

```dotenv
LOCAL_BACKUP_RETENTION_DAYS=7

REMOTE_BACKUP_ENABLED=False
REMOTE_BACKUP_S3_ENDPOINT=https://s3.us-east-005.backblazeb2.com
REMOTE_BACKUP_S3_REGION=us-east-005
REMOTE_BACKUP_S3_BUCKET=nome-do-bucket-remoto
REMOTE_BACKUP_S3_ACCESS_KEY=sua_access_key
REMOTE_BACKUP_S3_SECRET_KEY=sua_secret_key
REMOTE_BACKUP_RETENTION_DAYS=7
```

| Variável | Obrigatória | Descrição |
|----------|-------------|-----------|
| `LOCAL_BACKUP_RETENTION_DAYS` | Não | Dias de retenção dos pacotes locais em `dumps/` (padrão `7`) |
| `REMOTE_BACKUP_ENABLED` | Não | `True` ativa envio remoto; `False` (padrão) mantém apenas cópia local |
| `REMOTE_BACKUP_S3_ENDPOINT` | Para remoto | URL da API S3 do provedor |
| `REMOTE_BACKUP_S3_REGION` | Para remoto | Região do bucket (`us-east-005` no Backblaze B2, `auto` no Cloudflare R2, `sa-east-1` na AWS) |
| `REMOTE_BACKUP_S3_BUCKET` | Para remoto | Nome do bucket de destino |
| `REMOTE_BACKUP_S3_ACCESS_KEY` | Para remoto | Chave de acesso (`keyID` no B2 ou Access Key ID no R2/AWS) |
| `REMOTE_BACKUP_S3_SECRET_KEY` | Para remoto | Chave secreta (`applicationKey` no B2 ou Secret Access Key no R2/AWS) |
| `REMOTE_BACKUP_RETENTION_DAYS` | Não | Dias de retenção no bucket remoto (padrão `7`) |

### Endpoints por provedor S3

| Provedor | `REMOTE_BACKUP_S3_ENDPOINT` | `REMOTE_BACKUP_S3_REGION` | Onde gerar credenciais |
|----------|-----------------------------|---------------------------|------------------------|
| Backblaze B2 | `https://s3.<regiao>.backblazeb2.com` | `<regiao>` (ex.: `us-east-005`) | Console B2, Application Keys, escopo no bucket com leitura e escrita |
| Cloudflare R2 | `https://<account_id>.r2.cloudflarestorage.com` | `auto` | Painel Cloudflare, R2, Manage R2 API Tokens com Object Read & Write |
| AWS S3 | `https://s3.<regiao>.amazonaws.com` | `<regiao>` (ex.: `sa-east-1`) | IAM com política restrita ao bucket de destino |

A credencial remota exige as permissões `s3:PutObject`, `s3:GetObject`, `s3:ListBucket` e `s3:DeleteObject`, validadas pelo comando `make test-s3-remote`.

### Operação manual e restauração

```bash
# Gerar dump completo local
make dump

# Gerar dump local e enviar imediatamente ao S3 remoto
make dump-remote

# Executar a rotina agendada manualmente dentro do container
docker compose exec backend python manage.py backup_to_s3 --generate --skip-remote-if-unconfigured

# Restaurar dump completo (PostgreSQL e RustFS)
make import-dump ddo_dump_YYYYMMDD_HHMMSS.tar.gz

# Conferir logs de backup do Celery
docker compose logs --tail=100 celery celery-beat | grep -i backup

# Validar credenciais do bucket S3 remoto
make test-s3-remote
```

Em cenários de emergência por camada isolada:

```bash
# Exportar somente PostgreSQL
docker compose exec -T db pg_dump -U "$DB_USER" "$DB_NAME" > backup_$(date +%Y%m%d).sql

# Restaurar somente PostgreSQL
cat backup_YYYYMMDD.sql | docker compose exec -T db psql -U "$DB_USER" "$DB_NAME"

# Exportar somente volume RustFS
docker run --rm -v ddo-ufsm_s3_data:/data -v "$(pwd)/dumps:/backup" alpine tar czf /backup/s3_data_$(date +%Y%m%d).tar.gz -C /data .
```

## Management commands

```bash
# Criar ou atualizar o usuário administrador inicial
docker compose exec backend python manage.py create_admin

# Validar configuração Django
docker compose exec backend python manage.py check

# Executar backup completo sob demanda
docker compose exec backend python manage.py backup_to_s3 --generate --skip-remote-if-unconfigured
```

## Identidade visual padrão

A cor primária pode ser alterada pelo painel administrativo ou via `COR_PRIMARIA` no `.env`. Os demais tokens seguem a paleta padrão adotada pelo sistema:

| Token | Hex padrão | Aplicação |
|-------|------------|-----------|
| Primary | `#21376b` (customizável) | Barra superior, botões principais, cabeçalhos de e-mail e PDF |
| Secondary | `#007abb` | Ações secundárias e destaques informativos |
| Positive | `#198754` | Medições aprovadas e confirmações |
| Negative | `#dc3545` | Erros, cancelamentos e alertas críticos |
| Warning | `#ffc107` | Medições retornadas e avisos |

A tipografia utiliza a fonte [Rawline](https://rawline.netlify.app/) (licença SIL OFL 1.1).

## Contribuição

Contribuições de outras universidades, institutos federais e órgãos públicos são bem-vindas via **Fork + Pull Request** ou **Issues**.

Antes de propor alterações no código, consulte [`CONTRIBUTING.md`](./CONTRIBUTING.md), [`AGENTS.md`](./AGENTS.md) e [`PROJECT.md`](./PROJECT.md), execute `make test` e valide o ambiente com `./check.sh`.

## Licença e crédito institucional

Este projeto é distribuído sob a licença **[Apache License 2.0](./LICENSE)**, permitindo uso livre, modificação e redistribuição, desde que preservados os avisos de copyright e atribuição institucional descritos em [`NOTICE`](./NOTICE).

Sistema desenvolvido originalmente pela [Pró-Reitoria de Infraestrutura (PROINFRA) da Universidade Federal de Santa Maria (UFSM)](https://www.ufsm.br/pro-reitorias/proinfra).
