<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Configurações do Sistema</h1>
        <div class="text-caption text-grey-7">
          Identidade institucional, notificações por e-mail, limiares de alerta e parâmetros gerais (Exclusivo {{ identidadeStore.orgao_sigla || 'Administração' }})
        </div>
      </div>
      <q-btn
        color="primary"
        icon="save"
        label="Salvar Alterações"
        unelevated
        no-caps
        :loading="salvando"
        @click="salvarConfiguracoes"
      />
    </div>

    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
      <div class="text-grey-7 q-mt-sm">Carregando configurações...</div>
    </div>

    <div v-else class="row q-col-gutter-lg">
      <!-- Coluna Esquerda: Identidade Visual, Notificações e Limiares -->
      <div class="col-12 col-md-7">
        <!-- Identidade Visual da Instituição -->
        <q-card class="card-rounded shadow-1 q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="account_balance" size="22px" />
              <span>Identidade Visual e Institucional</span>
            </div>
            <div class="text-caption text-grey-6">
              Personalize nome, sigla, cor primária e logo exibidos no sistema, portal público, e-mails e relatórios PDF
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-md">
            <!-- Logo da Instituição -->
            <div class="row items-center q-col-gutter-md bg-grey-1 q-pa-md card-rounded">
              <div class="col-auto">
                <div
                  class="bg-white flex flex-center card-rounded"
                  style="width: 92px; height: 92px; border: 1px solid #d0d7de; padding: 6px;"
                >
                  <img
                    v-if="logoPreviewAtual"
                    :src="logoPreviewAtual"
                    alt="Logo da Instituição"
                    style="max-width: 100%; max-height: 100%; object-fit: contain;"
                  />
                  <q-icon v-else name="account_balance" size="42px" color="grey-5" />
                </div>
              </div>
              <div class="col">
                <q-file
                  v-model="logoArquivo"
                  outlined
                  dense
                  accept=".png,.jpg,.jpeg,.webp,.gif,.svg,image/*"
                  label="Logo / Brasão da Instituição (PNG, JPG, SVG)"
                  hint="Exibida no cabeçalho, tela de login, portal público e cabeçalho dos relatórios PDF"
                  @update:model-value="onSelecionarLogo"
                >
                  <template v-slot:prepend><q-icon name="image" /></template>
                </q-file>
                <div class="q-mt-xs" v-if="logoPreviewAtual">
                  <q-btn
                    flat
                    dense
                    size="sm"
                    color="negative"
                    icon="delete"
                    label="Remover logo atual"
                    no-caps
                    @click="removerLogoAtual"
                  />
                </div>
              </div>
            </div>

            <div class="row q-col-gutter-md">
              <div class="col-12 col-sm-8">
                <q-input
                  v-model="form.instituicao_nome"
                  outlined
                  dense
                  label="Nome da Instituição"
                  placeholder="Ex: Universidade Federal de Santa Maria"
                >
                  <template v-slot:prepend><q-icon name="school" /></template>
                </q-input>
              </div>
              <div class="col-12 col-sm-4">
                <q-input
                  v-model="form.instituicao_sigla"
                  outlined
                  dense
                  label="Sigla da Instituição"
                  placeholder="Ex: UFSM"
                />
              </div>
            </div>

            <div class="row q-col-gutter-md">
              <div class="col-12 col-sm-8">
                <q-input
                  v-model="form.orgao_nome"
                  outlined
                  dense
                  label="Nome do Órgão / Pró-Reitoria"
                  placeholder="Ex: Pró-Reitoria de Infraestrutura"
                >
                  <template v-slot:prepend><q-icon name="domain" /></template>
                </q-input>
              </div>
              <div class="col-12 col-sm-4">
                <q-input
                  v-model="form.orgao_sigla"
                  outlined
                  dense
                  label="Sigla do Órgão"
                  placeholder="Ex: PROINFRA"
                />
              </div>
            </div>

            <div class="row q-col-gutter-md">
              <div class="col-12 col-sm-6">
                <q-input
                  v-model="form.setor_nome"
                  outlined
                  dense
                  label="Setor / Coordenação (opcional)"
                  placeholder="Ex: Coordenação de Obras"
                  hint="Usado em assinaturas de e-mails automáticos"
                />
              </div>
              <div class="col-12 col-sm-6">
                <q-input
                  v-model="form.campus_padrao"
                  outlined
                  dense
                  label="Localização / Campus Padrão (opcional)"
                  placeholder="Ex: Campus Sede"
                  hint="Fallback quando uma obra não tiver endereço"
                />
              </div>
            </div>

            <div class="row items-center q-col-gutter-md">
              <div class="col-12 col-sm-6">
                <q-input
                  v-model="form.cor_primaria"
                  outlined
                  dense
                  label="Cor Primária do Tema (Hex)"
                  placeholder="#21376b"
                  hint="Aplicada na barra superior, botões, e-mails e PDFs"
                >
                  <template v-slot:prepend>
                    <div
                      class="rounded-borders cursor-pointer"
                      :style="{
                        width: '22px',
                        height: '22px',
                        backgroundColor: form.cor_primaria || '#21376b',
                        border: '1px solid #ccc'
                      }"
                    >
                      <q-popup-proxy cover transition-show="scale" transition-hide="scale">
                        <q-color v-model="form.cor_primaria" no-header-tabs default-view="palette" />
                      </q-popup-proxy>
                    </div>
                  </template>
                  <template v-slot:append>
                    <q-icon name="colorize" class="cursor-pointer">
                      <q-popup-proxy cover transition-show="scale" transition-hide="scale">
                        <q-color v-model="form.cor_primaria" />
                      </q-popup-proxy>
                    </q-icon>
                  </template>
                </q-input>
              </div>
            </div>
          </q-card-section>
        </q-card>

        <q-card class="card-rounded shadow-1 q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="mail" size="22px" />
              <span>Disparos de E-mail Institucional</span>
            </div>
            <div class="text-caption text-grey-6">
              Controle global do envio de e-mails para empresas, fiscais e administradores
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-md">
            <q-item tag="label" v-ripple class="card-rounded bg-grey-1 q-pa-md">
              <q-item-section>
                <q-item-label class="text-weight-bold">Envio Global de E-mails Ativo</q-item-label>
                <q-item-label caption>
                  Quando desativado, nenhum e-mail será despachado pelo sistema (as notificações continuam in-app).
                </q-item-label>
              </q-item-section>
              <q-item-section side>
                <q-toggle v-model="form.email_notificacoes_ativas" color="positive" size="lg" />
              </q-item-section>
            </q-item>

            <q-item tag="label" v-ripple class="card-rounded bg-grey-1 q-pa-md">
              <q-item-section>
                <q-item-label class="text-weight-bold">E-mail de Boas-vindas para Empresas</q-item-label>
                <q-item-label caption>
                  Dispara automaticamente e-mail com identificador (CNPJ) e senha inicial ao cadastrar uma empresa.
                </q-item-label>
              </q-item-section>
              <q-item-section side>
                <q-toggle
                  v-model="form.email_cadastro_empresa_ativo"
                  :disable="!form.email_notificacoes_ativas"
                  color="primary"
                />
              </q-item-section>
            </q-item>

            <q-item tag="label" v-ripple class="card-rounded bg-grey-1 q-pa-md">
              <q-item-section>
                <q-item-label class="text-weight-bold">Alerta Periódico de Diários Atrasados</q-item-label>
                <q-item-label caption>
                  Envia lembrete semanal e quando atingido o limiar de dias sem registro de diário.
                </q-item-label>
              </q-item-section>
              <q-item-section side>
                <q-toggle
                  v-model="form.email_alerta_diarios_ativo"
                  :disable="!form.email_notificacoes_ativas"
                  color="warning"
                />
              </q-item-section>
            </q-item>
          </q-card-section>
        </q-card>

        <!-- Limiares de Alerta -->
        <q-card class="card-rounded shadow-1 q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="notifications_active" size="22px" />
              <span>Limiares e Remetente</span>
            </div>
            <div class="text-caption text-grey-6">
              Padrões adotados ao cadastrar novas obras e dados do cabeçalho de e-mail
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-md">
            <q-input
              v-model.number="form.limiar_alerta_padrao_dias"
              type="number"
              min="1"
              max="90"
              outlined
              dense
              label="Limiar Padrão sem Diário (dias)"
              hint="Dias corridos sem publicação de diário para iniciar alertas periódicos"
            >
              <template v-slot:prepend><q-icon name="schedule" /></template>
            </q-input>

            <q-input
              v-model="form.copa_email_remetente"
              type="email"
              outlined
              dense
              label="E-mail Remetente Institucional"
              hint="Endereço institucional que assina as mensagens enviadas (opcional)"
            >
              <template v-slot:prepend><q-icon name="alternate_email" /></template>
            </q-input>
          </q-card-section>
        </q-card>

        <!-- Respostas Rápidas para Comentários de Diários -->
        <q-card class="card-rounded shadow-1">
          <q-card-section class="row items-center justify-between">
            <div>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="quickreply" size="22px" />
                <span>Respostas Rápidas nos Comentários de Diários</span>
              </div>
              <div class="text-caption text-grey-6">
                Botões pré-configurados exibidos aos fiscais para preenchimento rápido nos comentários de visto (estilo PEN)
              </div>
            </div>
            <q-btn
              flat
              dense
              size="sm"
              color="secondary"
              icon="restart_alt"
              label="Restaurar Padrão"
              no-caps
              @click="restaurarRespostasPadrao"
            />
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-md">
            <div class="row q-col-gutter-sm items-start">
              <div class="col">
                <q-input
                  v-model="novaRespostaRapida"
                  outlined
                  dense
                  maxlength="300"
                  label="Novo botão de resposta rápida"
                  placeholder="Ex: De Acordo, Ciente, Verificar pendência..."
                  @keyup.enter.prevent="adicionarRespostaRapida"
                >
                  <template v-slot:prepend><q-icon name="add_comment" /></template>
                </q-input>
              </div>
              <div class="col-auto">
                <q-btn
                  color="secondary"
                  icon="add"
                  label="Adicionar"
                  unelevated
                  no-caps
                  :disable="!novaRespostaRapida.trim()"
                  @click="adicionarRespostaRapida"
                />
              </div>
            </div>

            <q-list v-if="form.respostas_rapidas_diario.length > 0" bordered separator class="card-rounded">
              <q-item
                v-for="(texto, idx) in form.respostas_rapidas_diario"
                :key="`${texto}_${idx}`"
                dense
              >
                <q-item-section avatar>
                  <q-icon name="smart_button" color="primary" size="20px" />
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-medium text-dark">{{ texto }}</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <div class="row items-center q-gutter-xs">
                    <q-btn
                      flat
                      round
                      dense
                      size="sm"
                      icon="arrow_upward"
                      color="grey-7"
                      :disable="idx === 0"
                      @click="moverRespostaRapida(idx, -1)"
                    >
                      <q-tooltip>Mover para cima</q-tooltip>
                    </q-btn>
                    <q-btn
                      flat
                      round
                      dense
                      size="sm"
                      icon="arrow_downward"
                      color="grey-7"
                      :disable="idx === form.respostas_rapidas_diario.length - 1"
                      @click="moverRespostaRapida(idx, 1)"
                    >
                      <q-tooltip>Mover para baixo</q-tooltip>
                    </q-btn>
                    <q-btn
                      flat
                      round
                      dense
                      size="sm"
                      icon="delete"
                      color="negative"
                      @click="removerRespostaRapida(idx)"
                    >
                      <q-tooltip>Remover botão</q-tooltip>
                    </q-btn>
                  </div>
                </q-item-section>
              </q-item>
            </q-list>

            <div v-else class="text-caption text-grey-6 bg-grey-1 q-pa-sm card-rounded text-center">
              Nenhum botão configurado. Adicione textos acima ou clique em "Restaurar Padrão" para manter "De Acordo".
            </div>

            <!-- Pré-visualização -->
            <div v-if="form.respostas_rapidas_diario.length > 0" class="bg-grey-1 q-pa-sm card-rounded" style="border: 1px dashed #cfd8dc;">
              <div class="text-caption text-grey-7 q-mb-xs">Pré-visualização na barra de comentários do diário:</div>
              <div class="row items-center justify-between q-gutter-sm">
                <div class="row items-center q-gutter-xs col">
                  <q-btn
                    v-for="(texto, idx) in form.respostas_rapidas_diario"
                    :key="`prev_${idx}`"
                    outline
                    dense
                    no-caps
                    color="primary"
                    :label="texto"
                    class="q-px-sm"
                  />
                </div>
                <div class="col-auto">
                  <q-btn color="primary" label="Enviar Comentário" icon="send" unelevated dense no-caps class="q-px-md" disable />
                </div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Coluna Direita: Guia Técnico de Configuração SMTP no .env -->
      <div class="col-12 col-md-5 q-gutter-y-lg">
        <!-- Testar Envio SMTP -->
        <q-card class="card-rounded shadow-1">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="send" size="22px" />
              <span>Testar Disparo de E-mail</span>
            </div>
            <div class="text-caption text-grey-6">
              Envie um e-mail de teste para validar a configuração SMTP e o worker Celery.
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-sm">
            <q-banner
              v-if="diagnosticoSmtp.loaded && !diagnosticoSmtp.smtp_senha_configurada"
              class="bg-warning text-dark card-rounded"
              dense
            >
              <template v-slot:avatar><q-icon name="warning" color="dark" /></template>
              <div class="text-caption">
                <strong>EMAIL_HOST_PASSWORD</strong> não está configurada no <code>.env</code>. Backend atual: <code>{{ diagnosticoSmtp.email_backend }}</code>.
              </div>
            </q-banner>

            <q-input
              v-model="emailTeste"
              type="email"
              outlined
              dense
              label="E-mail de destino para teste *"
              placeholder="seuemail@instituicao.gov.br"
            >
              <template v-slot:prepend><q-icon name="mail" /></template>
            </q-input>

            <div class="row justify-end">
              <q-btn
                color="secondary"
                icon="send"
                label="Enviar E-mail de Teste"
                unelevated
                no-caps
                :loading="testandoEmail"
                :disable="!emailTeste"
                @click="enviarEmailTeste"
              />
            </div>

            <div v-if="resultadoTesteEmail" class="q-mt-sm">
              <q-banner
                :class="resultadoTesteEmail.ok ? 'bg-positive text-white' : 'bg-negative text-white'"
                class="card-rounded"
                dense
              >
                <div class="text-caption">{{ resultadoTesteEmail.mensagem }}</div>
                <div v-if="resultadoTesteEmail.celery_ativo !== undefined" class="text-caption q-mt-xs">
                  Worker Celery: <strong>{{ resultadoTesteEmail.celery_ativo ? 'Ativo' : 'Inativo / Sem resposta' }}</strong>
                </div>
              </q-banner>
            </div>
          </q-card-section>
        </q-card>

        <q-card class="card-rounded shadow-1 bg-blue-1 text-primary">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold row items-center q-gutter-sm">
              <q-icon name="info" size="24px" />
              <span>Instruções do Servidor SMTP</span>
            </div>
          </q-card-section>
          <q-card-section class="q-pt-none text-body2" style="color: #1a2c56; line-height: 1.6;">
            <p>
              Para ativar disparos reais de e-mail, configure as credenciais SMTP da sua instituição (ex.: <strong>Google Workspace / Gmail</strong>, Microsoft 365 ou servidor SMTP próprio) no arquivo <strong><code>.env</code></strong>:
            </p>
            <div class="bg-white q-pa-sm card-rounded text-caption text-dark" style="font-family: monospace; border: 1px solid #c5d5ea;">
              EMAIL_HOST=smtp.gmail.com<br>
              EMAIL_PORT=587<br>
              EMAIL_USE_TLS=True<br>
              EMAIL_HOST_USER=obras@instituicao.gov.br<br>
              EMAIL_HOST_PASSWORD=sua_senha_de_app<br>
              DEFAULT_FROM_EMAIL=Diário de Obras &lt;obras@instituicao.gov.br&gt;
            </div>
            <p class="q-mt-md text-caption">
              <strong>Google Workspace / Gmail:</strong> com a verificação em duas etapas ativada na conta institucional, acesse <a href="https://myaccount.google.com/apppasswords" target="_blank" class="text-primary text-weight-bold">myaccount.google.com/apppasswords</a>, gere uma Senha de App e preencha <code>EMAIL_HOST_PASSWORD</code> no <code>.env</code>. Sem senha configurada, o sistema opera normalmente apenas com notificações in-app.
            </p>
          </q-card-section>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useQuasar } from 'quasar'
import apiService from 'src/services/api'
import { useIdentidadeStore } from 'src/stores/identidade'

const $q = useQuasar()
const identidadeStore = useIdentidadeStore()
const loading = ref(false)
const salvando = ref(false)
const emailTeste = ref('')
const testandoEmail = ref(false)
const resultadoTesteEmail = ref(null)
const novaRespostaRapida = ref('')
const logoArquivo = ref(null)
const logoPreviewUrl = ref('')
const logoUrlAtual = ref('')
const removerLogoFlag = ref(false)

const diagnosticoSmtp = reactive({
  loaded: false,
  email_backend: '',
  smtp_senha_configurada: false,
})

const form = reactive({
  instituicao_nome: '',
  instituicao_sigla: '',
  orgao_nome: '',
  orgao_sigla: 'PROINFRA',
  setor_nome: '',
  campus_padrao: '',
  cor_primaria: '#21376b',
  email_notificacoes_ativas: true,
  email_cadastro_empresa_ativo: true,
  email_alerta_diarios_ativo: true,
  limiar_alerta_padrao_dias: 5,
  copa_email_remetente: '',
  respostas_rapidas_diario: ['De Acordo'],
})

const logoPreviewAtual = computed(() => {
  if (removerLogoFlag.value) return ''
  if (logoPreviewUrl.value) return logoPreviewUrl.value
  return logoUrlAtual.value || ''
})

function onSelecionarLogo(file) {
  if (logoPreviewUrl.value) {
    URL.revokeObjectURL(logoPreviewUrl.value)
    logoPreviewUrl.value = ''
  }
  if (file) {
    removerLogoFlag.value = false
    logoPreviewUrl.value = URL.createObjectURL(file)
  }
}

function removerLogoAtual() {
  logoArquivo.value = null
  if (logoPreviewUrl.value) {
    URL.revokeObjectURL(logoPreviewUrl.value)
    logoPreviewUrl.value = ''
  }
  logoUrlAtual.value = ''
  removerLogoFlag.value = true
}

function adicionarRespostaRapida() {
  const texto = novaRespostaRapida.value.trim()
  if (!texto) return
  if (form.respostas_rapidas_diario.length >= 20) {
    $q.notify({ type: 'warning', message: 'Limite máximo de 20 botões de resposta rápida atingido.' })
    return
  }
  if (form.respostas_rapidas_diario.some(item => item.toLowerCase() === texto.toLowerCase())) {
    $q.notify({ type: 'info', message: 'Esta resposta rápida já está cadastrada.' })
    return
  }
  form.respostas_rapidas_diario.push(texto)
  novaRespostaRapida.value = ''
}

function removerRespostaRapida(idx) {
  form.respostas_rapidas_diario.splice(idx, 1)
}

function moverRespostaRapida(idx, delta) {
  const novoIdx = idx + delta
  if (novoIdx < 0 || novoIdx >= form.respostas_rapidas_diario.length) return
  const lista = [...form.respostas_rapidas_diario]
  const [item] = lista.splice(idx, 1)
  lista.splice(novoIdx, 0, item)
  form.respostas_rapidas_diario = lista
}

function restaurarRespostasPadrao() {
  form.respostas_rapidas_diario = ['De Acordo']
}

async function carregarConfiguracoes() {
  loading.value = true
  try {
    const res = await apiService.getConfiguracoes()
    Object.assign(form, res.data)
    form.respostas_rapidas_diario = Array.isArray(res.data.respostas_rapidas_diario)
      ? [...res.data.respostas_rapidas_diario]
      : ['De Acordo']
    logoUrlAtual.value = res.data.logo_url || ''
    removerLogoFlag.value = false
    diagnosticoSmtp.email_backend = res.data.email_backend || ''
    diagnosticoSmtp.smtp_senha_configurada = !!res.data.smtp_senha_configurada
    diagnosticoSmtp.loaded = true
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar configurações do sistema.' })
  } finally {
    loading.value = false
  }
}

async function enviarEmailTeste() {
  if (!emailTeste.value) return
  testandoEmail.value = true
  resultadoTesteEmail.value = null
  try {
    const res = await apiService.testarEmailConfiguracoes(emailTeste.value)
    resultadoTesteEmail.value = {
      ok: true,
      mensagem: res.data.mensagem,
      celery_ativo: res.data.celery_ativo,
    }
    $q.notify({ type: 'positive', message: 'Teste de e-mail executado!' })
  } catch (e) {
    resultadoTesteEmail.value = {
      ok: false,
      mensagem: e.response?.data?.detail || 'Falha ao enviar e-mail de teste.',
      celery_ativo: e.response?.data?.celery_ativo,
    }
    $q.notify({ type: 'negative', message: resultadoTesteEmail.value.mensagem })
  } finally {
    testandoEmail.value = false
  }
}

async function salvarConfiguracoes() {
  salvando.value = true
  try {
    let payload
    if (logoArquivo.value || removerLogoFlag.value) {
      payload = new FormData()
      payload.append('instituicao_nome', form.instituicao_nome || '')
      payload.append('instituicao_sigla', form.instituicao_sigla || '')
      payload.append('orgao_nome', form.orgao_nome || '')
      payload.append('orgao_sigla', form.orgao_sigla || '')
      payload.append('setor_nome', form.setor_nome || '')
      payload.append('campus_padrao', form.campus_padrao || '')
      payload.append('cor_primaria', form.cor_primaria || '#21376b')
      payload.append('email_notificacoes_ativas', String(!!form.email_notificacoes_ativas))
      payload.append('email_cadastro_empresa_ativo', String(!!form.email_cadastro_empresa_ativo))
      payload.append('email_alerta_diarios_ativo', String(!!form.email_alerta_diarios_ativo))
      payload.append('limiar_alerta_padrao_dias', String(form.limiar_alerta_padrao_dias || 5))
      payload.append('copa_email_remetente', form.copa_email_remetente || '')
      payload.append('respostas_rapidas_diario', JSON.stringify(form.respostas_rapidas_diario))
      if (removerLogoFlag.value) {
        payload.append('remover_logo', 'true')
      } else if (logoArquivo.value) {
        payload.append('logo', logoArquivo.value)
      }
    } else {
      payload = {
        instituicao_nome: form.instituicao_nome,
        instituicao_sigla: form.instituicao_sigla,
        orgao_nome: form.orgao_nome,
        orgao_sigla: form.orgao_sigla,
        setor_nome: form.setor_nome,
        campus_padrao: form.campus_padrao,
        cor_primaria: form.cor_primaria,
        email_notificacoes_ativas: form.email_notificacoes_ativas,
        email_cadastro_empresa_ativo: form.email_cadastro_empresa_ativo,
        email_alerta_diarios_ativo: form.email_alerta_diarios_ativo,
        limiar_alerta_padrao_dias: form.limiar_alerta_padrao_dias,
        copa_email_remetente: form.copa_email_remetente,
        respostas_rapidas_diario: form.respostas_rapidas_diario,
      }
    }

    const res = await apiService.updateConfiguracoes(payload)
    Object.assign(form, res.data)
    form.respostas_rapidas_diario = Array.isArray(res.data.respostas_rapidas_diario)
      ? [...res.data.respostas_rapidas_diario]
      : ['De Acordo']
    logoUrlAtual.value = res.data.logo_url || ''
    logoArquivo.value = null
    removerLogoFlag.value = false
    if (logoPreviewUrl.value) {
      URL.revokeObjectURL(logoPreviewUrl.value)
      logoPreviewUrl.value = ''
    }
    identidadeStore.atualizarDados(res.data)
    $q.notify({ type: 'positive', message: 'Configurações atualizadas com sucesso!' })
  } catch (e) {
    const errData = e.response?.data
    const msg =
      errData?.cor_primaria?.[0] ||
      errData?.logo?.[0] ||
      errData?.copa_email_remetente?.[0] ||
      errData?.detail ||
      'Erro ao salvar configurações.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    salvando.value = false
  }
}

onMounted(() => {
  carregarConfiguracoes()
})
</script>
