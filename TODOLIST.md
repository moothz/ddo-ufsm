# TODOLIST — Diário de Obras PROINFRA UFSM

> Acompanhe cada tarefa: `[ ]` = pendente, `[/]` = em progresso, `[x]` = concluído.
> Siga a ordem das fases para evitar dependências quebradas.

---

## FASE 1 — Infraestrutura e Estrutura Base

### 1.1 Repositório e Docker

- [x] Criar repositório Git com estrutura base (`backend/`, `frontend/`, `nginx/`, `.env.example`)
- [x] Criar `docker-compose.yml` com serviços: `db`, `redis`, `minio`, `backend`, `celery`, `celery-beat`, `nginx`
- [x] Criar `docker-compose.dev.yml` com volumes de código para hot-reload
- [x] Criar `backend/Dockerfile` (Python 3.12 slim, instala deps do WeasyPrint: pango, cairo, etc.)
- [x] Criar `frontend/Dockerfile` (node:20-alpine, build Quasar para `/dist`)
- [x] Criar `nginx/Dockerfile` com `envsubst` no entrypoint para substituir `${HOST}` no nginx.conf
- [x] Criar `nginx/nginx.conf` com rotas para `/api/`, `/admin/`, `/static/`, `/` (Vue SPA)
- [x] Criar `.env.example` com todas as variáveis documentadas
- [x] Testar `docker compose up` e verificar todos os serviços sobem sem erro
- [x] Criar script `create_bucket.sh` para inicializar bucket MinIO `ddo-ufsm` no primeiro deploy

### 1.2 Projeto Django

- [x] Inicializar projeto Django com estrutura `config/settings/base.py`, `development.py`, `production.py`
- [x] Configurar `python-decouple` para leitura do `.env`
- [x] Configurar PostgreSQL via `psycopg2-binary` (settings lendo `DB_*` do `.env`)
- [x] Configurar Redis como cache (`CACHES`) e broker Celery
- [x] Configurar MinIO via `django-storages` (`S3Boto3Storage`)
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

- [ ] Criar serializer `ObraSerializer` completo
- [ ] Criar serializer `ObraListSerializer` (campos reduzidos para listagem)
- [ ] Criar `ObraViewSet` com filtro por tipo de usuário: PROINFRA vê todas, Engenheiro e Empresa veem apenas vinculadas
- [ ] Criar action `vincular-engenheiro` (POST, recebe `engenheiro_id`)
- [ ] Criar action `desvincular-engenheiro` (POST, recebe `engenheiro_id`)
- [ ] Criar action `dashboard/` (GET) retornando KPIs básicos da obra (implementação completa na Fase 9)
- [ ] Criar action `dashboard-geral/` (GET) com visão geral para PROINFRA
- [ ] Registrar rotas

### 3.3 Frontend — Páginas PROINFRA

- [ ] Criar `pages/admin/ObrasList.vue`: tabela de obras com status badge, filtros, botão "Nova Obra"
- [ ] Criar `pages/admin/ObraForm.vue`: formulário de criação/edição de obra
- [ ] Criar `pages/admin/EngenheirosList.vue`: tabela com ações de ativar/desativar
- [ ] Criar `pages/admin/EngenheirosForm.vue`: formulário de cadastro de engenheiro (SIAPE + senha)
- [ ] Criar `pages/admin/EmpresasList.vue`: tabela com ações de ativar/desativar
- [ ] Criar `pages/admin/EmpresasForm.vue`: formulário de cadastro de empresa (CNPJ + senha)
- [ ] Criar `pages/admin/ObraDetalhe.vue`: detalhes da obra + vincular/desvincular engenheiros
- [ ] Implementar navegação no `MainLayout.vue` sidebar para PROINFRA

---

## FASE 4 — Orçamento (Importação Excel + Visualização)

### 4.1 Backend — Modelos

- [ ] Criar modelo `Orcamento` (OneToOne → Obra, campos de reajuste)
- [ ] Criar modelo `ItemOrcamento` com hierarquia (item_pai FK para si mesmo)
- [ ] Criar migrations

### 4.2 Backend — Importador Excel

- [ ] Criar `orcamentos/importers.py` com classe `OrcamentoImporter`
  - [ ] Ler arquivo xlsx com `openpyxl`
  - [ ] Detectar cabeçalho nas linhas 4-5
  - [ ] Mapear colunas pelo texto (case-insensitive, strip, suportar variações do OrcaFascio)
  - [ ] Identificar hierarquia pelo código (`"1"` vs `"1.1"`)
  - [ ] Criar/atualizar `ItemOrcamento` com todos os campos (valor, MO, MAT, BDI, unidade, quantidade)
  - [ ] Retornar relatório: `{ itens_importados, erros, avisos }`
- [ ] Criar endpoint `POST /api/v1/obras/{id}/orcamento/importar/` com suporte a `?substituir=true`
- [ ] Salvar arquivo Excel original no MinIO em `orcamentos/{obra_id}/`

### 4.3 Backend — API de Orçamento

- [ ] Criar serializer `OrcamentoSerializer` com itens aninhados
- [ ] Criar serializer `ItemOrcamentoSerializer` com campo calculado `valor_unitario_reajustado`
- [ ] Criar endpoint `GET /api/v1/obras/{id}/orcamento/` (lista hierárquica)
- [ ] Criar endpoint `PATCH /api/v1/obras/{id}/orcamento/reajuste/` (define % e data base)
- [ ] Criar endpoint `GET/PATCH/DELETE /api/v1/orcamentos/itens/{item_id}/` (edição manual)
- [ ] Criar endpoint `GET /api/v1/obras/{id}/orcamento/resumo/` — itens com quantidade acumulada por medição e saldo restante

### 4.4 Frontend — Visualização de Orçamento

- [ ] Criar `pages/OrcamentoPage.vue` (acessada por Engenheiro e Empresa)
- [ ] Implementar tabela hierárquica expansível com `QTree` ou tabela customizada
- [ ] Colunas: Código, Descrição, Un., Qtd Contratada, V. Unitário, Total, MO, MAT, BDI
- [ ] Colunas extras: uma por medição aprovada com quantidade utilizada + coluna "Saldo Restante"
- [ ] Mostrar tooltip de reajuste quando aplicável
- [ ] Para PROINFRA e Engenheiro: formulário de importação (upload .xlsx) com confirmação de substituição
- [ ] Para PROINFRA e Engenheiro: botão de edição inline por item

---

## FASE 5 — Diários de Obra

### 5.1 Backend — Modelos

- [ ] Criar modelo `Diario` (obra, empresa, descrição, visto_por, colaboradores M2M)
- [ ] Criar modelo `AnexoDiario` (diario, arquivo MinIO, tipo, publico, legenda, ordem)
- [ ] Criar modelo `ComentarioDiario` (diario, engenheiro, texto)
- [ ] Criar migrations

### 5.2 Backend — API de Diários

- [ ] Criar serializer `DiarioSerializer` com anexos e comentários aninhados
- [ ] Criar `DiarioViewSet` com filtros por obra
  - [ ] Permissão: Empresa vê e cria apenas nas suas obras; Engenheiro vê todas as vinculadas
- [ ] Criar endpoint `POST /api/v1/diarios/{id}/marcar-visto/` (Engenheiro)
  - [ ] Seta `visto_por`, `data_visto`; dispara notificação e-mail para empresa
- [ ] Criar endpoint `POST /api/v1/diarios/{id}/comentar/` (Engenheiro)
  - [ ] Cria `ComentarioDiario`; dispara notificação para empresa
- [ ] Criar endpoints de anexos: `GET/POST /api/v1/diarios/{id}/anexos/`, `DELETE /api/v1/diarios/anexos/{id}/`
  - [ ] Upload multipart para MinIO
  - [ ] Validar tipo e tamanho do arquivo
- [ ] Criar endpoint `GET /api/v1/obras/{id}/galeria/` — fotos/vídeos com `publico=True` ordenados por data

### 5.3 Frontend — Diários

- [ ] Criar `pages/DiariosList.vue`: feed/timeline com cards de diário
  - [ ] Mostrar badge Visto/Não visto com data e nome do engenheiro
  - [ ] Mostrar thumbnails de fotos
  - [ ] Filtros por período e status de visualização
- [ ] Criar `pages/DiarioPublicar.vue` (Empresa):
  - [ ] Editor de texto rico (ou `<q-editor>`) para descrição
  - [ ] Upload múltiplo com drag-and-drop (`QUploader`)
  - [ ] Suporte a câmera no mobile (accept="image/*,video/*,audio/*")
  - [ ] Checkboxes de colaboradores ativos da empresa
  - [ ] Toggle "Foto pública/privada" por arquivo
  - [ ] Preview de mídia antes de salvar
- [ ] Criar `pages/DiarioDetalhe.vue`:
  - [ ] Exibir descrição, fotos em galeria lightbox, vídeos, áudios
  - [ ] Para Engenheiro: botão "Marcar como Visto" e área de comentários
  - [ ] Exibir comentários existentes com autor e data
- [ ] Criar `pages/GaleriaPage.vue`:
  - [ ] Grid de fotos/vídeos com filtro por tipo, período
  - [ ] Lightbox para visualização ampliada
  - [ ] Identificar de qual diário/vistoria vem cada foto

---

## FASE 6 — Medições

### 6.1 Backend — Modelos

- [ ] Criar modelo `Medicao` (obra, empresa, numero sequencial auto, status, justificativa_retorno, flag_retorno, data_criacao, data_aprovacao, aprovada_por)
- [ ] Criar modelo `ItemMedicao` (medicao, item_orcamento FK, quantidade decimal)
- [ ] Criar modelo `DocumentoMedicao` (medicao, arquivo, descrição)
- [ ] Implementar lógica de numeração sequencial por obra em `Medicao.save()`
- [ ] Criar migrations

### 6.2 Backend — API de Medições

- [ ] Criar serializer `MedicaoSerializer` com itens e documentos aninhados
  - [ ] Campo calculado: `valor_total` (soma de quantidade × valor_unitario_reajustado por item)
- [ ] Criar `MedicaoViewSet`
  - [ ] Empresa: pode criar, listar da sua obra, editar se não aprovada
  - [ ] Engenheiro: pode listar das obras vinculadas, aprovar, retornar, reabrir
- [ ] Criar action `submeter/`: Empresa muda status `rascunho → submetida`; dispara notificação para engenheiros vinculados
- [ ] Criar action `aprovar/`: Engenheiro seta `status='aprovada'`, `aprovada_por`, `data_aprovacao`; dispara notificação para empresa; torna medição imutável
- [ ] Criar action `retornar/`:
  - [ ] Validar campo obrigatório `justificativa`
  - [ ] Seta `status='retornada'`, `flag_retorno=True`, `justificativa_retorno`
  - [ ] Dispara notificação para empresa
- [ ] Criar action `reabrir/`: Engenheiro muda `status='submetida'`, limpa `aprovada_por` e `data_aprovacao`
- [ ] Criar endpoints de documentos: `GET/POST /api/v1/medicoes/{id}/documentos/`, `GET/DEL /api/v1/medicoes/documentos/{id}/`

### 6.3 Frontend — Medições

- [ ] Criar `pages/MedicoesList.vue`:
  - [ ] Tabela com colunas: Nº, Data, Valor Total, Status (badge), Data Aprovação, Ações
  - [ ] Para Empresa: banner de alerta laranja quando há medição com `flag_retorno=True`
  - [ ] Expandir linha para ver itens com quantidades e valores
- [ ] Criar `pages/MedicaoForm.vue` (Empresa):
  - [ ] Tabela do orçamento com campo de quantidade editável por item
  - [ ] Apenas itens folha (sem filhos) são editáveis
  - [ ] Calcular subtotal em tempo real (quantidade × valor unitário reajustado)
  - [ ] Mostrar saldo disponível por item (contratado − já medido em medições aprovadas)
  - [ ] Totalizar valor da medição no rodapé
  - [ ] Upload de documentos (NF, boleto, etc.)
  - [ ] Botão "Salvar Rascunho" e botão "Submeter para Aprovação"
- [ ] Criar `pages/MedicaoDetalhe.vue`:
  - [ ] Ver itens e valores
  - [ ] Exibir justificativa de retorno se houver
  - [ ] Para Engenheiro: botões "Aprovar" e "Retornar" (modal obrigatório para justificativa)
  - [ ] Para Engenheiro: botão "Reabrir" em medições aprovadas

---

## FASE 7 — Vistorias e Documentos da Obra

### 7.1 Backend — Modelos

- [ ] Criar modelo `Vistoria` (obra, engenheiro, descrição, clima JSONField, data_vistoria)
- [ ] Criar modelo `FotoVistoria` (vistoria, arquivo MinIO, legenda, publico, ordem)
- [ ] Criar modelo `DocumentoObra` (obra, titulo, arquivo MinIO, tipo, criado_por)
- [ ] Criar migrations

### 7.2 Backend — API de Vistorias

- [ ] Criar serializer `VistoriaSerializer` com fotos aninhadas
- [ ] Criar `VistoriaViewSet`
  - [ ] Engenheiro vinculado: pode criar e editar
  - [ ] Empresa vinculada: pode visualizar
- [ ] Criar endpoints de fotos: `GET/POST /api/v1/vistorias/{id}/fotos/`
- [ ] Upload de fotos para MinIO em `vistorias/{obra_id}/{vistoria_id}/`
- [ ] Ao criar vistoria: disparar notificação para empresa

### 7.3 Backend — API de Documentos da Obra

- [ ] Criar serializer `DocumentoObraSerializer`
- [ ] Criar `DocumentoObraViewSet`
  - [ ] PROINFRA e Engenheiro vinculado: podem criar e deletar
  - [ ] Empresa vinculada: pode visualizar
- [ ] Upload para MinIO em `obras/{obra_id}/documentos/`

### 7.4 Frontend — Vistorias

- [ ] Criar `pages/VistoriasList.vue`: timeline de vistorias com fotos em grid
- [ ] Criar `pages/VistoriaForm.vue` (Engenheiro):
  - [ ] Textarea de descrição
  - [ ] Chips de seleção múltipla de clima: Seco, Ensolarado, Nublado, Chuvoso, Ventoso
  - [ ] Upload de fotos com toggle público/privado
  - [ ] Data/hora automática

### 7.5 Frontend — Documentos da Obra

- [ ] Criar `pages/DocumentosObra.vue`: lista de documentos com tipo (contrato, aditivo, projeto, outro)
- [ ] Upload de novos documentos para Engenheiro e PROINFRA

### 7.6 Frontend — Colaboradores

- [ ] Criar `pages/ColaboradoresList.vue` (Empresa): lista com ações de ativar/inativar
- [ ] Criar formulário de cadastro de colaborador (nome + cargo)

---

## FASE 8 — Sistema de Notificações

### 8.1 Backend — Modelo e API

- [ ] Criar modelo `Notificacao` (destinatario, tipo, titulo, mensagem, lida, link, criado_em)
- [ ] Criar `NotificacaoViewSet`:
  - [ ] `GET /api/v1/notificacoes/` — lista do usuário logado (não lidas primeiro)
  - [ ] `POST /api/v1/notificacoes/{id}/marcar-lida/`
  - [ ] `POST /api/v1/notificacoes/marcar-todas-lidas/`
  - [ ] `GET /api/v1/notificacoes/contador/` → `{ nao_lidas: N }`
- [ ] Criar função helper `criar_notificacao(destinatario, tipo, titulo, mensagem, link='')` centralizada

### 8.2 Backend — Celery Tasks

- [ ] Configurar Celery com broker Redis
- [ ] Configurar `django-celery-beat` para agendamento no banco
- [ ] Criar task `enviar_email_notificacao(usuario_id, assunto, template_name, contexto)`:
  - [ ] Verificar preferência de notificação do usuário antes de enviar
  - [ ] Usar Django `send_mail` com templates HTML em `notificacoes/templates/emails/`
- [ ] Criar task `verificar_diarios_atrasados()`:
  - [ ] Para cada obra ativa, calcular dias desde último diário
  - [ ] Se ≥ `limiar_alerta_dias`: criar `Notificacao` e disparar e-mail para empresa
  - [ ] Agendar no `CELERY_BEAT_SCHEDULE` para rodar às 08h diariamente
- [ ] Integrar `criar_notificacao` + `enviar_email_notificacao.delay()` em todos os eventos:
  - [ ] Medição submetida → notificar engenheiros vinculados
  - [ ] Medição aprovada → notificar empresa
  - [ ] Medição retornada → notificar empresa
  - [ ] Diário marcado como visto → notificar empresa
  - [ ] Diário comentado → notificar empresa
  - [ ] Nova vistoria → notificar empresa

### 8.3 Frontend — Notificações

- [ ] Criar Pinia store `notificacoes.js` com: `contador`, `lista`, `fetchContador()`, `fetchLista()`, `marcarLida()`
- [ ] Implementar polling a cada 60s para `fetchContador()` no `MainLayout.vue` (apenas quando autenticado)
- [ ] Adicionar ícone de sino no header com `QBadge` mostrando contador
- [ ] Criar dropdown de notificações (últimas 10) ao clicar no sino
- [ ] Criar `pages/NotificacoesPage.vue`: lista completa com paginação e filtro por tipo

---

## FASE 9 — Dashboards e KPIs

### 9.1 Backend — Endpoints de Dashboard

- [ ] Implementar `GET /api/v1/obras/{id}/dashboard/` retornando:
  - [ ] `percentual_executado`: soma valor medições aprovadas / valor total orçamento × 100
  - [ ] `valor_executado`: soma valor das medições aprovadas
  - [ ] `valor_total_orcamento`: soma total do orçamento (com reajuste)
  - [ ] `num_medicoes`: total de medições (por status)
  - [ ] `num_diarios`: total de diários
  - [ ] `num_vistorias`: total de vistorias
  - [ ] `dias_de_obra`: data_inicio → hoje
  - [ ] `dias_restantes`: hoje → previsao_termino
  - [ ] `ultima_publicacao`: data do último diário ou vistoria
  - [ ] `medicoes_por_numero`: lista com número, valor, status (para gráfico de barras)
  - [ ] `cronograma_previsto_vs_executado`: dado mensal do cronograma vs executado real (se cronograma importado)
- [ ] Implementar `GET /api/v1/obras/dashboard-geral/` para PROINFRA:
  - [ ] Total de obras por status
  - [ ] Obras com medições pendentes de aprovação
  - [ ] Obras com alerta de diário (N dias sem publicação)
  - [ ] Lista resumida de todas as obras com % executado

### 9.2 Frontend — Dashboard de Obra

- [ ] Criar `pages/ObraDashboard.vue`:
  - [ ] Cards de KPIs: % executado (com `QCircularProgress`), valor executado, dias restantes
  - [ ] Barra de progresso horizontal (valor executado / total)
  - [ ] Gráfico de barras (Chart.js): valor executado acumulado por medição
  - [ ] Gráfico de linha: cronograma previsto (%) vs executado real (%) por mês
  - [ ] Timeline das últimas publicações (diários + vistorias)
  - [ ] Cards de alertas: medições aguardando aprovação, dias sem diário

### 9.3 Frontend — Dashboard Geral (PROINFRA)

- [ ] Criar `pages/admin/DashboardGeral.vue`:
  - [ ] Cards: obras ativas, paralisadas, concluídas
  - [ ] Tabela de obras com % executado, status, última atividade
  - [ ] Seção de alertas: obras com medições pendentes, obras sem diário recente

---

## FASE 10 — Geração de PDFs (WeasyPrint)

### 10.1 Backend — Infraestrutura

- [ ] Instalar dependências do sistema no `Dockerfile` do backend: `pango`, `cairo`, `gdk-pixbuf`, `libffi` (necessárias para WeasyPrint)
- [ ] Criar `relatorios/` app com `templates/relatorios/` e `views.py`
- [ ] Criar função helper `gerar_pdf(template_name, contexto, nome_arquivo)` que retorna `HttpResponse` com Content-Type `application/pdf`
- [ ] Criar `base_relatorio.html` com: brasão UFSM no header, dados da obra, data de geração, rodapé com paginação CSS (`@page`)

### 10.2 Templates de PDF

- [ ] Criar `diario_obras.html`:
  - [ ] Capa com dados da obra e período
  - [ ] Para cada diário: data, descrição, colaboradores presentes, fotos (inline base64), comentários e data/engenheiro do visto
- [ ] Criar `vistoria.html`:
  - [ ] Dados da vistoria: data, engenheiro, clima, descrição
  - [ ] Grid de fotos
- [ ] Criar `medicao_resumo.html`:
  - [ ] Tabela com todas as medições: número, data, valor, status, data aprovação
  - [ ] Tabela de orçamento acumulado com quantidades por medição e saldo
- [ ] Criar `orcamento_acumulado.html`:
  - [ ] Tabela hierárquica do orçamento com colunas de cada medição aprovada e saldo restante
  - [ ] Nota de rodapé sobre reajuste se aplicável

### 10.3 Backend — Endpoints de PDF

- [ ] `GET /api/v1/obras/{id}/relatorios/diario-obras/` (aceitar `?data_inicio=&data_fim=`)
- [ ] `GET /api/v1/obras/{id}/relatorios/medicoes/`
- [ ] `GET /api/v1/obras/{id}/relatorios/orcamento/`
- [ ] `GET /api/v1/vistorias/{id}/relatorios/`

### 10.4 Frontend — Botões de Exportação

- [ ] Adicionar botão "Exportar PDF" nas páginas: Diários, Medições, Orçamento, Vistoria
- [ ] Usar `window.open(url)` ou `<a :href="url" target="_blank">` para download
- [ ] Adicionar seletor de período no modal de exportação do Diário de Obras

---

## FASE 11 — Painel Público de Transparência

### 11.1 Backend — API Pública

- [ ] Criar `publico/` viewset sem autenticação:
  - [ ] `GET /api/v1/publico/obras/`: lista obras ativas com ID, objeto, endereço, status, % executado
  - [ ] `GET /api/v1/publico/obras/{id}/`: detalhes (sem dados financeiros, sem usuários)
  - [ ] `GET /api/v1/publico/obras/{id}/fotos/`: fotos com `publico=True` de diários e vistorias
- [ ] Configurar `DEFAULT_PERMISSION_CLASSES` para não exigir autenticação nessas rotas

### 11.2 Frontend — Painel Público

- [ ] Criar `PublicLayout.vue` com header simples (brasão UFSM + título, sem sidebar)
- [ ] Criar `pages/publico/ObrasPublicasPage.vue`:
  - [ ] Cards/lista de obras com status badge e % executado como barra de progresso
  - [ ] Busca por nome/objeto/endereço
  - [ ] Filtro por status
- [ ] Criar `pages/publico/ObraPublicaDetalhe.vue`:
  - [ ] Dados da obra: nome, objeto, endereço, área, status, data início, previsão término, % executado
  - [ ] Galeria de fotos públicas em grid com lightbox
- [ ] Configurar rotas públicas (`/obras`, `/obras/:id`) sem guard de autenticação

---

## FASE 12 — Cronograma

### 12.1 Backend — Importador Cronograma

- [ ] Criar `cronogramas/importers.py` com classe `CronogramaImporter`:
  - [ ] Ler xlsx com `openpyxl`
  - [ ] Detectar cabeçalho (similar ao orçamento)
  - [ ] Identificar colunas mensais por padrão de data no cabeçalho
  - [ ] Criar `ItemCronograma` com `dados_mensais` JSONField
  - [ ] Retornar relatório de importação
- [ ] Criar endpoints: `GET /api/v1/obras/{id}/cronograma/`, `POST importar/`, `GET/PATCH/DEL itens/{id}/`
- [ ] Salvar arquivo Excel original no MinIO

### 12.2 Frontend — Visualização de Cronograma

- [ ] Criar `pages/CronogramaPage.vue`:
  - [ ] Tabela com código, descrição, data início, data fim, % previsto
  - [ ] Colunas mensais com percentuais previstos
  - [ ] Linha de totais
  - [ ] Comparação visual: previsto vs executado (dados do dashboard)
- [ ] Upload de arquivo para PROINFRA e Engenheiro vinculado

---

## FASE 13 — Polimento, Auditoria e Finalização

### 13.1 Auditoria

- [ ] Instalar e configurar `django-auditlog`
- [ ] Registrar modelos: `Medicao`, `Diario`, `Obra`, `Engenheiro`, `Empresa`
- [ ] Criar endpoint `GET /api/v1/auditoria/?obra={id}` para PROINFRA e Engenheiros
- [ ] Criar `pages/AuditoriaPage.vue`: timeline de ações com usuário, data, campo alterado, valor anterior/novo

### 13.2 Reajuste de Orçamento

- [ ] Verificar que `valor_unitario_reajustado` está sendo usado corretamente em: serializer de ItemOrcamento, serializer de ItemMedicao (valor calculado), geração de PDFs
- [ ] Adicionar indicador visual de reajuste na tabela de orçamento (tooltip/ícone)
- [ ] Implementar endpoint `PATCH /api/v1/obras/{id}/orcamento/reajuste/` na UI
- [ ] Adicionar nota de reajuste nos templates de PDF

### 13.3 PWA e Mobile

- [ ] Gerar ícones PWA em múltiplos tamanhos a partir do brasão UFSM
- [ ] Configurar `manifest.json` completo
- [ ] Testar "Add to Home Screen" em Android e iOS
- [ ] Verificar que upload de câmera funciona corretamente em mobile
- [ ] Testar responsividade em viewport 375px, 768px, 1024px, 1440px

### 13.4 Script `check.sh`

- [ ] Criar `check.sh` na raiz conforme especificado no PROJECT.md
- [ ] Tornar executável: `chmod +x check.sh`
- [ ] Testar o script em ambiente clean

### 13.5 Django Admin

- [ ] Configurar `django-admin` com registro de modelos para operações técnicas de emergência
- [ ] Usar tema `django-unfold` ou similar para melhorar a UI do admin

### 13.6 Segurança e produção

- [ ] Verificar `DEBUG=False` em produção
- [ ] Configurar `SECURE_HSTS_SECONDS`, `SECURE_SSL_REDIRECT` se HTTPS
- [ ] Adicionar `ALLOWED_HOSTS` adequados
- [ ] Configurar `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`
- [ ] Adicionar `.env` ao `.gitignore`
- [ ] Criar `.env.example` completo e documentado

### 13.7 Documentação

- [ ] Criar `README.md` com: requisitos, como rodar com Docker, primeiros passos, como rodar `check.sh`
- [ ] Documentar o `create_admin` management command
- [ ] Documentar formato esperado dos arquivos Excel do OrcaFascio
- [ ] Documentar processo de backup do PostgreSQL e MinIO

### 13.8 Testes de integração manuais

- [ ] Fluxo completo: PROINFRA cria obra → vincula empresa e engenheiro → empresa importa colaboradores → publica diário → engenheiro marca como visto e comenta
- [ ] Fluxo de medição: empresa cria rascunho → submete → engenheiro retorna (com justificativa) → empresa edita → submete novamente → engenheiro aprova → medição torna-se imutável
- [ ] Verificar que notificações chegam (in-app + e-mail) para cada evento
- [ ] Verificar geração de todos os PDFs
- [ ] Verificar painel público sem login
- [ ] Testar `check.sh` e verificar que detecta erros propositalmente inseridos
