<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Configurações do Sistema</h1>
        <div class="text-caption text-grey-7">
          Gestão de notificações por e-mail, limiares de alerta e parâmetros gerais (Exclusivo PROINFRA)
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
      <!-- Coluna Esquerda: Notificações e Limiares -->
      <div class="col-12 col-md-7">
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
              label="E-mail Remetente (COPA / PROINFRA)"
              hint="Endereço institucional que assina as mensagens enviadas"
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
              placeholder="seuemail@ufsm.br"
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
              <span>Instruções do Servidor SMTP UFSM</span>
            </div>
          </q-card-section>
          <q-card-section class="q-pt-none text-body2" style="color: #1a2c56; line-height: 1.6;">
            <p>
              O e-mail institucional da UFSM (ex: <code>copaproinfra@ufsm.br</code>) opera sob o <strong>Google Workspace (Gmail)</strong>. O envio SMTP utiliza autenticação via <strong>Senha de App</strong> no arquivo <strong><code>.env</code></strong>:
            </p>
            <div class="bg-white q-pa-sm card-rounded text-caption text-dark" style="font-family: monospace; border: 1px solid #c5d5ea;">
              EMAIL_HOST=smtp.gmail.com<br>
              EMAIL_PORT=587<br>
              EMAIL_USE_TLS=True<br>
              EMAIL_HOST_USER=copaproinfra@ufsm.br<br>
              EMAIL_HOST_PASSWORD=sua_senha_de_app_google<br>
              DEFAULT_FROM_EMAIL=COPA PROINFRA &lt;copaproinfra@ufsm.br&gt;
            </div>
            <p class="q-mt-md text-caption">
              <strong>Como gerar a Senha de App:</strong> Com a verificação em duas etapas ativada na Conta Google institucional, acesse <a href="https://myaccount.google.com/apppasswords" target="_blank" class="text-primary text-weight-bold">myaccount.google.com/apppasswords</a>, crie uma senha para o aplicativo "DDO PROINFRA" e cole o código de 16 letras no campo <code>EMAIL_HOST_PASSWORD</code> do <code>.env</code>.
            </p>
          </q-card-section>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useQuasar } from 'quasar'
import apiService from 'src/services/api'

const $q = useQuasar()
const loading = ref(false)
const salvando = ref(false)
const emailTeste = ref('')
const testandoEmail = ref(false)
const resultadoTesteEmail = ref(null)
const novaRespostaRapida = ref('')
const diagnosticoSmtp = reactive({
  loaded: false,
  email_backend: '',
  smtp_senha_configurada: false,
})

const form = reactive({
  email_notificacoes_ativas: true,
  email_cadastro_empresa_ativo: true,
  email_alerta_diarios_ativo: true,
  limiar_alerta_padrao_dias: 5,
  copa_email_remetente: 'copaproinfra@ufsm.br',
  respostas_rapidas_diario: ['De Acordo'],
})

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
    const res = await apiService.updateConfiguracoes({
      email_notificacoes_ativas: form.email_notificacoes_ativas,
      email_cadastro_empresa_ativo: form.email_cadastro_empresa_ativo,
      email_alerta_diarios_ativo: form.email_alerta_diarios_ativo,
      limiar_alerta_padrao_dias: form.limiar_alerta_padrao_dias,
      copa_email_remetente: form.copa_email_remetente,
      respostas_rapidas_diario: form.respostas_rapidas_diario,
    })
    Object.assign(form, res.data)
    form.respostas_rapidas_diario = Array.isArray(res.data.respostas_rapidas_diario)
      ? [...res.data.respostas_rapidas_diario]
      : ['De Acordo']
    $q.notify({ type: 'positive', message: 'Configurações atualizadas com sucesso!' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao salvar configurações.' })
  } finally {
    salvando.value = false
  }
}

onMounted(() => {
  carregarConfiguracoes()
})
</script>
