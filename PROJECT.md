# Diário de Obras PROINFRA UFSM

## Visão Geral

Sistema web para fiscalização e registro de obras contratadas pela UFSM. Empresas contratadas publicam diários de obra, medições e cadastram colaboradores. Engenheiros da PROINFRA fiscalizam, aprovam e publicam vistorias. O PROINFRA (administrador) gerencia todos os cadastros.

---

## Índice

1. [Atores e Permissões](#1-atores-e-permissões)
2. [Identidade Visual UFSM](#2-identidade-visual-ufsm)
3. [Stack Tecnológica](#3-stack-tecnológica)
4. [Arquitetura Geral](#4-arquitetura-geral)
5. [Estrutura de Diretórios](#5-estrutura-de-diretórios)
6. [Modelos de Dados (Django)](#6-modelos-de-dados-django)
7. [API REST (DRF)](#7-api-rest-drf)
8. [Frontend (Vue 3 + Quasar)](#8-frontend-vue-3--quasar)
9. [Autenticação e Autorização](#9-autenticação-e-autorização)
10. [Armazenamento de Arquivos (RustFS / S3)](#10-armazenamento-de-arquivos-rustfs--s3)
11. [Notificações](#11-notificações)
12. [Geração de PDFs](#12-geração-de-pdfs)
13. [Importação de Excel](#13-importação-de-excel)
14. [Painel Público](#14-painel-público)
15. [Deploy e Infraestrutura Docker](#15-deploy-e-infraestrutura-docker)
16. [Configuração via `.env`](#16-configuração-via-env)
17. [Script de Verificação `check.sh`](#17-script-de-verificação-checksh)
18. [Auditoria e Logs](#18-auditoria-e-logs)
19. [Reajuste de Orçamento](#19-reajuste-de-orçamento)

---

## 1. Atores e Permissões

### 1.1 PROINFRA (Superusuário Administrador)

- Criado no primeiro deploy via script `create_admin.py` (management command Django)
- Acessa painel Vue dedicado para gestão administrativa
- **Pode:** cadastrar Engenheiros, Empresas, Obras; vincular Empresas e Engenheiros a Obras; ativar/desativar usuários; importar Orçamento e Cronograma (pode delegar a Engenheiros); configurar limiar de alerta de diário por obra; gerenciar reajustes de orçamento
- **Visualiza:** todas as obras, todos os dados

### 1.2 Engenheiro

- Login via SIAPE (string) + senha
- **Pode:** visualizar todas as obras; editar/interagir apenas nas obras vinculadas; marcar diários como "Visto" e comentar; aprovar ou retornar medições (retorno exige justificativa obrigatória); reabrir medições aprovadas; publicar vistorias; importar/editar orçamento e cronograma nas obras vinculadas
- **Não pode:** cadastrar outras obras ou usuários

### 1.3 Empresa

- Login via CNPJ (14 dígitos sem pontuação) + senha
- **Pode:** visualizar apenas as obras vinculadas a ela; publicar diários (com fotos, vídeos, áudios, funcionários); criar e editar medições não aprovadas; cadastrar colaboradores (nome e cargo); visualizar flag de "Medição retornada" no painel; gerenciar configurações de notificação no perfil
- **Não pode:** visualizar outras obras, ver informações de outros atores

### 1.4 Acesso Público (sem login)

- Painel de transparência: exibe dados básicos das obras (nome, objeto, endereço, status, % executado) e fotos marcadas como públicas

---

## 2. Identidade Visual UFSM

### 2.1 Paleta de Cores

Extraída diretamente do CSS oficial do site UFSM (`www.ufsm.br`):

| Token            | Descrição                     | Hex       |
|------------------|-------------------------------|-----------|
| `primary`        | Azul marinho UFSM (principal) | `#21376b` |
| `primary-dark`   | Hover/ativo do primário       | `#1a2c56` |
| `secondary`      | Azul informativo              | `#007abb` |
| `accent`         | Verde sucesso                 | `#198754` |
| `negative`       | Vermelho erro                 | `#dc3545` |
| `warning`        | Amarelo aviso                 | `#ffc107` |
| `dark`           | Texto escuro                  | `#1c1c1c` |
| `light`          | Fundo claro                   | `#f8f9fa` |
| `border`         | Bordas padrão                 | `#dee2e6` |

### 2.2 Tipografia

- **Fonte principal:** `Rawline` — fonte customizada da UFSM. Para uso offline/autossuficiente no sistema, baixar e hospedar localmente os arquivos `.woff2` do Rawline (disponíveis em https://rawline.netlify.app/ — licença SIL OFL 1.1).
- **Fallback:** `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`
- **Tamanhos base:** 1rem body, escala Bootstrap padrão

### 2.3 Aplicação no Quasar

```js
// quasar.config.js
brand: {
  primary: '#21376b',
  secondary: '#007abb',
  accent: '#198754',
  dark: '#1c1c1c',
  positive: '#198754',
  negative: '#dc3545',
  info: '#007abb',
  warning: '#ffc107',
}
```

### 2.4 Componentes Visuais

- **Header/Navbar:** fundo `#21376b`, texto branco, logotipo/brasão da UFSM à esquerda
- **Sidebar:** fundo levemente mais escuro (`#1a2c56`), ícones + labels
- **Cards:** fundo branco, sombra sutil, bordas arredondadas `4px`
- **Botões primários:** `#21376b` com hover `#1a2c56`
- **Links:** `#204c90` com hover `#1a3d73` (conforme CSS original UFSM)
- **Status badges:** cores semânticas (aprovado=verde, retornado=laranja, pendente=cinza, visto=azul)

---

## 3. Stack Tecnológica

### Backend
| Componente       | Versão alvo | Função                                 |
|------------------|-------------|----------------------------------------|
| Python           | 3.12+       | Runtime                                |
| Django           | 5.x         | Framework web                          |
| Django REST Framework | 3.15+  | API REST                               |
| djangorestframework-simplejwt | 5.x | Autenticação JWT                  |
| django-cors-headers | latest   | CORS para SPA Vue                      |
| django-auditlog  | latest      | Log de auditoria básica                |
| django-storages  | latest      | Integração S3 (RustFS)                 |
| openpyxl         | latest      | Leitura de Excel (orçamento/cronograma)|
| weasyprint       | latest      | Geração de PDFs                        |
| celery           | 5.x         | Filas assíncronas (e-mails, alertas)   |
| redis            | 7.x         | Broker Celery + cache                  |
| psycopg2-binary  | latest      | Driver PostgreSQL                      |
| Pillow           | latest      | Processamento de imagens               |
| python-decouple  | latest      | Leitura do `.env`                      |

### Frontend
| Componente   | Versão alvo | Função                            |
|--------------|-------------|-----------------------------------|
| Node.js      | 20+ LTS     | Runtime build                     |
| Vue 3        | 3.4+        | Framework reativo                 |
| Quasar       | 2.x         | UI framework (PWA, responsivo)    |
| Pinia        | 2.x         | Estado global                     |
| Vue Router   | 4.x         | Roteamento SPA                    |
| Axios        | latest      | Cliente HTTP                      |
| Chart.js + vue-chartjs | latest | Gráficos no dashboard       |
| dayjs        | latest      | Manipulação de datas              |

### Infraestrutura
| Componente   | Versão alvo | Função                                    |
|--------------|-------------|-------------------------------------------|
| PostgreSQL   | 16+         | Banco de dados principal                  |
| RustFS       | latest      | Armazenamento de arquivos (S3-compatible) |
| Redis        | 7+          | Broker Celery + cache                     |
| Nginx        | 1.25+       | Proxy reverso, serve estáticos do Vue     |
| Docker       | 24+         | Containerização                           |
| Docker Compose | 2.x      | Orquestração local e produção             |

---

## 4. Arquitetura Geral

```
┌─────────────────────────────────────────────────────────┐
│                        Nginx                            │
│   Porta 80/443 → proxy para Django e serve /static/    │
│   Domínio configurável via .env (HOST)                  │
└───────────┬────────────────────────┬────────────────────┘
            │                        │
     ┌──────▼──────┐         ┌───────▼──────┐
     │  Django API  │         │   Vue/Quasar │
     │  (Gunicorn)  │         │  (estáticos) │
     │  Port 8000   │         │   /dist/     │
     └──────┬───────┘         └──────────────┘
            │
   ┌────────┼────────────────────┐
   │        │                    │
┌──▼──┐ ┌───▼──┐  ┌─────────┐  ┌▼──────┐
│ PG  │ │Redis │  │ RustFS  │  │Celery │
│ DB  │ │Cache │  │ Arquivos│  │Worker │
└─────┘ └──────┘  └─────────┘  └───────┘
```

### Fluxo de autenticação

1. Frontend envia `POST /api/auth/login/` com credenciais
2. Backend retorna `access_token` (15min) + `refresh_token` (7d)
3. Frontend armazena tokens no `localStorage` (Quasar PWA) ou `sessionStorage`
4. Requests autenticados: header `Authorization: Bearer <access_token>`
5. Renovação automática via interceptor Axios com `POST /api/auth/token/refresh/`

---

## 5. Estrutura de Diretórios

```
ddo-ufsm/
├── backend/
│   ├── config/                    # Configurações Django
│   │   ├── settings/
│   │   │   ├── base.py
│   │   │   ├── development.py
│   │   │   └── production.py
│   │   ├── urls.py
│   │   ├── wsgi.py
│   │   └── asgi.py
│   ├── apps/
│   │   ├── accounts/              # Usuários (PROINFRA, Engenheiro, Empresa)
│   │   ├── obras/                 # Obras
│   │   ├── diarios/               # Diários de obra
│   │   ├── medicoes/              # Medições
│   │   ├── orcamentos/            # Orçamentos e itens (importação Excel)
│   │   ├── cronogramas/           # Cronogramas (importação Excel)
│   │   ├── vistorias/             # Vistorias de engenheiro
│   │   ├── colaboradores/         # Colaboradores da empresa
│   │   ├── notificacoes/          # Notificações in-app + e-mail
│   │   ├── auditoria/             # Log de auditoria
│   │   └── relatorios/            # Geração de PDFs (WeasyPrint)
│   ├── manage.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── assets/
│   │   │   └── fonts/             # Rawline (woff2 local)
│   │   ├── boot/                  # Arquivos de boot Quasar (axios, pinia, router)
│   │   ├── components/            # Componentes reutilizáveis
│   │   ├── composables/           # Composables Vue (useAuth, useNotifications, etc.)
│   │   ├── layouts/
│   │   │   ├── MainLayout.vue     # Layout autenticado (sidebar + header)
│   │   │   ├── AuthLayout.vue     # Layout telas de login
│   │   │   └── PublicLayout.vue   # Layout painel público
│   │   ├── pages/
│   │   │   ├── admin/             # Páginas PROINFRA
│   │   │   ├── engenheiro/        # Páginas Engenheiro
│   │   │   ├── empresa/           # Páginas Empresa
│   │   │   └── publico/           # Páginas Públicas (sem login)
│   │   ├── router/
│   │   │   └── index.js
│   │   ├── stores/                # Pinia stores
│   │   │   ├── auth.js
│   │   │   ├── notificacoes.js
│   │   │   └── obras.js
│   │   └── services/              # Camada de API (axios wrappers)
│   ├── public/
│   │   ├── icons/
│   │   └── favicon.ico
│   ├── quasar.config.js
│   ├── package.json
│   └── Dockerfile
├── nginx/
│   ├── nginx.conf                 # Template com variáveis de env
│   └── Dockerfile
├── docker-compose.yml             # Produção
├── docker-compose.dev.yml         # Desenvolvimento
├── .env.example
├── .env                           # Não versionado
├── check.sh                       # Script de verificação pré-deploy
└── PROJECT.md
```

---

## 6. Modelos de Dados (Django)

### 6.1 `accounts` app

#### `Usuario` (AbstractBaseUser + PermissionsMixin)
```python
tipo           = CharField(choices=['proinfra', 'engenheiro', 'empresa'])
email          = EmailField(unique=True, null=True, blank=True)
nome           = CharField(max_length=255)
ativo          = BooleanField(default=True)  # soft disable pelo PROINFRA
notif_medicao_retornada    = BooleanField(default=True)
notif_medicao_aprovada     = BooleanField(default=True)
notif_nova_vistoria        = BooleanField(default=True)
notif_diario_visto         = BooleanField(default=True)
notif_diario_comentado     = BooleanField(default=True)
notif_alerta_diario        = BooleanField(default=True)
notif_nova_medicao         = BooleanField(default=True)  # para engenheiros
criado_em      = DateTimeField(auto_now_add=True)
atualizado_em  = DateTimeField(auto_now=True)
```

#### `Engenheiro` (OneToOne → Usuario)
```python
siape          = CharField(max_length=20, unique=True)  # campo de login
```

#### `Empresa` (OneToOne → Usuario)
```python
cnpj           = CharField(max_length=14, unique=True)  # campo de login
```

> **Observação:** O campo de login é determinado pelo `tipo` do usuário:
> - `engenheiro` → login por `siape`
> - `empresa` → login por `cnpj`
> - `proinfra` → login por `username` (superuser Django)

### 6.2 `obras` app

#### `Obra`
```python
numero_contrato   = CharField(max_length=100)
numero_processo   = CharField(max_length=100)
objeto_contratado = TextField()
cnpj_empresa      = CharField(max_length=14)
endereco          = TextField()
area_total        = DecimalField(max_digits=12, decimal_places=2)  # m²
valor_contrato    = DecimalField(max_digits=15, decimal_places=2)
data_inicio       = DateField(null=True)
previsao_termino  = DateField(null=True)
numero_aditivos   = IntegerField(default=0)
status            = CharField(choices=['ativa','paralisada','concluida','cancelada'], default='ativa')
id_obra           = CharField(max_length=20, unique=True)  # ex: "079/2025", gerado auto mas editável
empresa           = ForeignKey(Empresa, on_delete=PROTECT)
engenheiros       = ManyToManyField(Engenheiro, blank=True)
limiar_alerta_dias = IntegerField(default=5)  # dias sem diário → alerta
criado_em         = DateTimeField(auto_now_add=True)
atualizado_em     = DateTimeField(auto_now=True)
```

### 6.3 `colaboradores` app

#### `Colaborador`
```python
empresa        = ForeignKey(Empresa, on_delete=CASCADE)
nome           = CharField(max_length=255)
cargo          = CharField(max_length=255)
ativo          = BooleanField(default=True)
criado_em      = DateTimeField(auto_now_add=True)
```

### 6.4 `orcamentos` app

#### `Orcamento`
```python
obra           = OneToOneField(Obra, on_delete=CASCADE, related_name='orcamento')
importado_em   = DateTimeField(auto_now_add=True)
atualizado_em  = DateTimeField(auto_now=True)
reajuste_percentual = DecimalField(max_digits=6, decimal_places=4, default=0)  # ex: 0.05 = 5%
reajuste_data_base  = DateField(null=True)  # a partir de quando se aplica o reajuste
```

#### `ItemOrcamento`
```python
orcamento      = ForeignKey(Orcamento, on_delete=CASCADE, related_name='itens')
codigo         = CharField(max_length=20)       # ex: "1", "1.1", "1.2", "2"
descricao      = TextField()
unidade        = CharField(max_length=30)
quantidade_contratada = DecimalField(max_digits=15, decimal_places=4)
valor_unitario = DecimalField(max_digits=15, decimal_places=4)
valor_unitario_mo  = DecimalField(max_digits=15, decimal_places=4, default=0)   # mão de obra
valor_unitario_mat = DecimalField(max_digits=15, decimal_places=4, default=0)   # materiais
bdi            = DecimalField(max_digits=6, decimal_places=4, default=0)        # percentual BDI
eh_item_pai    = BooleanField(default=False)    # True se o código não tem ponto (1, 2, 3...)
item_pai       = ForeignKey('self', null=True, blank=True, on_delete=SET_NULL)
ordem          = IntegerField(default=0)
```

> **Lógica de reajuste:** O valor exibido = `valor_unitario * (1 + reajuste_percentual)` quando `data_referencia >= reajuste_data_base`. O valor base é sempre preservado; o reajuste é calculado na serialização.

### 6.5 `cronogramas` app

#### `Cronograma`
```python
obra           = OneToOneField(Obra, on_delete=CASCADE, related_name='cronograma')
importado_em   = DateTimeField(auto_now_add=True)
atualizado_em  = DateTimeField(auto_now=True)
```

#### `ItemCronograma`
```python
cronograma     = ForeignKey(Cronograma, on_delete=CASCADE, related_name='itens')
codigo         = CharField(max_length=20)
descricao      = TextField()
data_inicio    = DateField(null=True)
data_fim       = DateField(null=True)
percentual     = DecimalField(max_digits=6, decimal_places=2, default=0)  # % do total
ordem          = IntegerField(default=0)
dados_mensais  = JSONField(default=dict)  # {"2025-01": 10.5, "2025-02": 20.0, ...}
```

### 6.6 `diarios` app

#### `Diario`
```python
obra           = ForeignKey(Obra, on_delete=CASCADE, related_name='diarios')
empresa        = ForeignKey(Empresa, on_delete=PROTECT)
descricao      = TextField()
data_publicacao = DateTimeField(auto_now_add=True)
atualizado_em  = DateTimeField(auto_now=True)
visto_por      = ForeignKey(Engenheiro, null=True, blank=True, on_delete=SET_NULL)
data_visto     = DateTimeField(null=True)
colaboradores  = ManyToManyField(Colaborador, blank=True)
```

#### `AnexoDiario`
```python
diario         = ForeignKey(Diario, on_delete=CASCADE, related_name='anexos')
arquivo        = FileField(upload_to='diarios/')   # armazenado no RustFS/S3
tipo           = CharField(choices=['foto','video','audio'])
publico        = BooleanField(default=True)        # exibir no painel público?
legenda        = CharField(max_length=255, blank=True)
ordem          = IntegerField(default=0)
criado_em      = DateTimeField(auto_now_add=True)
```

#### `ComentarioDiario`
```python
diario         = ForeignKey(Diario, on_delete=CASCADE, related_name='comentarios')
engenheiro     = ForeignKey(Engenheiro, on_delete=PROTECT)
texto          = TextField()
criado_em      = DateTimeField(auto_now_add=True)
```

### 6.7 `medicoes` app

#### `Medicao`
```python
obra           = ForeignKey(Obra, on_delete=CASCADE, related_name='medicoes')
empresa        = ForeignKey(Empresa, on_delete=PROTECT)
numero         = IntegerField()                    # sequencial por obra, gerado automaticamente
status         = CharField(choices=[
                    'rascunho',      # recém-criada, editável
                    'submetida',     # enviada para aprovação do engenheiro
                    'aprovada',      # aprovada, imutável
                    'retornada',     # retornada para correção
                 ], default='rascunho')
justificativa_retorno = TextField(blank=True)      # obrigatória ao retornar
aprovada_por   = ForeignKey(Engenheiro, null=True, blank=True, on_delete=SET_NULL)
data_criacao   = DateTimeField(auto_now_add=True)
data_aprovacao = DateTimeField(null=True)
flag_retorno   = BooleanField(default=False)       # exibido no painel da empresa
```

#### `ItemMedicao`
```python
medicao        = ForeignKey(Medicao, on_delete=CASCADE, related_name='itens')
item_orcamento = ForeignKey(ItemOrcamento, on_delete=PROTECT)
quantidade     = DecimalField(max_digits=15, decimal_places=4)
# valor_total calculado = quantidade * item_orcamento.valor_unitario (com reajuste se aplicável)
```

#### `DocumentoMedicao`
```python
medicao        = ForeignKey(Medicao, on_delete=CASCADE, related_name='documentos')
arquivo        = FileField(upload_to='medicoes/')
descricao      = CharField(max_length=255, blank=True)  # ex: "Nota Fiscal", "Boleto"
criado_em      = DateTimeField(auto_now_add=True)
```

### 6.8 `vistorias` app

#### `Vistoria`
```python
obra           = ForeignKey(Obra, on_delete=CASCADE, related_name='vistorias')
engenheiro     = ForeignKey(Engenheiro, on_delete=PROTECT)
descricao      = TextField()
clima          = JSONField(default=list)  # ["seco", "ensolarado", "nublado", "chuvoso", "ventoso"]
data_vistoria  = DateTimeField(auto_now_add=True)
```

#### `FotoVistoria`
```python
vistoria       = ForeignKey(Vistoria, on_delete=CASCADE, related_name='fotos')
arquivo        = FileField(upload_to='vistorias/')
legenda        = CharField(max_length=255, blank=True)
publico        = BooleanField(default=True)
ordem          = IntegerField(default=0)
```

### 6.9 `obras` app — Documentos gerais

#### `DocumentoObra`
```python
obra           = ForeignKey(Obra, on_delete=CASCADE, related_name='documentos')
titulo         = CharField(max_length=255)
arquivo        = FileField(upload_to='obras/documentos/')
tipo           = CharField(choices=['contrato','aditivo','projeto','outro'])
criado_por     = ForeignKey(Usuario, on_delete=PROTECT)
criado_em      = DateTimeField(auto_now_add=True)
```

### 6.10 `notificacoes` app

#### `Notificacao` (in-app)
```python
destinatario   = ForeignKey(Usuario, on_delete=CASCADE, related_name='notificacoes')
tipo           = CharField(max_length=50)   # ex: 'medicao_retornada', 'diario_comentado'
titulo         = CharField(max_length=255)
mensagem       = TextField()
lida           = BooleanField(default=False)
link           = CharField(max_length=500, blank=True)  # URL relativa no frontend
criado_em      = DateTimeField(auto_now_add=True)
```

---

## 7. API REST (DRF)

### 7.1 Convenções

- Prefixo base: `/api/v1/`
- Formato JSON em todas as respostas
- Paginação padrão: `PageNumberPagination`, 20 itens por página
- Permissões via classes customizadas: `IsProinfra`, `IsEngenheiro`, `IsEmpresa`, `IsEngenheiroVinculado`, `IsEmpresaVinculada`

### 7.2 Endpoints por recurso

#### Autenticação
```
POST   /api/auth/login/                  → retorna access + refresh token
POST   /api/auth/token/refresh/          → renova access token
POST   /api/auth/logout/                 → invalida refresh token (blacklist)
GET    /api/auth/me/                     → dados do usuário logado
PATCH  /api/auth/me/                     → atualizar perfil (nome, email, senha, prefs notificação)
```

#### Usuários (somente PROINFRA)
```
GET/POST        /api/v1/engenheiros/
GET/PATCH/DEL   /api/v1/engenheiros/{id}/
GET/POST        /api/v1/empresas/
GET/PATCH/DEL   /api/v1/empresas/{id}/
POST            /api/v1/engenheiros/{id}/toggle-ativo/
POST            /api/v1/empresas/{id}/toggle-ativo/
```

#### Obras
```
GET/POST        /api/v1/obras/                          → PROINFRA cria; Eng/Emp filtrado pelo vínculo
GET/PATCH/DEL   /api/v1/obras/{id}/
POST            /api/v1/obras/{id}/vincular-engenheiro/ → PROINFRA
POST            /api/v1/obras/{id}/desvincular-engenheiro/
GET             /api/v1/obras/{id}/dashboard/           → KPIs da obra
GET             /api/v1/obras/dashboard-geral/          → Dashboard PROINFRA com todas as obras
```

#### Orçamento
```
GET             /api/v1/obras/{id}/orcamento/
POST            /api/v1/obras/{id}/orcamento/importar/  → upload .xlsx
PATCH           /api/v1/obras/{id}/orcamento/reajuste/  → define % e data base do reajuste
GET/PATCH/DEL   /api/v1/orcamentos/itens/{item_id}/
GET             /api/v1/obras/{id}/orcamento/resumo/    → itens com saldo restante por medições
```

#### Cronograma
```
GET             /api/v1/obras/{id}/cronograma/
POST            /api/v1/obras/{id}/cronograma/importar/ → upload .xlsx
GET/PATCH/DEL   /api/v1/cronogramas/itens/{item_id}/
```

#### Colaboradores
```
GET/POST        /api/v1/obras/{id}/colaboradores/       → empresa vinculada
GET/PATCH/DEL   /api/v1/colaboradores/{id}/
```

#### Diários
```
GET/POST        /api/v1/obras/{id}/diarios/
GET/PATCH/DEL   /api/v1/diarios/{id}/
POST            /api/v1/diarios/{id}/marcar-visto/      → Engenheiro
POST            /api/v1/diarios/{id}/comentar/          → Engenheiro
GET/POST        /api/v1/diarios/{id}/anexos/
DEL             /api/v1/diarios/anexos/{anexo_id}/
GET             /api/v1/obras/{id}/galeria/             → todas as fotos/vídeos públicos da obra
```

#### Medições
```
GET/POST        /api/v1/obras/{id}/medicoes/
GET/PATCH/DEL   /api/v1/medicoes/{id}/
POST            /api/v1/medicoes/{id}/submeter/         → empresa muda status rascunho→submetida
POST            /api/v1/medicoes/{id}/aprovar/          → engenheiro aprova
POST            /api/v1/medicoes/{id}/retornar/         → engenheiro retorna (justificativa obrigatória)
POST            /api/v1/medicoes/{id}/reabrir/          → engenheiro reabre aprovada
GET/POST        /api/v1/medicoes/{id}/documentos/
GET/DEL         /api/v1/medicoes/documentos/{doc_id}/
```

#### Vistorias
```
GET/POST        /api/v1/obras/{id}/vistorias/
GET/PATCH/DEL   /api/v1/vistorias/{id}/
GET/POST        /api/v1/vistorias/{id}/fotos/
```

#### Documentos da Obra
```
GET/POST        /api/v1/obras/{id}/documentos/
GET/DEL         /api/v1/obras/documentos/{doc_id}/
```

#### Notificações
```
GET             /api/v1/notificacoes/                   → lista (não lidas primeiro)
POST            /api/v1/notificacoes/{id}/marcar-lida/
POST            /api/v1/notificacoes/marcar-todas-lidas/
GET             /api/v1/notificacoes/contador/          → { nao_lidas: N }
```

#### Relatórios / PDF
```
GET   /api/v1/obras/{id}/relatorios/diario-obras/       → PDF completo diário de obras
GET   /api/v1/obras/{id}/relatorios/medicoes/           → PDF/Excel resumo de medições
GET   /api/v1/obras/{id}/relatorios/orcamento/          → PDF orçamento acumulado
GET   /api/v1/vistorias/{id}/relatorios/                → PDF vistoria individual
```

#### Painel Público (sem autenticação)
```
GET   /api/v1/publico/obras/                            → lista básica de obras ativas
GET   /api/v1/publico/obras/{id}/                       → detalhes da obra
GET   /api/v1/publico/obras/{id}/fotos/                 → fotos marcadas como públicas
```

---

## 8. Frontend (Vue 3 + Quasar)

### 8.1 Configuração PWA

O Quasar deve ser configurado com modo PWA habilitado:
- `manifest.json` com nome "Diário de Obras PROINFRA UFSM", cor tema `#21376b`
- `service-worker` com estratégia cache-first para assets e network-first para API
- Ícones gerados a partir do brasão da UFSM em múltiplos tamanhos

### 8.2 Layouts

#### `MainLayout.vue`
- **Header:** Brasão UFSM (32px height) + "Diário de Obras PROINFRA" + nome do usuário logado + ícone sino (notificações) + menu perfil
- **Sidebar esquerda (desktop):** navegação por seção; colapsa em mobile (drawer)
- **Área central:** `<router-view>`
- **Badge de notificações:** contador em tempo real (polling a cada 60s)

#### Sidebar por perfil

**PROINFRA:**
- Dashboard Geral
- Obras (lista + cadastro)
- Engenheiros
- Empresas
- Configurações

**Engenheiro:**
- Minhas Obras
- [por obra: Diários, Medições, Vistorias, Orçamento, Cronograma, Documentos, Galeria]

**Empresa:**
- Minhas Obras
- [por obra: Publicar Diário, Diários, Medições, Colaboradores, Documentos, Galeria]

### 8.3 Páginas principais

#### Dashboard Geral (PROINFRA)
- Cards de resumo: Total de obras ativas, obras paralisadas, obras concluídas
- Lista de obras com status visual
- Obras com medições pendentes de aprovação
- Obras com alerta de diário (N dias sem publicação)

#### Dashboard de Obra
- KPIs: % valor executado (soma medições aprovadas / valor total orçamento), nº de medições, nº de diários, dias de obra
- Gráfico de barras: valor executado por medição acumulado
- Gráfico de linha: cronograma previsto vs executado (percentual)
- Timeline: últimas publicações (diários + vistorias)

#### Lista de Diários
- Feed estilo blog/timeline, ordem cronológica inversa
- Badge "Visto" (verde) ou "Não visto" (cinza) + data/engenheiro
- Filtros: período, status visto
- Mobile: cards compactos com foto thumbnail

#### Publicar Diário (Empresa)
- Editor de texto para descrição
- Upload múltiplo de fotos/vídeos/áudios (drag-and-drop + câmera em mobile)
- Checkbox de colaboradores presentes no dia
- Pré-visualização de fotos com opção de marcar como privado

#### Lista de Medições
- Tabela com colunas: Nº, Data criação, Data aprovação, Valor, Status (badge colorido), Ações
- Expansão de linha para ver itens da medição
- Flag visual de "Retornada" (banner laranja no painel da empresa)

#### Criar/Editar Medição (Empresa)
- Tabela do orçamento com campo de quantidade editável por linha
- Cálculo em tempo real do valor unitário × quantidade = subtotal
- Totalizador de valor da medição no rodapé
- Visualização de saldo restante por item (quantidade contratada − já medido)
- Upload de documentos (NF, boleto)

#### Orçamento (visualização)
- Tabela hierárquica (itens pai expansíveis com subitens)
- Colunas: Código, Descrição, Unidade, Qtd Contratada, Valor Unitário, Valor Total, Total MO, Total MAT, BDI
- Colunas adicionais por medição: Qtd Med. 1, Qtd Med. 2, ..., Saldo Restante
- Linha de totais no rodapé

#### Vistoria (Engenheiro)
- Formulário com: descrição, seleção de clima (chips com múltipla seleção), upload de fotos
- Campos: data/hora automática, engenheiro autenticado

#### Perfil do Usuário
- Nome, e-mail, alteração de senha
- Painel de preferências de notificação (toggles por evento)

### 8.4 Responsividade

- **Mobile-first para:** Publicação de diários, vistorias, galeria de fotos
- **Desktop-first para:** Tabelas de orçamento, medições, dashboards com gráficos
- Quasar Flex Grid e breakpoints padrão (`xs`, `sm`, `md`, `lg`, `xl`)

---

## 9. Autenticação e Autorização

### 9.1 JWT com simplejwt

```python
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}
```

### 9.2 Backend de autenticação customizado

```python
# accounts/backends.py
class MultiLoginBackend:
    """
    Autentica por SIAPE (engenheiro), CNPJ (empresa) ou username (proinfra).
    O campo 'username' do payload de login é interpretado conforme o tipo de usuário.
    """
```

O frontend envia:
```json
{ "login": "12345678", "senha": "...", "tipo": "engenheiro" }
```
(O campo `tipo` é opcional; o backend pode inferir pelo formato do login)

### 9.3 Permissões DRF

```python
class IsProinfra(BasePermission):
    def has_permission(self, request, view):
        return request.user.tipo == 'proinfra'

class IsEngenheiroVinculado(BasePermission):
    def has_object_permission(self, request, view, obj):
        obra = obj if isinstance(obj, Obra) else obj.obra
        return request.user.engenheiro in obra.engenheiros.all()

class IsEmpresaVinculada(BasePermission):
    def has_object_permission(self, request, view, obj):
        obra = obj if isinstance(obj, Obra) else obj.obra
        return request.user.empresa == obra.empresa
```

---

## 10. Armazenamento de Arquivos (RustFS / S3)

### 10.1 Configuração

```python
DEFAULT_FILE_STORAGE = 'config.storage.PublicStorage'
AWS_S3_ENDPOINT_URL = env('S3_STORAGE_ENDPOINT')         # ex: http://rustfs:9000
AWS_ACCESS_KEY_ID = env('S3_STORAGE_ACCESS_KEY')
AWS_SECRET_ACCESS_KEY = env('S3_STORAGE_SECRET_KEY')
AWS_STORAGE_BUCKET_NAME = env('S3_STORAGE_BUCKET', default='ddo-ufsm')
AWS_S3_FILE_OVERWRITE = False
AWS_QUERYSTRING_AUTH = True                         # URLs assinadas com expiração
AWS_QUERYSTRING_EXPIRE = 3600                       # 1 hora
```

### 10.2 Estrutura de buckets/prefixos

```
ddo-ufsm/
├── diarios/{obra_id}/{diario_id}/    → fotos, vídeos, áudios de diários
├── vistorias/{obra_id}/{vistoria_id}/→ fotos de vistorias
├── medicoes/{obra_id}/{medicao_id}/  → documentos (NFs, boletos)
├── obras/{obra_id}/documentos/       → contratos, projetos
├── orcamentos/{obra_id}/             → arquivo Excel original importado
└── cronogramas/{obra_id}/            → arquivo Excel original importado
```

### 10.3 Limites de upload

Definir via `.env`:
- `MAX_UPLOAD_SIZE_MB` (padrão: 50MB)
- Tipos aceitos por contexto: fotos (jpg, jpeg, png, webp), vídeos (mp4, webm), áudios (mp3, m4a, ogg), documentos (pdf, xlsx, docx)

---

## 11. Notificações

### 11.1 In-app

- Modelo `Notificacao` armazenado no banco
- Frontend faz polling a cada 60 segundos em `/api/v1/notificacoes/contador/`
- Badge no sino do header atualizado dinamicamente
- Clique no sino abre dropdown com as últimas 10 notificações
- Página `/notificacoes/` com lista completa e paginação

### 11.2 E-mail (Celery task)

```python
@shared_task
def enviar_email_notificacao(usuario_id, assunto, template, contexto):
    """Envia e-mail via SMTP configurado no .env"""
    
@shared_task
def verificar_diarios_atrasados():
    """
    Roda diariamente (cron Celery beat).
    Para cada obra ativa, verifica se passou do limiar_alerta_dias sem diário.
    Cria Notificacao in-app e envia e-mail para a empresa vinculada.
    """
```

### 11.3 Eventos que geram notificação

| Evento | Destinatário | E-mail? |
|--------|-------------|---------|
| Medição retornada | Empresa | Sim (se `notif_medicao_retornada=True`) |
| Medição aprovada | Empresa | Sim (se `notif_medicao_aprovada=True`) |
| Nova vistoria publicada | Empresa vinculada | Sim (se `notif_nova_vistoria=True`) |
| Diário marcado como Visto | Empresa | Sim (se `notif_diario_visto=True`) |
| Diário comentado | Empresa | Sim (se `notif_diario_comentado=True`) |
| Alerta: X dias sem diário | Empresa | Sim (se `notif_alerta_diario=True`) |
| Nova medição publicada | Engenheiros vinculados | Sim (se `notif_nova_medicao=True`) |

### 11.4 Celery Beat (agendamento)

```python
CELERY_BEAT_SCHEDULE = {
    'verificar-diarios-atrasados': {
        'task': 'notificacoes.tasks.verificar_diarios_atrasados',
        'schedule': crontab(hour=8, minute=0),  # Todo dia às 08h
    },
}
```

---

## 12. Geração de PDFs

### 12.1 Biblioteca: WeasyPrint

Instalado no container Django. WeasyPrint renderiza HTML+CSS em PDF.

### 12.2 Templates de PDF

Localização: `backend/apps/relatorios/templates/relatorios/`

| Template | Descrição |
|----------|-----------|
| `diario_obras.html` | Diário completo com todos os lançamentos, fotos, comentários |
| `vistoria.html` | Relatório de vistoria individual com fotos e dados |
| `medicao_resumo.html` | Resumo de todas as medições da obra |
| `orcamento_acumulado.html` | Orçamento com colunas de cada medição e saldo |

### 12.3 Cabeçalho padrão de PDF

Todos os PDFs devem ter:
- Logo/brasão UFSM no cabeçalho
- Nome "PROINFRA — Diário de Obras"
- Dados da obra (nº contrato, objeto, empresa, endereço)
- Data de geração + usuário que gerou
- Rodapé com paginação

---

## 13. Importação de Excel

### 13.1 Formato do orçamento (`Orcamento_exemplo.xlsx`)

- Arquivo exportado do **OrcaFascio**
- Linhas 4 e 5: cabeçalho da tabela
- Hierarquia por código: itens `"1"`, `"2"` são pais; `"1.1"`, `"1.2"` são filhos
- Colunas esperadas (identificadas por cabeçalho, não por letra fixa):
  - `Código`, `Descrição`, `Un.`, `Qtd.`, `P. Unit.`, `Total`, `MO`, `MAT.`, `BDI`

### 13.2 Formato do cronograma (`Cronograma_exemplo.xlsx`)

- Arquivo exportado do **OrcaFascio**
- Estrutura similar: código, descrição, percentual e colunas mensais
- Colunas mensais identificadas por padrão de data no cabeçalho

### 13.3 Lógica de importação

```python
# orcamentos/importers.py
class OrcamentoImporter:
    """
    1. Ler o xlsx com openpyxl
    2. Detectar linha de cabeçalho (linhas 4-5)
    3. Mapear colunas pelo texto do cabeçalho (case-insensitive, strip)
    4. Iterar linhas de dados:
       - Identificar nível pelo código (com ou sem '.')
       - Criar ItemOrcamento, relacionando ao pai se subitem
    5. Retornar lista de erros/avisos para exibição ao usuário
    """
```

### 13.4 Endpoint de importação

- `POST /api/v1/obras/{id}/orcamento/importar/` → `multipart/form-data` com campo `arquivo`
- Resposta: `{ "itens_importados": N, "erros": [], "avisos": [] }`
- Se já existe orçamento: solicitar confirmação (query param `?substituir=true`)

---

## 14. Painel Público

### 14.1 Rota

- URL: `/obras` (sem login)
- Configurada como rota pública no Vue Router (sem guard de autenticação)

### 14.2 Dados exibidos

- Lista de obras: ID, nome (objeto contratado abreviado), endereço, status, % executado
- Detalhe da obra: nome completo, objeto, endereço, área, status, data início, previsão término
- Galeria de fotos: apenas fotos com `publico=True` de diários e vistorias
- **Não exibe:** valores financeiros, medições, colaboradores, engenheiros, empresas

---

## 15. Deploy e Infraestrutura Docker

### 15.1 Serviços no Docker Compose

```yaml
services:
  db:
    image: postgres:16-alpine
    volumes: [pgdata:/var/lib/postgresql/data]
    env_file: .env

  redis:
    image: redis:7-alpine

  rustfs:
    image: rustfs/rustfs:latest
    environment:
      RUSTFS_ACCESS_KEY: ${S3_STORAGE_ACCESS_KEY}
      RUSTFS_SECRET_KEY: ${S3_STORAGE_SECRET_KEY}
      RUSTFS_ADDRESS: ":9000"
      RUSTFS_CONSOLE_ADDRESS: ":9001"
    volumes: [s3_data:/data]
    ports: ["9101:9001"]   # Console RustFS

  backend:
    build: ./backend
    depends_on: [db, redis, rustfs]
    env_file: .env
    command: gunicorn config.wsgi:application --bind 0.0.0.0:8000

  celery:
    build: ./backend
    depends_on: [backend, redis]
    env_file: .env
    command: celery -A config worker --loglevel=info

  celery-beat:
    build: ./backend
    depends_on: [backend, redis]
    env_file: .env
    command: celery -A config beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler

  nginx:
    build: ./nginx
    ports: ["80:80", "443:443"]
    depends_on: [backend]
    env_file: .env
```

### 15.2 Configuração do Nginx

```nginx
server {
    listen 80;
    server_name ${HOST};

    # Vue estáticos (dist buildado na imagem)
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }

    # API Django
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # Django Admin
    location /django-admin/ {
        proxy_pass http://backend:8000;
    }

    # Static Django
    location /static/ {
        proxy_pass http://backend:8000;
    }

    client_max_body_size 100M;
}
```

### 15.3 Domínio e porta configuráveis

```env
HOST=obras.ufsm.br    # ou localhost
PORT=80               # ou 8080
```

O `nginx.conf` usa `envsubst` no entrypoint do container para substituir `${HOST}` e `${PORT}`.

### 15.4 Management commands de inicialização

```bash
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py collectstatic --noinput
docker compose exec backend python manage.py create_admin   # cria superuser proinfra
```

---

## 16. Configuração via `.env`

```dotenv
# === Django ===
SECRET_KEY=django-insecure-change-me-in-production
DEBUG=False
ALLOWED_HOSTS=obras.ufsm.br,localhost
HOST=obras.ufsm.br

# === Banco de Dados ===
DB_NAME=ddo_ufsm
DB_USER=ddo_user
DB_PASSWORD=strongpassword
DB_HOST=db
DB_PORT=5432

# === Redis ===
REDIS_URL=redis://redis:6379/0

# === S3 Local (RustFS) ===
S3_STORAGE_ENDPOINT=http://rustfs:9000
S3_STORAGE_ACCESS_KEY=s3localadmin
S3_STORAGE_SECRET_KEY=s3localadmin
S3_STORAGE_BUCKET=ddo-ufsm

# === E-mail ===
EMAIL_HOST=smtp.ufsm.br
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=ddo@ufsm.br
EMAIL_HOST_PASSWORD=emailpassword
DEFAULT_FROM_EMAIL=Diário de Obras PROINFRA <ddo@ufsm.br>

# === CORS ===
CORS_ALLOWED_ORIGINS=http://localhost:8080,https://obras.ufsm.br

# === JWT ===
ACCESS_TOKEN_LIFETIME_MINUTES=15
REFRESH_TOKEN_LIFETIME_DAYS=7

# === Admin inicial ===
ADMIN_USERNAME=proinfra
ADMIN_PASSWORD=changeme123
ADMIN_EMAIL=proinfra@ufsm.br

# === Upload ===
MAX_UPLOAD_SIZE_MB=50

# === Celery ===
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

---

## 17. Script de Verificação `check.sh`

```bash
#!/bin/bash
# check.sh — Verificação pré-deploy do Diário de Obras PROINFRA UFSM
set -e

GREEN="\033[0;32m"; RED="\033[0;31m"; YELLOW="\033[0;33m"; BOLD="\033[1m"; RESET="\033[0m"
ERRORS=0
ok()   { echo -e "${GREEN}[OK]${RESET} $1"; }
warn() { echo -e "${YELLOW}[WARN]${RESET} $1"; }
fail() { echo -e "${RED}[FAIL]${RESET} $1"; ERRORS=$((ERRORS+1)); }

echo -e "${BOLD}=== Verificação pré-deploy DDO-UFSM ===${RESET}"

# 1. .env existe?
[ -f .env ] && ok ".env encontrado" || fail ".env não encontrado (copie .env.example)"

# 2. Sintaxe Python
echo "Verificando sintaxe Python..."
find backend -name "*.py" -exec python3 -m py_compile {} \; && ok "Sintaxe Python OK" || fail "Erro de sintaxe Python"

# 3. Migrations
docker compose run --rm backend python manage.py migrate --check && ok "Migrations aplicadas" || warn "Migrations pendentes"
docker compose run --rm backend python manage.py makemigrations --check --dry-run && ok "Sem migrations pendentes de criação" || warn "Há models sem migration"

# 4. requirements.txt
[ -f backend/requirements.txt ] && ok "requirements.txt OK" || fail "requirements.txt ausente"

# 5. Variáveis obrigatórias
source .env 2>/dev/null || true
for var in SECRET_KEY DB_NAME DB_USER DB_PASSWORD S3_STORAGE_ENDPOINT S3_STORAGE_ACCESS_KEY S3_STORAGE_SECRET_KEY; do
  [ -n "${!var}" ] && ok "$var definida" || fail "$var ausente no .env"
done

# 6. nginx.conf
docker compose run --rm nginx nginx -t && ok "nginx.conf válido" || warn "Verifique nginx.conf"

# 7. package.json
[ -f frontend/package.json ] && ok "frontend/package.json OK" || fail "frontend/package.json ausente"

# 8. Dockerfiles
for f in backend/Dockerfile frontend/Dockerfile nginx/Dockerfile; do
  [ -f "$f" ] && ok "$f OK" || fail "$f ausente"
done

# 9. docker-compose válido
docker compose config > /dev/null 2>&1 && ok "docker-compose.yml válido" || fail "docker-compose.yml inválido"

echo ""
if [ $ERRORS -eq 0 ]; then
  echo -e "${GREEN}${BOLD}✓ Todas as verificações passaram. Pronto para deploy!${RESET}"
  exit 0
else
  echo -e "${RED}${BOLD}✗ $ERRORS erro(s). Corrija antes de fazer deploy.${RESET}"
  exit 1
fi
```

---

## 18. Auditoria e Logs

### 18.1 django-auditlog

```python
from auditlog.registry import auditlog

auditlog.register(Medicao)
auditlog.register(Diario)
auditlog.register(Obra)
auditlog.register(Engenheiro)
auditlog.register(Empresa)
```

### 18.2 Eventos auditados

| Modelo | Ações registradas |
|--------|-------------------|
| `Medicao` | Criação, edição, submissão, aprovação, retorno, reabertura |
| `Diario` | Criação, marcação como visto, comentários |
| `Obra` | Criação, edição de status, vinculação de usuários |
| `Engenheiro` / `Empresa` | Criação, ativação/desativação |

---

## 19. Reajuste de Orçamento

### 19.1 Modelo

O `Orcamento` possui:
- `reajuste_percentual`: fator de reajuste (ex: `0.05` = 5%)
- `reajuste_data_base`: data a partir da qual o reajuste se aplica

### 19.2 Lógica de cálculo

```python
def valor_unitario_reajustado(item, data_referencia=None):
    orcamento = item.orcamento
    if orcamento.reajuste_data_base and (data_referencia or date.today()) >= orcamento.reajuste_data_base:
        fator = 1 + orcamento.reajuste_percentual
    else:
        fator = 1
    return item.valor_unitario * fator
```

O valor base (`valor_unitario`) **nunca é modificado** no banco — o reajuste é sempre calculado dinamicamente.

### 19.3 Exibição

- Na tabela de orçamento: mostrar o valor reajustado com tooltip "Reajuste de X% aplicado desde DD/MM/AAAA"
- Nas medições: usar o valor reajustado vigente na data de criação da medição
- Nos PDFs: incluir nota de rodapé com o reajuste aplicado

---

## Ordem de Implementação Sugerida

| Fase | Módulo | Descrição |
|------|--------|-----------|
| 1 | Infraestrutura | Docker, Nginx, PostgreSQL, Redis, RustFS |
| 2 | Autenticação | Modelos de usuário, JWT, MultiLoginBackend |
| 3 | PROINFRA Admin | CRUD Engenheiros, Empresas, Obras |
| 4 | Orçamento | Importação Excel + visualização hierárquica |
| 5 | Diários | Publicação, anexos S3, marcação pelo engenheiro |
| 6 | Medições | Criação, fluxo aprovação/retorno |
| 7 | Vistorias + Documentos | Upload fotos vistorias, documentos da obra |
| 8 | Notificações | In-app (polling), e-mail (Celery), alerta diário |
| 9 | Dashboards | KPIs, gráficos Chart.js, timeline |
| 10 | PDFs | WeasyPrint: diário, medições, orçamento, vistoria |
| 11 | Painel Público | Rota pública, galeria, transparência |
| 12 | Cronograma | Importação + visualização gantt/timeline |
| 13 | Polimento | PWA, auditoria, reajuste orçamento, check.sh |
