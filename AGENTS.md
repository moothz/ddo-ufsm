# AGENTS.md — Guidelines para Agentes de IA

> Este arquivo contém instruções, convenções e contexto para modelos de linguagem (Claude, Gemini, GPT, etc.) que trabalharão neste repositório.
> **Leia este arquivo completamente antes de qualquer modificação no código.**

---

## 📋 Leitura Obrigatória Antes de Começar

1. **[`PROJECT.md`](./PROJECT.md)** — Especificação técnica completa: modelos, API, frontend, infra, identidade visual UFSM
2. **[`TODOLIST.md`](./TODOLIST.md)** — Lista de tarefas por fase; consulte antes de implementar qualquer feature
3. **[`Orcamento_exemplo.xlsx`](./Orcamento_exemplo.xlsx)** — Arquivo real do OrcaFascio para entender o formato de importação
4. **[`Cronograma_exemplo.xlsx`](./Cronograma_exemplo.xlsx)** — Idem para o cronograma
5. **[`Anexo 4 - Modelo de diário de obra.docx`](./Anexo%204%20-%20Modelo%20de%20diário%20de%20obra.docx)** — Modelo físico de diário de obra da UFSM (referência para PDF)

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
| Armazenamento | MinIO (S3-compatible) via django-storages | latest |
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

### Upload de Arquivos
- **Tudo** vai para o MinIO via `django-storages` S3Boto3Storage. Nunca usar `MEDIA_ROOT` local em produção.
- Validar tipo MIME e tamanho máximo (`MAX_UPLOAD_SIZE_MB` do `.env`) no serializer/view antes de salvar.
- Prefixos MinIO por tipo: `diarios/{obra_id}/{diario_id}/`, `vistorias/{obra_id}/`, `medicoes/{obra_id}/`, `obras/{obra_id}/documentos/`.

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
- URLs de arquivos MinIO são **assinadas** com expiração de 1 hora (`AWS_QUERYSTRING_AUTH=True`). Nunca expor URLs permanentes.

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

## 🚀 Como Executar Localmente

```bash
# 1. Copiar e configurar variáveis de ambiente
cp .env.example .env
# Editar .env com suas configurações locais

# 2. Subir todos os serviços
docker compose -f docker-compose.dev.yml up -d

# 3. Aplicar migrations e criar admin
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py create_admin

# 4. Frontend (dev com hot-reload)
cd frontend && npm install && npm run dev

# 5. Verificação antes de commit/deploy
./check.sh
```

### Sobre o `check.sh`
O script `check.sh` deve ser executado **antes de todo rebuild dos containers**. Ele verifica:
1. `python manage.py check` — erros de configuração Django, modelos e views
2. Sintaxe dos templates (se aplicável)
3. Build do frontend Vue/Quasar (erros de compilação)
4. Variáveis obrigatórias no `.env`
5. Validade do `docker-compose.yml`

```bash
# Verificar e já subir tudo:
./check.sh run

# Apenas verificar:
./check.sh
```

---

## ❌ Erros Comuns a Evitar

| ❌ Errado | ✅ Correto |
|-----------|-----------|
| `FloatField` para valores monetários | `DecimalField(max_digits=15, decimal_places=4)` |
| Modificar `valor_unitario` para aplicar reajuste | Calcular dinamicamente no `SerializerMethodField` |
| Usar `IsAuthenticated` genérico em views com dados sensíveis | Usar `IsEmpresaVinculada` / `IsEngenheiroVinculado` |
| Armazenar arquivos em `MEDIA_ROOT` local | Usar MinIO via `django-storages` |
| Fazer chamadas API diretamente em componentes Vue | Usar `src/services/<recurso>.js` |
| Hardcodar cores no CSS/template Vue | Usar variáveis do Quasar (`$primary`, etc.) |
| Permitir edição de medição aprovada | Retornar 403 imediatamente |
| Expor URLs permanentes de arquivos MinIO | URLs assinadas com `AWS_QUERYSTRING_AUTH=True` |
| Criar migration sem verificar com `--dry-run` | Sempre `makemigrations --dry-run` antes |
| Referenciar `item pai` em `ItemMedicao` | Apenas itens folha (sem filhos) recebem quantidade |
| Deletar fisicamente usuários/obras | Usar `ativo=False` (soft delete) |

---

## 📝 Convenções de Nomenclatura

### Python/Django
- **Models:** `PascalCase` — `ItemOrcamento`, `DocumentoMedicao`
- **Apps:** `snake_case` — `apps.orcamentos`, `apps.notificacoes`
- **Views/ViewSets:** `PascalCase` + sufixo — `OrcamentoViewSet`, `MedicaoRetornarView`
- **URLs:** `kebab-case` — `/api/v1/obras/{id}/marcar-visto/`
- **Arquivos:** `snake_case.py` — `importers.py`, `tasks.py`, `permissions.py`
- **Variáveis de ambiente:** `UPPER_SNAKE_CASE` — `MINIO_ENDPOINT`, `EMAIL_HOST`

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

# MinIO (S3)
MINIO_ENDPOINT      # Ex: http://minio:9000
MINIO_ACCESS_KEY
MINIO_SECRET_KEY
MINIO_BUCKET        # Padrão: ddo-ufsm

# E-mail
EMAIL_HOST / EMAIL_PORT / EMAIL_HOST_USER / EMAIL_HOST_PASSWORD
DEFAULT_FROM_EMAIL

# Celery
CELERY_BROKER_URL   # Ex: redis://redis:6379/0

# Admin inicial
ADMIN_USERNAME / ADMIN_PASSWORD / ADMIN_EMAIL

# Upload
MAX_UPLOAD_SIZE_MB  # Padrão: 50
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
- Imagens nos PDFs: usar base64 inline ou URLs absolutas que o container consiga acessar (MinIO interno).
- Testar geração de PDF com dados reais antes de considerar pronto.

---

## 📌 Referências Rápidas

- **Cores UFSM:** extraídas de `https://www.ufsm.br/app/themes/ufsm/css/ufsm.css` (var `--bs-primary: #21376b`)
- **Fonte Rawline:** https://rawline.netlify.app/ (SIL OFL 1.1)
- **OrcaFascio:** software de orçamentação usado pela UFSM para gerar os arquivos Excel de orçamento e cronograma
- **PROINFRA:** Pró-Reitoria de Infraestrutura da UFSM (`https://www.ufsm.br/pro-reitorias/proinfra/`)
- **SIAPE:** Sistema Integrado de Administração de Pessoal — número funcional de servidores públicos federais

---

*Última atualização: 2026-08-19*  
*Gerado por: Antigravity (Google DeepMind)*
