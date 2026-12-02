# AGENTS.md — Guidelines para Agentes de IA

> Este arquivo contém instruções, convenções e contexto para modelos de linguagem (Claude, Gemini, GPT, etc.) que trabalharão neste repositório.
> **Leia este arquivo completamente antes de qualquer modificação no código.**

---

## 📋 Leitura Obrigatória Antes de Começar

1. **[`PROJECT.md`](./PROJECT.md)** — Especificação técnica completa: modelos, API, frontend, infra, identidade visual UFSM
2. **[`TODOLIST.md`](./TODOLIST.md)** — Lista de tarefas por fase; consulte antes de implementar qualquer feature
3. **[`Orcamento_exemplo.xlsx`](./example-assets/Orcamento_exemplo.xlsx)** — Arquivo real do OrcaFascio para entender o formato de importação
4. **[`Cronograma_exemplo.xlsx`](./example-assets/Cronograma_exemplo.xlsx)** — Idem para o cronograma
5. **[`Anexo 4 - Modelo de diário de obra.docx`](./example-assets/Anexo%204%20-%20Modelo%20de%20diário%20de%20obra.docx)** — Modelo físico de diário de obra da UFSM (referência para PDF)

---

## 🗺️ Contexto do Projeto

**Sistema:** Diário de Obras PROINFRA UFSM  
**Finalidade:** Fiscalização de obras contratadas pela Universidade Federal de Santa Maria.

### Três tipos de usuário (nunca misturar lógicas):
| Ator | Login | Escopo |
|------|-------|--------|
| `PROINFRA` | username | Superadmin — vê e gerencia tudo |
| `Engenheiro` | SIAPE | Vê todas as obras, edita apenas nas vinculadas |
| `Empresa` | CNPJ | Vê e publica apenas nas obras vinculadas a ela |

---

## 🛠️ Stack e Versões

| Camada | Tecnologia | Versão |
|--------|-----------|--------|
| Backend | Python + Django | 3.12 / 5.x |
| API | Django REST Framework | 3.15+ |
| Auth | djangorestframework-simplejwt | 5.x |
| Armazenamento | RustFS (S3-compatible) via django-storages | latest |
| Tarefas async | Celery + Redis | 5.x / 7.x |
| PDF | WeasyPrint | latest |
| Excel | openpyxl | latest |
| Banco | PostgreSQL | 16+ |
| Frontend | Vue 3 + Quasar Framework | 3.4+ / 2.x |
| Estado | Pinia | 2.x |
| HTTP client | Axios | latest |
| Gráficos | Chart.js + vue-chartjs | latest |
| Deploy | Docker + Docker Compose + Nginx | — |

---

## 📁 Estrutura de Diretórios Esperada

```
ddo-ufsm/
├── backend/
│   ├── config/settings/{base,development,production}.py
│   └── apps/
│       ├── accounts/       ← Usuário, Engenheiro, Empresa
│       ├── obras/          ← Obra, DocumentoObra
│       ├── diarios/        ← Diario, AnexoDiario, ComentarioDiario
│       ├── medicoes/       ← Medicao, ItemMedicao, DocumentoMedicao
│       ├── orcamentos/     ← Orcamento, ItemOrcamento + importers
│       ├── cronogramas/    ← Cronograma, ItemCronograma + importers
│       ├── vistorias/      ← Vistoria, FotoVistoria
│       ├── colaboradores/  ← Colaborador
│       ├── notificacoes/   ← Notificacao + Celery tasks
│       └── relatorios/     ← Geração PDF WeasyPrint
├── frontend/
│   └── src/
│       ├── layouts/        ← MainLayout, AuthLayout, PublicLayout
│       ├── pages/
│       │   ├── admin/      ← Páginas PROINFRA
│       │   ├── engenheiro/ ← Páginas Engenheiro
│       │   ├── empresa/    ← Páginas Empresa
│       │   └── publico/    ← Painel público (sem login)
│       ├── stores/         ← Pinia stores (auth, obras, notificacoes)
│       └── services/       ← Wrappers Axios por recurso
├── nginx/nginx.conf
├── docker-compose.yml
├── .env.example
├── check.sh
├── PROJECT.md
├── TODOLIST.md
└── AGENTS.md               ← Este arquivo
```

---

## 🏗️ Convenções de Backend (Django)

### Geral
- **Sempre** usar `python-decouple` (`from decouple import config`) para ler variáveis de ambiente. Nunca hardcodar segredos.
- Settings divididos em `base.py`, `development.py`, `production.py`. A variável `DJANGO_SETTINGS_MODULE` define qual usar.
- Toda app em `backend/apps/<nome_app>/`. Registrar em `INSTALLED_APPS` como `apps.<nome_app>`.

### Models
- Todo model deve ter `criado_em = DateTimeField(auto_now_add=True)` e `atualizado_em = DateTimeField(auto_now=True)` salvo onde explicitamente desnecessário.
- Usar `on_delete=PROTECT` em FKs para entidades de negócio (nunca `CASCADE` em Obra, Empresa, Engenheiro, ItemOrcamento quando referenciados em medições).
- Usar `on_delete=CASCADE` apenas em relações filho→pai onde o filho não faz sentido sem o pai (ex: `AnexoDiario → Diario`).
- Campos monetários: **sempre** `DecimalField`, nunca `FloatField`.
- O campo `id_obra` (ex: `"079/2025"`) é gerado automaticamente no `save()` mas pode ser editado pelo PROINFRA.

### Permissões DRF
- **Nunca** usar `IsAuthenticated` genérico em views que precisam de isolamento por tipo de usuário.
- Sempre usar as permissões customizadas: `IsProinfra`, `IsEngenheiro`, `IsEmpresa`, `IsEngenheiroVinculado`, `IsEmpresaVinculada`.
- `IsEngenheiroVinculado` verifica `request.user.engenheiro in obra.engenheiros.all()`.
- `IsEmpresaVinculada` verifica `request.user.empresa == obra.empresa`.
- Aplicar permissões em `permission_classes` do ViewSet ou por ação com `get_permissions()`.

### Serializers
- Usar `select_related` e `prefetch_related` agressivamente nos `get_queryset()` dos ViewSets para evitar N+1.
- Campos calculados (ex: `valor_total` da medição, `valor_unitario_reajustado`) devem ser `SerializerMethodField` — **nunca armazenar valores calculados no banco**.
- Valores de orçamento com reajuste: `valor_unitario` base NUNCA é alterado no banco. O reajuste é calculado dinamicamente via `valor_unitario * (1 + reajuste_percentual)` quando `data >= reajuste_data_base`.

### Autenticação
- Login multi-perfil: `MultiLoginBackend` em `accounts/backends.py`.
- Payload de login: `{ "login": "...", "senha": "...", "tipo": "engenheiro|empresa|proinfra" }`.
- O campo `tipo` pode ser inferido pelo formato do `login` se não fornecido.
- JWT: access token 15min, refresh token 7 dias, com blacklist após rotação.

### Celery
- Toda tarefa assíncrona deve estar em `<app>/tasks.py`.
- Notificações: sempre criar `Notificacao` in-app E disparar `enviar_email_notificacao.delay()` (verificar preferência do usuário antes de enviar e-mail).
- O cron de alerta de diário roda diariamente às 08h via `CELERY_BEAT_SCHEDULE`.
- O cron de **backup automático** (`apps.auditoria.tasks.executar_backup_remoto_agendado` → `backup_to_s3 --generate --skip-remote-if-unconfigured`) roda diariamente às **12h e 21h (BRT)** via `CELERY_BEAT_SCHEDULE` (`django_celery_beat` `DatabaseScheduler`):
  - **Sempre** gera um pacote `.tar.gz` atômico completo em `/app/dumps/` (`pg_dump` do PostgreSQL + cópia de `/rustfs_data/<bucket>` em `s3_data/<bucket>/` + `manifest.json`) e aplica retenção local (`LOCAL_BACKUP_RETENTION_DAYS`, padrão 7 dias).
  - Se `REMOTE_BACKUP_ENABLED=True` **e** `REMOTE_BACKUP_S3_BUCKET` + endpoint/chaves estiverem definidos no `.env`, envia para `s3://<bucket>/ddo_backups/` e aplica retenção remota (`REMOTE_BACKUP_RETENTION_DAYS`, padrão 7 dias). Se desabilitado ou sem bucket, mantém apenas o backup local sem erro.
  - **Não criar `crontab` externo no host** para backups e **não remover** `postgresql-client` do `backend/Dockerfile` nem o volume `s3_data:/rustfs_data:ro` do `docker-compose.yml`.

### Upload de Arquivos
- **Tudo** vai para o RustFS via `django-storages` S3Boto3Storage. Nunca usar `MEDIA_ROOT` local em produção.
- Validar tipo MIME e tamanho máximo (`MAX_UPLOAD_SIZE_MB` do `.env`) no serializer/view antes de salvar.
- Prefixos S3 por tipo: `diarios/{obra_id}/{diario_id}/`, `vistorias/{obra_id}/`, `medicoes/{obra_id}/`, `obras/{obra_id}/documentos/`.

---

## 🎨 Convenções de Frontend (Vue 3 + Quasar)

### Identidade Visual UFSM (CRÍTICO — não alterar)
```
primary:   #21376b  ← Azul marinho UFSM (cor principal, navbar, botões)
secondary: #007abb  ← Azul informativo
accent:    #198754  ← Verde (aprovado, sucesso)
negative:  #dc3545  ← Vermelho (erro, cancelado)
warning:   #ffc107  ← Amarelo (alerta, retornado)
dark:      #1c1c1c  ← Texto
light:     #f8f9fa  ← Fundo
```
- Fonte: **Rawline** (arquivos `.woff2` em `src/assets/fonts/`). Fallback: `system-ui`.
- Nunca usar cores hardcodadas em componentes — sempre variáveis CSS do Quasar (`$primary`, `var(--q-primary)`).

### Componentes e Estado
- **Pinia** para estado global. Stores em `src/stores/`. Um store por domínio: `auth.js`, `notificacoes.js`, `obras.js`.
- Nunca fazer chamadas API diretamente em componentes — sempre via `src/services/<recurso>.js`.
- Composables em `src/composables/` para lógica reutilizável (`useAuth`, `useNotificacoes`, etc.).

### Roteamento e Guardas
- Rotas autenticadas usam guard que verifica `authStore.accessToken`.
- Rotas do painel público (`/obras`, `/obras/:id`) sem guard de autenticação.
- Redirecionar para página correta por tipo de usuário após login (`/admin`, `/engenheiro`, `/empresa`).
- Verificar tipo de usuário nas rotas — Empresa não pode acessar rotas de Engenheiro e vice-versa.

### Axios
- Interceptor de request: adiciona `Authorization: Bearer <accessToken>`.
- Interceptor de response: em 401, tenta refresh do token; se falhar, redireciona para login.
- `baseURL` lido de variável de ambiente Quasar (`import.meta.env.VITE_API_URL`).

### PWA
- Modo PWA ativo. Não remover configuração do `quasar.config.js`.
- Ícones gerados a partir do brasão UFSM.

### Responsividade
- **Mobile-first** para: publicação de diários, vistorias, galeria.
- **Desktop-first** para: tabelas de orçamento, medições, dashboards.
- Usar breakpoints Quasar: `$q.screen.lt.md` para lógica condicional.

---

## 🔐 Regras de Segurança e Negócio (CRÍTICO)

### Isolamento de dados
1. **Empresa** NUNCA deve ver dados de outra empresa, mesmo que adivinhe o ID.
2. **Engenheiro** pode ver todas as obras em listagem, mas só pode criar/editar em obras vinculadas.
3. Toda view deve aplicar filtros de queryset baseados no `request.user.tipo`.

### Imutabilidade de medições aprovadas
- Medições com `status='aprovada'` são **imutáveis**. A API deve retornar 403 para qualquer tentativa de edição.
- Somente um Engenheiro vinculado pode "Reabrir" uma medição aprovada.
- Ao "Reabrir": limpar `aprovada_por` e `data_aprovacao`, mudar status para `submetida`.

### Retorno de medição
- A action `retornar/` **exige** campo `justificativa` não-vazio. Retornar 400 se ausente.
- Ao retornar: setar `flag_retorno=True` na Medição. A empresa verá alerta no painel.
- O `flag_retorno` é limpo quando a empresa re-submete a medição.

### Fotos e privacidade
- Fotos/vídeos com `publico=False` **nunca** aparecem no painel público.
- URLs de arquivos S3 são **assinadas** com expiração de 1 hora (`AWS_QUERYSTRING_AUTH=True`). Nunca expor URLs permanentes.

---

## 📊 Lógica de Orçamento (Ler com atenção)

### Hierarquia de itens
- Itens com código sem ponto (`"1"`, `"2"`) são **itens pai** — mostram o total dos filhos.
- Itens com ponto (`"1.1"`, `"1.2"`) são **subitens** — têm quantidades e valores unitários.
- Medições só permitem inserir quantidades em **subitens** (itens folha), nunca em itens pai.

### Saldo restante
```
saldo_item = quantidade_contratada - soma(quantidade em medições APROVADAS)
```
Medições em rascunho/submetida/retornada **não** contam para o saldo.

### Reajuste
```python
# CORRETO
valor_final = item.valor_unitario * (1 + orcamento.reajuste_percentual)
# Apenas quando: date.today() >= orcamento.reajuste_data_base

# ERRADO — nunca fazer isso
item.valor_unitario = item.valor_unitario * 1.05  # Modifica o valor base
item.save()
```

### Importação Excel (OrcaFascio)
- Cabeçalho nas linhas 4-5. Dados a partir da linha 6.
- Mapear colunas pelo **texto do cabeçalho** (case-insensitive, strip), não pela posição (letra da coluna).
- Colunas esperadas: `Código`, `Descrição`, `Un.`, `Qtd.`, `P. Unit.`, `Total`, `MO`, `MAT.`, `BDI`.
- Verificar arquivo real [`Orcamento_exemplo.xlsx`](./Orcamento_exemplo.xlsx) antes de implementar o parser.

---

## 🔄 Fluxo de Status das Medições

```
rascunho ──(empresa submete)──→ submetida
                                    │
                    ┌───────────────┤
                    ↓               ↓
                retornada       aprovada (imutável)
                    │               │
                    └──(empresa     └──(engenheiro
                       re-submete)     reabre)──→ submetida
```

Regras de transição:
- `rascunho → submetida`: apenas Empresa vinculada
- `submetida → aprovada`: apenas Engenheiro vinculado
- `submetida → retornada`: apenas Engenheiro vinculado (justificativa obrigatória)
- `retornada → submetida`: apenas Empresa vinculada (flag_retorno limpo)
- `aprovada → submetida`: apenas Engenheiro vinculado (reabertura)
- `aprovada → rascunho`: **proibido**

---

## 🌐 Ambiente de Execução Docker e URLs do Sistema

O sistema é executado via **Docker Compose** integrado com proxy reverso Nginx.

### 🔗 URLs do Ambiente Local
| Serviço / Recurso | URL | Descrição |
|-------------------|-----|-----------|
| **Frontend Web** (Vue 3 + Quasar) | [http://localhost:6005/](http://localhost:6005/) | Interface SPA com todas as páginas (PROINFRA, Engenheiro, Empresa e Público) |
| **API REST** (Django REST Framework) | [http://localhost:6005/api/v1/](http://localhost:6005/api/v1/) | Endpoints da API |
| **Autenticação JWT** | [http://localhost:6005/api/auth/login/](http://localhost:6005/api/auth/login/) | Login unificado (PROINFRA, SIAPE, CNPJ) |
| **Django Admin** | [http://localhost:6005/django-admin/](http://localhost:6005/django-admin/) | Painel administrativo do Django |
| **RustFS Console** (S3 Storage) | [http://localhost:9101/](http://localhost:9101/) | Painel de controle do storage S3 |
| **RustFS API S3** | [http://localhost:9100/](http://localhost:9100/) | Endpoint S3 para uploads e downloads |

### 🐳 Serviços Docker (`docker-compose.yml`)
- `nginx`: Porta `6005:80` (host:container) — serve o build do frontend SPA e faz proxy reverso de `/api/`, `/django-admin/`, `/static/`, `/media/` e `/s3/` (RustFS) para os respectivos serviços.
- `backend`: Gunicorn rodando Django na porta interna `8000`.
- `db`: PostgreSQL 16 na porta interna `5432` (banco: `ddo_ufsm`).
- `redis`: Redis 7 na porta interna `6379`.
- `rustfs`: Storage S3 (API `9100`, Console `9101`, rota pública `/s3/` via Nginx, bucket: `ddo-ufsm`).
- `celery`: Worker para tarefas em segundo plano (e-mails, geração e upload de backups).
- `celery-beat`: Scheduler (`DatabaseScheduler`) para verificação de diários atrasados (08h) e backup automático completo (12h e 21h BRT).

### 🖥️ Servidor de Produção Atual
- **Acesso SSH:** `ssh usuario@servidor-producao`
- **Diretório do projeto:** `/opt/ddo-ufsm`
- **Atualização recomendada:** `make update-git` (ou `git pull` + `make backend` / `make frontend` conforme camada alterada).
- **Backups em produção:** gerenciados exclusivamente pelo Celery Beat em `/opt/ddo-ufsm/dumps/` + Backblaze B2 (`REMOTE_BACKUP_S3_BUCKET=seu-bucket-backup`, sem crontab de host).

---

## 🧭 Guia de Navegação Rápida para Agentes de IA

Ao receber uma nova tarefa, localize os arquivos correspondentes de acordo com a tabela abaixo:

### Backend (`backend/apps/`)
| Domínio / Funcionalidade | Diretório / Arquivo Principal |
|--------------------------|-------------------------------|
| **Usuários, Perfis e Auth** | `backend/apps/accounts/` (`models.py`, `backends.py`, `serializers.py`, `views.py`) |
| **Obras e Documentos** | `backend/apps/obras/` (`models.py`, `serializers.py`, `views.py`, `publico_views.py`) |
| **Diários de Obra e Anexos** | `backend/apps/diarios/` (`models.py`, `serializers.py`, `views.py`) |
| **Medições e Aprovações** | `backend/apps/medicoes/` (`models.py`, `serializers.py`, `views.py`) |
| **Orçamentos (OrcaFascio)** | `backend/apps/orcamentos/` (`models.py`, `importers.py`, `serializers.py`, `views.py`) |
| **Cronogramas Físico-Financ.** | `backend/apps/cronogramas/` (`models.py`, `importers.py`, `serializers.py`, `views.py`) |
| **Vistorias de Campo** | `backend/apps/vistorias/` (`models.py`, `serializers.py`, `views.py`) |
| **Colaboradores / Efetivo** | `backend/apps/colaboradores/` (`models.py`, `serializers.py`, `views.py`) |
| **Notificações e E-mails** | `backend/apps/notificacoes/` (`models.py`, `tasks.py`, `views.py`) |
| **Relatórios e PDFs** | `backend/apps/relatorios/` (`views.py`, templates HTML/CSS WeasyPrint) |
| **Auditoria e Backups** | `backend/apps/auditoria/` (`signals.py`, `views.py`, `tasks.py`, `management/commands/backup_to_s3.py`, `tests.py`) |
| **Configuração Django** | `backend/config/settings/{base,development,production}.py`, `config/urls.py` |

### Frontend (`frontend/src/`)
| Componente / Camada | Localização |
|---------------------|-------------|
| **Serviço Central de API** | `frontend/src/services/api.js` (todos os métodos Axios) |
| **Cliente Axios & Interceptors** | `frontend/src/boot/axios.js` (injeção JWT e refresh token automático) |
| **Pinia Stores** | `frontend/src/stores/` (`auth.js`, `obras.js`, `notificacoes.js`) |
| **Páginas PROINFRA** | `frontend/src/pages/admin/` (Dashboard, Obras, Usuários, etc.) |
| **Páginas Engenheiro** | `frontend/src/pages/engenheiro/` (Minhas Obras, Vistorias, Medições) |
| **Páginas Empresa** | `frontend/src/pages/empresa/` (Diários, Medições, Efetivo) |
| **Painel Público** | `frontend/src/pages/publico/` (Listagem e detalhes públicos sem login) |
| **Layouts** | `frontend/src/layouts/` (`MainLayout.vue`, `AuthLayout.vue`, `PublicLayout.vue`) |
| **Rotas e Guards** | `frontend/src/router/routes.js`, `frontend/src/router/index.js` |

---

## 🚀 Como Executar e Manter Localmente

```bash
# 1. Copiar e configurar variáveis de ambiente (se ainda não existir .env)
cp .env.example .env

# 2. Subir todos os serviços com build completo
make build    # ou ./check.sh run

# 3. Aplicar migrations, criar superadmin e coletar estáticos
make migrate
make superadmin
make collectstatic

# 4. Criar bucket S3 inicial (se necessário)
./create_bucket.sh

# 5. Executar script de verificação
make check    # ou ./check.sh
```

---

## ⚡ Comandos Rápidos (`Makefile` & `check.sh`)

O projeto possui um **`Makefile`** completo e um script **`check.sh`** com argumentos para acelerar o ciclo de desenvolvimento e automação por agentes de IA.

### 🛠️ Tabela de Comandos `make`

| Comando | Descrição | Quando usar |
|---------|-----------|-------------|
| `make help` | Lista todos os comandos disponíveis | Consulta rápida |
| `make check` | Roda `./check.sh` (sintaxe Python, envs, migrations, configs) | **Sempre antes de commits** |
| `make check-fe` | Roda `check.sh` e rebuilda apenas o frontend | Após alterações no Vue/Quasar |
| `make check-be` | Roda `check.sh` e rebuilda o backend Django/Celery | Após alterações em dependências/código Python |
| `make frontend` | Rebuild do frontend SPA e sincronização com Nginx | **Após qualquer alteração em arquivos `.vue`/`.js`** |
| `make backend` | Rebuild dos containers backend, Celery e Celery-Beat | Alterações no backend |
| `make restart-be` | Reinicia apenas os processos backend (sem rebuild) | Mudanças pontuais em código Python com container já ativo |
| `make build` | Rebuild total de todas as imagens e containers | Mudanças estruturais ou deploy |
| `make up` / `make down` | Inicia ou para todos os serviços em segundo plano | Controle diário |
| `make restart` | Reinicia todos os containers sem rebuild | Recarregar serviços |
| `make migrate` | Executa `python manage.py migrate` no backend | Aplicar novas tabelas/campos |
| `make makemigrations` | Executa `python manage.py makemigrations` no backend | Criar migrations após alterar `models.py` |
| `make superadmin` | Executa `python manage.py create_admin` | Criar/atualizar admin inicial |
| `make dump` | Exporta banco PostgreSQL e arquivos de storage para `.tar.gz` | Backup e migração para ambiente remoto |
| `make dump-remote` | Gera dump local e faz upload imediato para S3 remoto (R2/B2) | Backup off-site automatizado |
| `make test-s3-remote` | Testa conectividade e permissões no bucket S3 remoto | Validação de credenciais de backup |
| `make import-dump <arquivo>` | Restaura banco PostgreSQL e arquivos de storage a partir de dump | Importar dados em ambiente local ou remoto |
| `make docs` | Converte arquivos `.md` do projeto em PDFs na pasta `docs/` | Atualização da documentação em PDF |
| `make dev` | Sobe ambiente de desenvolvimento com hot-reload | Desenvolvimento local dinâmico |
| `make dev-down` | Para ambiente de desenvolvimento local | Finalizar dev |
| `make logs` | Exibe logs unificados de todos os containers | Depuração geral |
| `make logs-backend` | Exibe logs do Django/Gunicorn | Depuração de API |
| `make logs-nginx` | Exibe logs do proxy reverso Nginx | Depuração de rotas web |
| `make shell-backend` | Abre terminal bash dentro do container backend | Comandos interativos Django |
| `make test` | Executa a suíte de testes Django | Validação de testes |
| `make clean` | Remove containers e volumes (limpeza total) | Reset completo do ambiente |

---

### 🔍 Argumentos do Script `check.sh`

O script `check.sh` realiza validações pré-deploy (sintaxe Python, `.env`, Dockerfiles, Compose, Migrations e Django system check):

```bash
# 1. Apenas verificar integridade (não altera containers):
./check.sh

# 2. Verificar e fazer rebuild total do sistema:
./check.sh run

# 3. Verificar e reconstruir apenas o frontend (atualiza volume e Nginx):
./check.sh frontend   # ou: ./check.sh fe

# 4. Verificar e reconstruir apenas o backend (Django + Celery):
./check.sh backend    # ou: ./check.sh be

# 5. Verificar e iniciar ambiente de desenvolvimento com hot-reload:
./check.sh dev
```

---

### 🔄 Fluxo Obrigatório para Agentes de IA após Modificações

1. **Se alterou arquivos do Frontend (`frontend/src/**/*.vue`, `*.js`, `*.scss`):**
   - Execute: `make frontend` (ou `./check.sh frontend`)
   - Isso reconstrói o bundle SPA, sincroniza o volume `frontend_dist` e recarrega o Nginx instantaneamente.

2. **Se alterou `models.py` no Backend:**
   - Execute: `make makemigrations`
   - Execute: `make migrate`
   - Execute: `make restart-be` (ou `make backend` se instalou dependências)

3. **Se alterou `views.py`, `serializers.py`, `tasks.py` ou configurações Django:**
   - Execute: `make restart-be` (ou `make backend`)

4. **Se alterou arquivos de documentação (`*.md`):**
   - Execute: `make docs`
   - Isso regenera e atualiza todos os arquivos PDF na pasta `docs/` mantendo a documentação sincronizada.

5. **Auditoria obrigatória contra vazamento de dados sensíveis (SEMPRE antes de commitar/enviar):**
   - Este repositório é **público**. Nunca commitar IPs de produção, acessos SSH, senhas, tokens, chaves de API, `.env`, dumps (`.tar.gz`/`.sql`), nomes reais de buckets privados, e-mails pessoais, CPFs/CNPJs reais ou documentos internos de obras/feedbacks.
   - Revise `git diff --cached` e `git status` antes de qualquer commit.
   - Em testes e documentação, use apenas valores fictícios/genéricos (ex.: `usuario@exemplo.com`, `seu-bucket-backup`, `ssh usuario@servidor-producao`).

6. **Antes de finalizar qualquer tarefa:**
   - Execute: `make check` (ou `./check.sh`) para garantir que 100% dos testes e verificações passaram.

7. **Ao criar commits Git:**
   - Escreva sempre mensagens no padrão **Conventional Commits em Português (pt-BR)** (ex.: `feat(backup): automatizar geracao de dump via Celery Beat`, `docs(agents): atualizar diretrizes de backup e deploy`).

---

## ❌ Erros Comuns a Evitar

| ❌ Errado | ✅ Correto |
|-----------|-----------|
| `FloatField` para valores monetários | `DecimalField(max_digits=15, decimal_places=4)` |
| Modificar `valor_unitario` para aplicar reajuste | Calcular dinamicamente no `SerializerMethodField` |
| Usar `IsAuthenticated` genérico em views com dados sensíveis | Usar `IsEmpresaVinculada` / `IsEngenheiroVinculado` |
| Armazenar arquivos em `MEDIA_ROOT` local | Usar RustFS via `django-storages` |
| Fazer chamadas API diretamente em componentes Vue | Usar `src/services/<recurso>.js` |
| Hardcodar cores no CSS/template Vue | Usar variáveis do Quasar (`$primary`, etc.) |
| Permitir edição de medição aprovada | Retornar 403 imediatamente |
| Expor URLs permanentes de arquivos S3 | URLs assinadas com `AWS_QUERYSTRING_AUTH=True` |
| Criar migration sem verificar com `--dry-run` | Sempre `makemigrations --dry-run` antes |
| Referenciar `item pai` em `ItemMedicao` | Apenas itens folha (sem filhos) recebem quantidade |
| Deletar fisicamente usuários/obras | Usar `ativo=False` (soft delete) |
| Criar `crontab` externo no host para backups | Usar a rotina integrada do Celery Beat (`executar_backup_remoto_agendado`) |
| Remover `postgresql-client` ou `s3_data:/rustfs_data:ro` | Manter no `Dockerfile` e `docker-compose.yml` para geração de dumps no container |
| Escrever mensagens de commit em inglês | Usar Conventional Commits em **pt-BR** |

---

## 📝 Convenções de Nomenclatura

### Python/Django
- **Models:** `PascalCase` — `ItemOrcamento`, `DocumentoMedicao`
- **Apps:** `snake_case` — `apps.orcamentos`, `apps.notificacoes`
- **Views/ViewSets:** `PascalCase` + sufixo — `OrcamentoViewSet`, `MedicaoRetornarView`
- **URLs:** `kebab-case` — `/api/v1/obras/{id}/marcar-visto/`
- **Arquivos:** `snake_case.py` — `importers.py`, `tasks.py`, `permissions.py`
- **Variáveis de ambiente:** `UPPER_SNAKE_CASE` — `S3_STORAGE_ENDPOINT`, `EMAIL_HOST`

### Vue/JavaScript
- **Componentes:** `PascalCase` — `ObraDetalhe.vue`, `MedicaoForm.vue`
- **Composables:** `camelCase` com prefixo `use` — `useAuth()`, `useMedicoes()`
- **Stores (Pinia):** `camelCase` — `authStore`, `notificacoesStore`
- **Serviços API:** `camelCase` — `obrasService`, `medicaoService`
- **Props:** `camelCase` nos scripts, `kebab-case` nos templates

---

## 🔧 Variáveis de Ambiente Importantes

```bash
# Backend
SECRET_KEY          # Chave secreta Django (obrigatório, nunca versionado)
DEBUG               # True apenas em desenvolvimento
ALLOWED_HOSTS       # Ex: "obras.ufsm.br,localhost"
HOST                # Domínio para o Nginx

# Banco
DB_NAME / DB_USER / DB_PASSWORD / DB_HOST / DB_PORT

# Storage S3 Local (RustFS)
S3_STORAGE_ENDPOINT # Ex: http://rustfs:9000
S3_STORAGE_ACCESS_KEY
S3_STORAGE_SECRET_KEY
S3_STORAGE_BUCKET   # Padrão: ddo-ufsm

# E-mail
EMAIL_HOST / EMAIL_PORT / EMAIL_HOST_USER / EMAIL_HOST_PASSWORD
DEFAULT_FROM_EMAIL

# Celery
CELERY_BROKER_URL   # Ex: redis://redis:6379/0

# Admin inicial
ADMIN_USERNAME / ADMIN_PASSWORD / ADMIN_EMAIL

# Upload
MAX_UPLOAD_SIZE_MB  # Padrão: 50

# Backup Automático (Local sempre ativo + S3 Off-Site condicional)
LOCAL_BACKUP_RETENTION_DAYS   # Padrão: 7
REMOTE_BACKUP_ENABLED         # True habilita envio S3; False mantém apenas backup local
REMOTE_BACKUP_S3_ENDPOINT     # Ex: https://s3.us-east-005.backblazeb2.com
REMOTE_BACKUP_S3_REGION       # Ex: us-east-005 (B2) ou auto (R2)
REMOTE_BACKUP_S3_BUCKET       # Se vazio, envio remoto é ignorado sem erro
REMOTE_BACKUP_S3_ACCESS_KEY
REMOTE_BACKUP_S3_SECRET_KEY
REMOTE_BACKUP_RETENTION_DAYS  # Padrão: 7
```

---

## 🧩 Dicas de Implementação por Módulo

### `accounts` — Crie primeiro
- O `CustomUser` com `AbstractBaseUser` é a base de tudo. Configure antes de qualquer migration.
- O `MultiLoginBackend` recebe `login` e infere o tipo pelo formato (SIAPE = só dígitos curtos, CNPJ = 14 dígitos, username = outros).

### `orcamentos` — Leia o Excel primeiro
- Abra o [`Orcamento_exemplo.xlsx`](./Orcamento_exemplo.xlsx) antes de implementar o `OrcamentoImporter`.
- O OrcaFascio pode ter pequenas variações entre versões; o parser deve ser tolerante (usar `.strip()`, case-insensitive no cabeçalho).

### `medicoes` — Fluxo crítico
- A numeração sequencial (`numero`) deve ser atômica por obra. Use `transaction.atomic()` + `select_for_update()`.
- O cálculo do valor da medição é feito no serializer, não no model.

### `notificacoes` — Não bloquear a request
- **Sempre** usar `.delay()` no Celery para envio de e-mail. Nunca enviar e-mail de forma síncrona em uma view.
- Criar a `Notificacao` in-app de forma síncrona (é rápido, banco local), apenas o e-mail vai para fila.

### `relatorios` — PDF com WeasyPrint
- WeasyPrint precisa das libs `pango`, `cairo`, `gdk-pixbuf` no container. Verifique o `Dockerfile` do backend.
- Imagens nos PDFs: usar base64 inline ou URLs absolutas que o container consiga acessar (RustFS/S3 interno).
- Testar geração de PDF com dados reais antes de considerar pronto.

---

## 📌 Referências Rápidas

- **Cores UFSM:** extraídas de `https://www.ufsm.br/app/themes/ufsm/css/ufsm.css` (var `--bs-primary: #21376b`)
- **Fonte Rawline:** https://rawline.netlify.app/ (SIL OFL 1.1)
- **OrcaFascio:** software de orçamentação usado pela UFSM para gerar os arquivos Excel de orçamento e cronograma
- **PROINFRA:** Pró-Reitoria de Infraestrutura da UFSM (`https://www.ufsm.br/pro-reitorias/proinfra/`)
- **SIAPE:** Sistema Integrado de Administração de Pessoal — número funcional de servidores públicos federais

---

*Última atualização: 2026-11-25*  
*Gerado por: Antigravity (Google DeepMind)*
