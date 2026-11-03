# TODOLIST — Diário de Obras PROINFRA UFSM

> Acompanhe cada tarefa: `[ ]` = pendente, `[/]` = em progresso, `[x]` = concluído.
> Siga a ordem das fases para evitar dependências quebradas.

---

## FASE 1 — Infraestrutura e Estrutura Base

### 1.1 Repositório e Docker

- [x] Criar repositório Git com estrutura base (`backend/`, `frontend/`, `nginx/`, `.env.example`)
- [x] Criar `docker-compose.yml` com serviços: `db`, `redis`, `rustfs`, `backend`, `celery`, `celery-beat`, `nginx`
- [x] Criar `docker-compose.dev.yml` com volumes de código para hot-reload
- [x] Criar `backend/Dockerfile` (Python 3.12 slim, instala deps do WeasyPrint: pango, cairo, etc.)
- [x] Criar `frontend/Dockerfile` (node:20-alpine, build Quasar para `/dist`)
- [x] Criar `nginx/Dockerfile` com `envsubst` no entrypoint para substituir `${HOST}` no nginx.conf
- [x] Criar `nginx/nginx.conf` com rotas para `/api/`, `/admin/`, `/static/`, `/` (Vue SPA)
- [x] Criar `.env.example` com todas as variáveis documentadas
- [x] Testar `docker compose up` e verificar todos os serviços sobem sem erro
- [x] Criar script `create_bucket.sh` para inicializar bucket S3 `ddo-ufsm` no primeiro deploy

### 1.2 Projeto Django

- [x] Inicializar projeto Django com estrutura `config/settings/base.py`, `development.py`, `production.py`
- [x] Configurar `python-decouple` para leitura do `.env`
- [x] Configurar PostgreSQL via `psycopg2-binary` (settings lendo `DB_*` do `.env`)
- [x] Configurar Redis como cache (`CACHES`) e broker Celery
- [x] Configurar RustFS via `django-storages` (`PublicStorage` / `S3Boto3Storage`)
- [x] Configurar `django-cors-headers` com `CORS_ALLOWED_ORIGINS` do `.env`
- [x] Configurar `INSTALLED_APPS` com todas as apps + DRF + simplejwt + auditlog + storages
- [x] Criar `requirements.txt` com todas as dependências pinadas
- [x] Criar app skeleton para cada módulo: `accounts`, `obras`, `diarios`, `medicoes`, `orcamentos`, `cronogramas`, `vistorias`, `colaboradores`, `notificacoes`, `relatorios`
- [x] Configurar `urls.py` raiz com `api/v1/` e `api/auth/`
- [x] Rodar `python manage.py migrate` e verificar banco criado corretamente

### 1.3 Projeto Vue/Quasar

- [x] Inicializar projeto Quasar CLI com Vue 3 + TypeScript opcional + Pinia + Vue Router
- [x] Ativar modo PWA no Quasar
- [x] Instalar dependências: `axios`, `dayjs`, `chart.js`, `vue-chartjs`, `pinia`
- [x] Configurar tema de cores UFSM no `quasar.config.js` (brand: `#21376b`, `#007abb`, etc.)
- [x] Baixar fonte Rawline (woff2) e configurar `@font-face` em `src/assets/fonts/`
- [x] Criar estrutura de layouts: `MainLayout.vue`, `AuthLayout.vue`, `PublicLayout.vue`
- [x] Criar estrutura de pastas: `pages/admin/`, `pages/engenheiro/`, `pages/empresa/`, `pages/publico/`
- [x] Configurar Axios com `baseURL` do backend e interceptor para refresh de token JWT
- [x] Criar `src/boot/axios.js` e `src/boot/pinia.js`
- [x] Configurar `manifest.json` PWA com nome "Diário de Obras PROINFRA UFSM", cor `#21376b`

---

## FASE 2 — Autenticação e Usuários

### 2.1 Backend — Modelos de usuário

- [x] Criar `AbstractBaseUser` customizado (`Usuario`) com campos: `tipo`, `nome`, `email`, `ativo`, preferências de notificação (8 campos boolean)
- [x] Criar modelo `Engenheiro` com OneToOne → `Usuario` e campo `siape`
- [x] Criar modelo `Empresa` com OneToOne → `Usuario` e campo `cnpj`
- [x] Configurar `AUTH_USER_MODEL = 'accounts.Usuario'` nas settings
- [x] Criar `UserManager` customizado
- [x] Criar `MultiLoginBackend` em `accounts/backends.py` para autenticar por SIAPE, CNPJ ou username
- [x] Criar management command `create_admin` que cria superusuário PROINFRA a partir de variáveis do `.env`
- [x] Criar migrations e rodar

### 2.2 Backend — JWT e endpoints de auth

- [x] Configurar `djangorestframework-simplejwt` com blacklist
- [x] Configurar `SIMPLE_JWT` (access 15min, refresh 7d, rotate, blacklist after rotation)
- [x] Criar view customizada `CustomTokenObtainPairView` que aceita `{ login, senha, tipo }` e chama `MultiLoginBackend`
- [x] Criar endpoint `POST /api/auth/login/`
- [x] Criar endpoint `POST /api/auth/token/refresh/`
- [x] Criar endpoint `POST /api/auth/logout/` (blacklist do refresh token)
- [x] Criar endpoint `GET /api/auth/me/` retornando dados do usuário logado + tipo
- [x] Criar endpoint `PATCH /api/auth/me/` para atualizar nome, email, senha, preferências de notificação
- [x] Criar classes de permissão DRF: `IsProinfra`, `IsEngenheiro`, `IsEmpresa`, `IsEngenheiroVinculado`, `IsEmpresaVinculada`

### 2.3 Backend — CRUD de usuários (PROINFRA)

- [x] Criar serializers para `Engenheiro` e `Empresa` (criação com senha hasheada)
- [x] Criar ViewSet `EngenheiroViewSet` (list, create, retrieve, partial_update, destroy) — IsProinfra
- [x] Criar ViewSet `EmpresaViewSet` (idem) — IsProinfra
- [x] Criar actions `@action` para `toggle-ativo` em ambos os ViewSets
- [x] Registrar rotas em `api/v1/`

### 2.4 Frontend — Autenticação

- [x] Criar Pinia store `auth.js` com: `user`, `accessToken`, `refreshToken`, `login()`, `logout()`, `refreshAccessToken()`, `fetchMe()`
- [x] Criar página `LoginPage.vue` com campos dinâmicos por tipo (SIAPE / CNPJ / Username) e selector de tipo de usuário
- [x] Implementar guard de rota em `router/index.js` — redireciona `/login` se não autenticado
- [x] Implementar interceptor Axios: adiciona `Authorization: Bearer` e faz refresh automático em 401
- [x] Criar página de perfil do usuário com form de edição de dados + toggles de notificações
- [x] Testar login para os 3 tipos de usuário

---

## FASE 3 — Gestão de Obras (PROINFRA Admin)

### 3.1 Backend — Modelos

- [x] Criar modelo `Obra` com todos os campos especificados no PROJECT.md
- [x] Implementar geração automática de `id_obra` (ex: sequencial + ano, `001/2025`) no `save()`
- [x] Criar migrations

### 3.2 Backend — API de Obras

- [x] Criar serializer `ObraSerializer` completo
- [x] Criar serializer `ObraListSerializer` (campos reduzidos para listagem)
- [x] Criar `ObraViewSet` com filtro por tipo de usuário: PROINFRA vê todas, Engenheiro e Empresa veem apenas vinculadas
- [x] Criar action `vincular-engenheiro` (POST, recebe `engenheiro_id`)
- [x] Criar action `desvincular-engenheiro` (POST, recebe `engenheiro_id`)
- [x] Criar action `dashboard/` (GET) retornando KPIs básicos da obra (implementação completa na Fase 9)
- [x] Criar action `dashboard-geral/` (GET) com visão geral para PROINFRA
- [x] Registrar rotas

### 3.3 Frontend — Páginas PROINFRA

- [x] Criar `pages/admin/ObrasList.vue`: tabela de obras com status badge, filtros, botão "Nova Obra"
- [x] Criar `pages/admin/ObraForm.vue`: formulário de criação/edição de obra
- [x] Criar `pages/admin/EngenheirosList.vue`: tabela com ações de ativar/desativar
- [x] Criar `pages/admin/EngenheirosForm.vue`: formulário de cadastro de engenheiro (SIAPE + senha)
- [x] Criar `pages/admin/EmpresasList.vue`: tabela com ações de ativar/desativar
- [x] Criar `pages/admin/EmpresasForm.vue`: formulário de cadastro de empresa (CNPJ + senha)
- [x] Criar `pages/admin/ObraDetalhe.vue`: detalhes da obra + vincular/desvincular engenheiros
- [x] Implementar navegação no `MainLayout.vue` sidebar para PROINFRA

---

## FASE 4 — Orçamento (Importação Excel + Visualização)

### 4.1 Backend — Modelos

- [x] Criar modelo `Orcamento` (OneToOne → Obra, campos de reajuste)
- [x] Criar modelo `ItemOrcamento` com hierarquia (item_pai FK para si mesmo)
- [x] Criar migrations

### 4.2 Backend — Importador Excel

- [x] Criar `orcamentos/importers.py` com classe `OrcamentoImporter`
  - [x] Ler arquivo xlsx com `openpyxl`
  - [x] Detectar cabeçalho nas linhas 4-5
  - [x] Mapear colunas pelo texto (case-insensitive, strip, suportar variações do OrcaFascio)
  - [x] Identificar hierarquia pelo código (`"1"` vs `"1.1"`)
  - [x] Criar/atualizar `ItemOrcamento` com todos os campos (valor, MO, MAT, BDI, unidade, quantidade)
  - [x] Retornar relatório: `{ itens_importados, erros, avisos }`
- [x] Criar endpoint `POST /api/v1/obras/{id}/orcamento/importar/` com suporte a `?substituir=true`
- [x] Salvar arquivo Excel original no storage S3 em `orcamentos/{obra_id}/`

### 4.3 Backend — API de Orçamento

- [x] Criar serializer `OrcamentoSerializer` com itens aninhados
- [x] Criar serializer `ItemOrcamentoSerializer` com campo calculado `valor_unitario_reajustado`
- [x] Criar endpoint `GET /api/v1/obras/{id}/orcamento/` (lista hierárquica)
- [x] Criar endpoint `PATCH /api/v1/obras/{id}/orcamento/reajuste/` (define % e data base)
- [x] Criar endpoint `GET/PATCH/DELETE /api/v1/orcamentos/itens/{item_id}/` (edição manual)
- [x] Criar endpoint `GET /api/v1/obras/{id}/orcamento/resumo/` — itens com quantidade acumulada por medição e saldo restante

### 4.4 Frontend — Visualização de Orçamento

- [x] Criar `pages/OrcamentoPage.vue` (acessada por Engenheiro e Empresa)
- [x] Implementar tabela hierárquica expansível com `QTree` ou tabela customizada
- [x] Colunas: Código, Descrição, Un., Qtd Contratada, V. Unitário, Total, MO, MAT, BDI
- [x] Colunas extras: uma por medição aprovada com quantidade utilizada + coluna "Saldo Restante"
- [x] Mostrar tooltip de reajuste quando aplicável
- [x] Para PROINFRA e Engenheiro: formulário de importação (upload .xlsx) com confirmação de substituição
- [x] Para PROINFRA e Engenheiro: botão de edição inline por item

---

## FASE 5 — Diários de Obra

### 5.1 Backend — Modelos

- [x] Criar modelo `Diario` (obra, empresa, descrição, visto_por, colaboradores M2M)
- [x] Criar modelo `AnexoDiario` (diario, arquivo S3, tipo, publico, legenda, ordem)
- [x] Criar modelo `ComentarioDiario` (diario, engenheiro, texto)
- [x] Criar migrations

### 5.2 Backend — API de Diários

- [x] Criar serializer `DiarioSerializer` com anexos e comentários aninhados
- [x] Criar `DiarioViewSet` com filtros por obra
  - [x] Permissão: Empresa vê e cria apenas nas suas obras; Engenheiro vê todas as vinculadas
- [x] Criar endpoint `POST /api/v1/diarios/{id}/marcar-visto/` (Engenheiro)
  - [x] Seta `visto_por`, `data_visto`; dispara notificação e-mail para empresa
- [x] Criar endpoint `POST /api/v1/diarios/{id}/comentar/` (Engenheiro)
  - [x] Cria `ComentarioDiario`; dispara notificação para empresa
- [x] Criar endpoints de anexos: `GET/POST /api/v1/diarios/{id}/anexos/`, `DELETE /api/v1/diarios/anexos/{id}/`
  - [x] Upload multipart para S3
  - [x] Validar tipo e tamanho do arquivo
- [x] Criar endpoint `GET /api/v1/obras/{id}/galeria/` — fotos/vídeos com `publico=True` ordenados por data

### 5.3 Frontend — Diários

- [x] Criar `pages/DiariosList.vue`: feed/timeline com cards de diário
  - [x] Mostrar badge Visto/Não visto com data e nome do engenheiro
  - [x] Mostrar thumbnails de fotos
  - [x] Filtros por período e status de visualização
- [x] Criar `pages/DiarioPublicar.vue` (Empresa):
  - [x] Editor de texto rico (ou `<q-editor>`) para descrição
  - [x] Upload múltiplo com drag-and-drop (`QUploader`)
  - [x] Suporte a câmera no mobile (accept="image/*,video/*,audio/*")
  - [x] Checkboxes de colaboradores ativos da empresa
  - [x] Toggle "Foto pública/privada" por arquivo
  - [x] Preview de mídia antes de salvar
- [x] Criar `pages/DiarioDetalhe.vue`:
  - [x] Exibir descrição, fotos em galeria lightbox, vídeos, áudios
  - [x] Para Engenheiro: botão "Marcar como Visto" e área de comentários
  - [x] Exibir comentários existentes com autor e data
- [x] Criar `pages/GaleriaPage.vue`:
  - [x] Grid de fotos/vídeos com filtro por tipo, período
  - [x] Lightbox para visualização ampliada
  - [x] Identificar de qual diário/vistoria vem cada foto

---

## FASE 6 — Medições

### 6.1 Backend — Modelos

- [x] Criar modelo `Medicao` (obra, empresa, numero sequencial auto, status, justificativa_retorno, flag_retorno, data_criacao, data_aprovacao, aprovada_por)
- [x] Criar modelo `ItemMedicao` (medicao, item_orcamento FK, quantidade decimal)
- [x] Criar modelo `DocumentoMedicao` (medicao, arquivo, descrição)
- [x] Implementar lógica de numeração sequencial por obra em `Medicao.save()`
- [x] Criar migrations

### 6.2 Backend — API de Medições

- [x] Criar serializer `MedicaoSerializer` com itens e documentos aninhados
  - [x] Campo calculado: `valor_total` (soma de quantidade × valor_unitario_reajustado por item)
- [x] Criar `MedicaoViewSet`
  - [x] Empresa: pode criar, listar da sua obra, editar se não aprovada
  - [x] Engenheiro: pode listar das obras vinculadas, aprovar, retornar, reabrir
- [x] Criar action `submeter/`: Empresa muda status `rascunho → submetida`; dispara notificação para engenheiros vinculados
- [x] Criar action `aprovar/`: Engenheiro seta `status='aprovada'`, `aprovada_por`, `data_aprovacao`; dispara notificação para empresa; torna medição imutável
- [x] Criar action `retornar/`:
  - [x] Validar campo obrigatório `justificativa`
  - [x] Seta `status='retornada'`, `flag_retorno=True`, `justificativa_retorno`
  - [x] Dispara notificação para empresa
- [x] Criar action `reabrir/`: Engenheiro muda `status='submetida'`, limpa `aprovada_por` e `data_aprovacao`
- [x] Criar endpoints de documentos: `GET/POST /api/v1/medicoes/{id}/documentos/`, `GET/DEL /api/v1/medicoes/documentos/{id}/`

### 6.3 Frontend — Medições

- [x] Criar `pages/MedicoesList.vue`:
  - [x] Tabela com colunas: Nº, Data, Valor Total, Status (badge), Data Aprovação, Ações
  - [x] Para Empresa: banner de alerta laranja quando há medição com `flag_retorno=True`
  - [x] Expandir linha para ver itens com quantidades e valores
- [x] Criar `pages/MedicaoForm.vue` (Empresa):
  - [x] Tabela do orçamento com campo de quantidade editável por item
  - [x] Apenas itens folha (sem filhos) são editáveis
  - [x] Calcular subtotal em tempo real (quantidade × valor unitário reajustado)
  - [x] Mostrar saldo disponível por item (contratado − já medido em medições aprovadas)
  - [x] Totalizar valor da medição no rodapé
  - [x] Upload de documentos (NF, boleto, etc.)
  - [x] Botão "Salvar Rascunho" e botão "Submeter para Aprovação"
- [x] Criar `pages/MedicaoDetalhe.vue`:
  - [x] Ver itens e valores
  - [x] Exibir justificativa de retorno se houver
  - [x] Para Engenheiro: botões "Aprovar" e "Retornar" (modal obrigatório para justificativa)
  - [x] Para Engenheiro: botão "Reabrir" em medições aprovadas

---

## FASE 7 — Vistorias e Documentos da Obra

### 7.1 Backend — Modelos

- [x] Criar modelo `Vistoria` (obra, engenheiro, descrição, clima JSONField, data_vistoria)
- [x] Criar modelo `FotoVistoria` (vistoria, arquivo S3, legenda, publico, ordem)
- [x] Criar modelo `DocumentoObra` (obra, titulo, arquivo S3, tipo, criado_por)
- [x] Criar migrations

### 7.2 Backend — API de Vistorias

- [x] Criar serializer `VistoriaSerializer` com fotos aninhadas
- [x] Criar `VistoriaViewSet`
  - [x] Engenheiro vinculado: pode criar e editar
  - [x] Empresa vinculada: pode visualizar
- [x] Criar endpoints de fotos: `GET/POST /api/v1/vistorias/{id}/fotos/`
- [x] Upload de fotos para S3 em `vistorias/{obra_id}/{vistoria_id}/`
- [x] Ao criar vistoria: disparar notificação para empresa

### 7.3 Backend — API de Documentos da Obra

- [x] Criar serializer `DocumentoObraSerializer`
- [x] Criar `DocumentoObraViewSet`
  - [x] PROINFRA e Engenheiro vinculado: podem criar e deletar
  - [x] Empresa vinculada: pode visualizar
- [x] Upload para S3 em `obras/{obra_id}/documentos/`

### 7.4 Frontend — Vistorias

- [x] Criar `pages/VistoriasList.vue`: timeline de vistorias com fotos em grid
- [x] Criar `pages/VistoriaForm.vue` (Engenheiro):
  - [x] Textarea de descrição
  - [x] Chips de seleção múltipla de clima: Seco, Ensolarado, Nublado, Chuvoso, Ventoso
  - [x] Upload de fotos com toggle público/privado
  - [x] Data/hora automática

### 7.5 Frontend — Documentos da Obra

- [x] Criar `pages/DocumentosObra.vue`: lista de documentos com tipo (contrato, aditivo, projeto, outro)
- [x] Upload de novos documentos para Engenheiro e PROINFRA

### 7.6 Frontend — Colaboradores

- [x] Criar `pages/ColaboradoresList.vue` (Empresa): lista com ações de ativar/inativar
- [x] Criar formulário de cadastro de colaborador (nome + cargo)

---

## FASE 8 — Sistema de Notificações

### 8.1 Backend — Modelo e API

- [x] Criar modelo `Notificacao` (destinatario, tipo, titulo, mensagem, lida, link, criado_em)
- [x] Criar `NotificacaoViewSet`:
  - [x] `GET /api/v1/notificacoes/` — lista do usuário logado (não lidas primeiro)
  - [x] `POST /api/v1/notificacoes/{id}/marcar-lida/`
  - [x] `POST /api/v1/notificacoes/marcar-todas-lidas/`
  - [x] `GET /api/v1/notificacoes/contador/` → `{ nao_lidas: N }`
- [x] Criar função helper `criar_notificacao(destinatario, tipo, titulo, mensagem, link='')` centralizada

### 8.2 Backend — Celery Tasks

- [x] Configurar Celery com broker Redis
- [x] Configurar `django-celery-beat` para agendamento no banco
- [x] Criar task `enviar_email_notificacao(usuario_id, assunto, template_name, contexto)`:
  - [x] Verificar preferência de notificação do usuário antes de enviar
  - [x] Usar Django `send_mail` com templates HTML em `notificacoes/templates/emails/`
- [x] Criar task `verificar_diarios_atrasados()`:
  - [x] Para cada obra ativa, calcular dias desde último diário
  - [x] Se ≥ `limiar_alerta_dias`: criar `Notificacao` e disparar e-mail para empresa
  - [x] Agendar no `CELERY_BEAT_SCHEDULE` para rodar às 08h diariamente
- [x] Integrar `criar_notificacao` + `enviar_email_notificacao.delay()` em todos os eventos:
  - [x] Medição submetida → notificar engenheiros vinculados
  - [x] Medição aprovada → notificar empresa
  - [x] Medição retornada → notificar empresa
  - [x] Diário marcado como visto → notificar empresa
  - [x] Diário comentado → notificar empresa
  - [x] Nova vistoria → notificar empresa

### 8.3 Frontend — Notificações

- [x] Criar Pinia store `notificacoes.js` com: `contador`, `lista`, `fetchContador()`, `fetchLista()`, `marcarLida()`
- [x] Implementar polling a cada 60s para `fetchContador()` no `MainLayout.vue` (apenas quando autenticado)
- [x] Adicionar ícone de sino no header com `QBadge` mostrando contador
- [x] Criar dropdown de notificações (últimas 10) ao clicar no sino
- [x] Criar `pages/NotificacoesPage.vue`: lista completa com paginação e filtro por tipo

---

## FASE 9 — Dashboards e KPIs

### 9.1 Backend — Endpoints de Dashboard

- [x] Implementar `GET /api/v1/obras/{id}/dashboard/` retornando:
  - [x] `percentual_executado`: soma valor medições aprovadas / valor total orçamento × 100
  - [x] `valor_executado`: soma valor das medições aprovadas
  - [x] `valor_total_orcamento`: soma total do orçamento (com reajuste)
  - [x] `num_medicoes`: total de medições (por status)
  - [x] `num_diarios`: total de diários
  - [x] `num_vistorias`: total de vistorias
  - [x] `dias_de_obra`: data_inicio → hoje
  - [x] `dias_restantes`: hoje → previsao_termino
  - [x] `ultima_publicacao`: data do último diário ou vistoria
  - [x] `medicoes_por_numero`: lista com número, valor, status (para gráfico de barras)
  - [x] `cronograma_previsto_vs_executado`: dado mensal do cronograma vs executado real (se cronograma importado)
- [x] Implementar `GET /api/v1/obras/dashboard-geral/` para PROINFRA:
  - [x] Total de obras por status
  - [x] Obras com medições pendentes de aprovação
  - [x] Obras com alerta de diário (N dias sem publicação)
  - [x] Lista resumida de todas as obras com % executado

### 9.2 Frontend — Dashboard de Obra

- [x] Criar `pages/ObraDashboard.vue`:
  - [x] Cards de KPIs: % executado (com `QCircularProgress`), valor executado, dias restantes
  - [x] Barra de progresso horizontal (valor executado / total)
  - [x] Gráfico de barras (Chart.js): valor executado acumulado por medição
  - [x] Gráfico de linha: cronograma previsto (%) vs executado real (%) por mês
  - [x] Timeline das últimas publicações (diários + vistorias)
  - [x] Cards de alertas: medições aguardando aprovação, dias sem diário

### 9.3 Frontend — Dashboard Geral (PROINFRA)

- [x] Criar `pages/admin/DashboardGeral.vue`:
  - [x] Cards: obras ativas, paralisadas, concluídas
  - [x] Tabela de obras com % executado, status, última atividade
  - [x] Seção de alertas: obras com medições pendentes, obras sem diário recente

---

## FASE 10 — Geração de PDFs (WeasyPrint)

### 10.1 Backend — Infraestrutura

- [x] Instalar dependências do sistema no `Dockerfile` do backend: `pango`, `cairo`, `gdk-pixbuf`, `libffi` (necessárias para WeasyPrint)
- [x] Criar `relatorios/` app com `templates/relatorios/` e `views.py`
- [x] Criar função helper `gerar_pdf(template_name, contexto, nome_arquivo)` que retorna `HttpResponse` com Content-Type `application/pdf`
- [x] Criar `base_relatorio.html` com: brasão UFSM no header, dados da obra, data de geração, rodapé com paginação CSS (`@page`)

### 10.2 Templates de PDF

- [x] Criar `diario_obras.html`:
  - [x] Capa com dados da obra e período
  - [x] Para cada diário: data, descrição, colaboradores presentes, fotos (inline base64), comentários e data/engenheiro do visto
- [x] Criar `vistoria.html`:
  - [x] Dados da vistoria: data, engenheiro, clima, descrição
  - [x] Grid de fotos
- [x] Criar `medicao_resumo.html`:
  - [x] Tabela com todas as medições: número, data, valor, status, data aprovação
  - [x] Tabela de orçamento acumulado com quantidades por medição e saldo
- [x] Criar `orcamento_acumulado.html`:
  - [x] Tabela hierárquica do orçamento com colunas de cada medição aprovada e saldo restante
  - [x] Nota de rodapé sobre reajuste se aplicável

### 10.3 Backend — Endpoints de PDF

- [x] `GET /api/v1/obras/{id}/relatorios/diario-obras/` (aceitar `?data_inicio=&data_fim=`)
- [x] `GET /api/v1/obras/{id}/relatorios/medicoes/`
- [x] `GET /api/v1/obras/{id}/relatorios/orcamento/`
- [x] `GET /api/v1/vistorias/{id}/relatorios/`

### 10.4 Frontend — Botões de Exportação

- [x] Adicionar botão "Exportar PDF" nas páginas: Diários, Medições, Orçamento, Vistoria
- [x] Usar `window.open(url)` ou `<a :href="url" target="_blank">` para download
- [x] Adicionar seletor de período no modal de exportação do Diário de Obras

---

## FASE 11 — Painel Público de Transparência

### 11.1 Backend — API Pública

- [x] Criar `publico/` viewset sem autenticação:
  - [x] `GET /api/v1/publico/obras/`: lista obras ativas com ID, objeto, endereço, status, % executado
  - [x] `GET /api/v1/publico/obras/{id}/`: detalhes (sem dados financeiros, sem usuários)
  - [x] `GET /api/v1/publico/obras/{id}/fotos/`: fotos com `publico=True` de diários e vistorias
- [x] Configurar `DEFAULT_PERMISSION_CLASSES` para não exigir autenticação nessas rotas

### 11.2 Frontend — Painel Público

- [x] Criar `PublicLayout.vue` com header simples (brasão UFSM + título, sem sidebar)
- [x] Criar `pages/publico/ObrasPublicasPage.vue`:
  - [x] Cards/lista de obras com status badge e % executado como barra de progresso
  - [x] Busca por nome/objeto/endereço
  - [x] Filtro por status
- [x] Criar `pages/publico/ObraPublicaDetalhe.vue`:
  - [x] Dados da obra: nome, objeto, endereço, área, status, data início, previsão término, % executado
  - [x] Galeria de fotos públicas em grid com lightbox
- [x] Configurar rotas públicas (`/obras`, `/obras/:id`) sem guard de autenticação

---

## FASE 12 — Cronograma

### 12.1 Backend — Importador Cronograma

- [x] Criar `cronogramas/importers.py` com classe `CronogramaImporter`:
  - [x] Ler xlsx com `openpyxl`
  - [x] Detectar cabeçalho (similar ao orçamento)
  - [x] Identificar colunas mensais por padrão de data no cabeçalho
  - [x] Criar `ItemCronograma` com `dados_mensais` JSONField
  - [x] Retornar relatório de importação
- [x] Criar endpoints: `GET /api/v1/obras/{id}/cronograma/`, `POST importar/`, `GET/PATCH/DEL itens/{id}/`
- [x] Salvar arquivo Excel original no storage S3

### 12.2 Frontend — Visualização de Cronograma

- [x] Criar `pages/CronogramaPage.vue`:
  - [x] Tabela com código, descrição, data início, data fim, % previsto
  - [x] Colunas mensais com percentuais previstos
  - [x] Linha de totais
  - [x] Comparação visual: previsto vs executado (dados do dashboard)
- [x] Upload de arquivo para PROINFRA e Engenheiro vinculado

---

## FASE 13 — Polimento, Auditoria e Finalização

### 13.1 Auditoria

- [x] Instalar e configurar `django-auditlog`
- [x] Registrar modelos: `Medicao`, `Diario`, `Obra`, `Engenheiro`, `Empresa`
- [x] Criar endpoint `GET /api/v1/auditoria/?obra={id}` para PROINFRA e Engenheiros
- [x] Criar `pages/AuditoriaPage.vue`: timeline de ações com usuário, data, campo alterado, valor anterior/novo

### 13.2 Reajuste de Orçamento

- [x] Verificar que `valor_unitario_reajustado` está sendo usado corretamente em: serializer de ItemOrcamento, serializer de ItemMedicao (valor calculado), geração de PDFs
- [x] Adicionar indicador visual de reajuste na tabela de orçamento (tooltip/ícone)
- [x] Implementar endpoint `PATCH /api/v1/obras/{id}/orcamento/reajuste/` na UI
- [x] Adicionar nota de reajuste nos templates de PDF

### 13.3 PWA e Mobile

- [x] Gerar ícones PWA em múltiplos tamanhos a partir do brasão UFSM
- [x] Configurar `manifest.json` completo
- [x] Testar "Add to Home Screen" em Android e iOS
- [x] Verificar que upload de câmera funciona corretamente em mobile
- [x] Testar responsividade em viewport 375px, 768px, 1024px, 1440px

### 13.4 Script `check.sh`

- [x] Criar `check.sh` na raiz conforme especificado no PROJECT.md
- [x] Tornar executável: `chmod +x check.sh`
- [x] Testar o script em ambiente clean

### 13.5 Django Admin

- [x] Configurar `django-admin` com registro de modelos para operações técnicas de emergência
- [x] Usar tema `django-unfold` ou similar para melhorar a UI do admin

### 13.6 Segurança e produção

- [x] Verificar `DEBUG=False` em produção
- [x] Configurar `SECURE_HSTS_SECONDS`, `SECURE_SSL_REDIRECT` se HTTPS
- [x] Adicionar `ALLOWED_HOSTS` adequados
- [x] Configurar `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`
- [x] Adicionar `.env` ao `.gitignore`
- [x] Criar `.env.example` completo e documentado

### 13.7 Documentação

- [x] Criar `README.md` com: requisitos, como rodar com Docker, primeiros passos, como rodar `check.sh`
- [x] Documentar o `create_admin` management command
- [x] Documentar formato esperado dos arquivos Excel do OrcaFascio
- [x] Documentar processo de backup do PostgreSQL e RustFS (Local e S3 Remoto)

### 13.8 Testes de integração manuais

- [x] Fluxo completo: PROINFRA cria obra → vincula empresa e engenheiro → empresa importa colaboradores → publica diário → engenheiro marca como visto e comenta
- [x] Fluxo de medição: empresa cria rascunho → submete → engenheiro retorna (com justificativa) → empresa edita → submete novamente → engenheiro aprova → medição torna-se imutável
- [x] Verificar que notificações chegam (in-app + e-mail) para cada evento
- [x] Verificar geração de todos os PDFs
- [x] Verificar painel público sem login
- [x] Testar `check.sh` e verificar que detecta erros propositalmente inseridos
