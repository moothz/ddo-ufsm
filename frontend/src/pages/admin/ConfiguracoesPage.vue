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
        <q-card class="card-rounded shadow-1">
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
})

async function carregarConfiguracoes() {
  loading.value = true
  try {
    const res = await apiService.getConfiguracoes()
    Object.assign(form, res.data)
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
    const res = await apiService.updateConfiguracoes(form)
    Object.assign(form, res.data)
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
