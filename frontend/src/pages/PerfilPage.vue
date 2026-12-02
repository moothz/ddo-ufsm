<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row items-center justify-between q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Meu Perfil</h1>
        <div class="text-caption text-grey-7">Gerencie seus dados pessoais, credenciais e notificações</div>
      </div>
      <q-chip :color="tipoColor" text-color="white" icon="verified_user" class="text-weight-bold">
        {{ tipoLabel }}
      </q-chip>
    </div>

    <div class="row q-col-gutter-lg">
      <!-- Coluna Esquerda: Dados Pessoais e Senha -->
      <div class="col-12 col-md-6">
        <q-card class="shadow-1 card-rounded q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="person" size="22px" />
              <span>Dados Cadastrais</span>
            </div>
            <div class="text-caption text-grey-6">Informações da sua conta no sistema</div>
          </q-card-section>

          <q-separator />

          <q-card-section class="q-gutter-md">
            <q-input
              v-model="form.nome"
              label="Nome completo / Razão Social"
              outlined
              dense
              lazy-rules
              :rules="[val => !!val || 'Nome é obrigatório']"
            >
              <template v-slot:prepend><q-icon name="badge" /></template>
            </q-input>

            <q-input
              v-model="form.email"
              type="email"
              label="E-mail"
              outlined
              dense
              lazy-rules
              :rules="[val => !val || /.+@.+\..+/.test(val) || 'Informe um e-mail válido']"
            >
              <template v-slot:prepend><q-icon name="email" /></template>
            </q-input>

            <q-input
              v-if="authStore.user?.siape"
              :model-value="authStore.user.siape"
              label="Matrícula"
              outlined
              dense
              readonly
              disable
            >
              <template v-slot:prepend><q-icon name="engineering" /></template>
            </q-input>

            <q-input
              v-if="authStore.user?.cnpj"
              :model-value="authStore.user.cnpj"
              label="CNPJ"
              outlined
              dense
              readonly
              disable
            >
              <template v-slot:prepend><q-icon name="business" /></template>
            </q-input>
          </q-card-section>
        </q-card>

        <!-- Identidade Visual (Logo) e E-mails Adicionais da Empresa -->
        <q-card v-if="authStore.isEmpresa" class="shadow-1 card-rounded q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="image" size="22px" />
              <span>Identidade Visual e E-mails da Empresa</span>
            </div>
            <div class="text-caption text-grey-6">
              A logo cadastrada será exibida nos PDFs de Medições e Diários de Obra; os e-mails adicionais também receberão notificações.
            </div>
          </q-card-section>

          <q-separator />

          <q-card-section class="q-gutter-md">
            <!-- Preview e Upload de Logo -->
            <div class="row items-center q-gutter-md">
              <div
                class="flex flex-center bg-grey-2 rounded-borders q-pa-xs"
                style="width: 110px; height: 70px; border: 1px dashed #bdbdbd; overflow: hidden;"
              >
                <img
                  v-if="logoPreviewAtual"
                  :src="logoPreviewAtual"
                  alt="Logo da Empresa"
                  style="max-width: 100%; max-height: 100%; object-fit: contain;"
                />
                <q-icon v-else name="business" size="32px" color="grey-5" />
              </div>
              <div class="col">
                <q-file
                  v-model="logoArquivo"
                  label="Logo da Empresa (PNG, JPG, SVG)"
                  outlined
                  dense
                  clearable
                  accept="image/*"
                  @update:model-value="onSelecionarLogo"
                >
                  <template v-slot:prepend><q-icon name="upload" /></template>
                </q-file>
                <q-btn
                  v-if="logoPreviewAtual"
                  flat
                  dense
                  size="sm"
                  color="negative"
                  icon="delete"
                  label="Remover logo atual"
                  no-caps
                  class="q-mt-xs"
                  @click="removerLogoAtual"
                />
              </div>
            </div>

            <q-separator />

            <!-- E-mails Adicionais para Notificações -->
            <div>
              <div class="text-caption text-weight-bold text-grey-8 q-mb-xs">
                E-mails Adicionais para Notificações
              </div>
              <div class="row q-col-gutter-sm items-start">
                <div class="col">
                  <q-input
                    v-model="novoEmailAdicional"
                    type="email"
                    outlined
                    dense
                    placeholder="Ex: engenharia@empresa.com.br"
                    @keyup.enter.prevent="adicionarEmailAdicional"
                  >
                    <template v-slot:prepend><q-icon name="alternate_email" /></template>
                  </q-input>
                </div>
                <div class="col-auto">
                  <q-btn
                    color="secondary"
                    icon="add"
                    label="Adicionar"
                    unelevated
                    no-caps
                    @click="adicionarEmailAdicional"
                  />
                </div>
              </div>
              <div v-if="form.emails_adicionais.length > 0" class="row q-gutter-xs q-mt-sm">
                <q-chip
                  v-for="(em, idx) in form.emails_adicionais"
                  :key="em"
                  removable
                  dense
                  color="blue-1"
                  text-color="primary"
                  icon="email"
                  @remove="removerEmailAdicional(idx)"
                >
                  {{ em }}
                </q-chip>
              </div>
              <div v-else class="text-caption text-grey-6 q-mt-xs">
                Nenhum e-mail adicional cadastrado além do e-mail principal.
              </div>
            </div>
          </q-card-section>
        </q-card>

        <q-card class="shadow-1 card-rounded">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="lock" size="22px" />
              <span>Alteração de Senha</span>
            </div>
            <div class="text-caption text-grey-6">Deixe em branco se não desejar alterar a senha</div>
          </q-card-section>

          <q-separator />

          <q-card-section class="q-gutter-md">
            <q-input
              v-model="form.senha_atual"
              type="password"
              label="Senha Atual"
              outlined
              dense
              :rules="[val => !form.nova_senha || !!val || 'Informe a senha atual para alterar']"
            >
              <template v-slot:prepend><q-icon name="lock_open" /></template>
            </q-input>

            <q-input
              v-model="form.nova_senha"
              type="password"
              label="Nova Senha"
              outlined
              dense
              :rules="[val => !val || val.length >= 6 || 'Mínimo de 6 caracteres']"
            >
              <template v-slot:prepend><q-icon name="lock" /></template>
            </q-input>

            <q-input
              v-model="form.confirmar_senha"
              type="password"
              label="Confirmar Nova Senha"
              outlined
              dense
              :rules="[val => !form.nova_senha || val === form.nova_senha || 'As senhas não coincidem']"
            >
              <template v-slot:prepend><q-icon name="lock_clock" /></template>
            </q-input>
          </q-card-section>
        </q-card>
      </div>

      <!-- Coluna Direita: Notificações -->
      <div class="col-12 col-md-6">
        <q-card class="shadow-1 card-rounded">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="notifications_active" size="22px" />
              <span>Preferências de Notificação</span>
            </div>
            <div class="text-caption text-grey-6">Escolha quais avisos e e-mails você deseja receber</div>
          </q-card-section>

          <q-separator />

          <q-card-section class="q-pa-none">
            <q-list separator>
              <q-item
                v-if="authStore.isProinfra || authStore.isEngenheiro"
                tag="label"
                v-ripple
                class="bg-blue-1"
              >
                <q-item-section>
                  <q-item-label class="text-weight-bold text-primary">
                    Somente obras em que sou fiscal
                  </q-item-label>
                  <q-item-label caption>
                    Receber e exibir notificações apenas das obras em que você está vinculado como fiscal ou gestor
                  </q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_somente_obras_vinculadas" />
                </q-item-section>
              </q-item>

              <q-item tag="label" v-ripple>
                <q-item-section>
                  <q-item-label class="text-weight-medium">Medição Retornada</q-item-label>
                  <q-item-label caption>Avisar quando uma medição for devolvida pelo engenheiro com justificativa</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_medicao_retornada" />
                </q-item-section>
              </q-item>

              <q-item tag="label" v-ripple>
                <q-item-section>
                  <q-item-label class="text-weight-medium">Medição Aprovada</q-item-label>
                  <q-item-label caption>Avisar quando uma medição for aprovada pela fiscalização</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_medicao_aprovada" />
                </q-item-section>
              </q-item>

              <q-item tag="label" v-ripple>
                <q-item-section>
                  <q-item-label class="text-weight-medium">Nova Vistoria Publicada</q-item-label>
                  <q-item-label caption>Avisar quando o engenheiro publicar uma nova vistoria na obra</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_nova_vistoria" />
                </q-item-section>
              </q-item>

              <q-item tag="label" v-ripple>
                <q-item-section>
                  <q-item-label class="text-weight-medium">Diário Marcado como Visto</q-item-label>
                  <q-item-label caption>Avisar quando o engenheiro fiscal marcar o diário como visto</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_diario_visto" />
                </q-item-section>
              </q-item>

              <q-item tag="label" v-ripple>
                <q-item-section>
                  <q-item-label class="text-weight-medium">Comentário no Diário</q-item-label>
                  <q-item-label caption>Avisar quando houver novo comentário do engenheiro no diário de obras</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_diario_comentado" />
                </q-item-section>
              </q-item>

              <q-item tag="label" v-ripple>
                <q-item-section>
                  <q-item-label class="text-weight-medium">Alerta de Diário Atrasado</q-item-label>
                  <q-item-label caption>Avisar quando a obra estiver há mais dias sem publicação do que o limiar</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_alerta_diario" />
                </q-item-section>
              </q-item>

              <q-item tag="label" v-ripple>
                <q-item-section>
                  <q-item-label class="text-weight-medium">Nova Medição Submetida</q-item-label>
                  <q-item-label caption>Avisar aos engenheiros quando a empresa enviar uma medição para análise</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_nova_medicao" />
                </q-item-section>
              </q-item>

              <q-item tag="label" v-ripple>
                <q-item-section>
                  <q-item-label class="text-weight-medium">Novo Diário Publicado</q-item-label>
                  <q-item-label caption>Avisar aos engenheiros vinculados quando a empresa publicar um novo diário</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-toggle color="primary" v-model="form.notif_novo_diario" />
                </q-item-section>
              </q-item>
            </q-list>
          </q-card-section>
        </q-card>
      </div>

      <!-- Botão de Salvar no Rodapé -->
      <div class="col-12 text-right q-mt-md">
        <q-btn
          color="primary"
          icon="save"
          label="Salvar Alterações"
          unelevated
          size="md"
          class="q-px-lg"
          :loading="saving"
          @click="salvarPerfil"
        />
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useAuthStore } from 'src/stores/auth'
import { useIdentidadeStore } from 'src/stores/identidade'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const authStore = useAuthStore()
const identidadeStore = useIdentidadeStore()
const saving = ref(false)
const logoArquivo = ref(null)
const logoPreviewUrl = ref('')
const logoUrlAtual = ref('')
const removerLogoFlag = ref(false)
const novoEmailAdicional = ref('')

const form = reactive({
  nome: '',
  email: '',
  emails_adicionais: [],
  senha_atual: '',
  nova_senha: '',
  confirmar_senha: '',
  notif_medicao_retornada: true,
  notif_medicao_aprovada: true,
  notif_nova_vistoria: true,
  notif_diario_visto: true,
  notif_diario_comentado: true,
  notif_alerta_diario: true,
  notif_nova_medicao: true,
  notif_novo_diario: true,
  notif_somente_obras_vinculadas: false,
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

function adicionarEmailAdicional() {
  const email = novoEmailAdicional.value.trim()
  if (!email) return
  if (!/.+@.+\..+/.test(email)) {
    $q.notify({ type: 'warning', message: 'Informe um endereço de e-mail válido.' })
    return
  }
  if (form.emails_adicionais.some(e => e.toLowerCase() === email.toLowerCase())) {
    $q.notify({ type: 'info', message: 'Este e-mail já foi adicionado.' })
    return
  }
  form.emails_adicionais.push(email)
  novoEmailAdicional.value = ''
}

function removerEmailAdicional(idx) {
  form.emails_adicionais.splice(idx, 1)
}

const tipoLabel = computed(() => {
  if (authStore.isProinfra) return `${identidadeStore.orgao_sigla || 'Administração'} (Administrador)`
  if (authStore.isEngenheiro) return 'Engenheiro Fiscal'
  if (authStore.isEmpresa) return 'Empresa Contratada'
  return 'Usuário'
})

const tipoColor = computed(() => {
  if (authStore.isProinfra) return 'primary'
  if (authStore.isEngenheiro) return 'secondary'
  if (authStore.isEmpresa) return 'accent'
  return 'grey-7'
})

function popularFormulario(user) {
  if (!user) return
  form.nome = user.nome || ''
  form.email = user.email || ''
  form.emails_adicionais = Array.isArray(user.emails_adicionais) ? [...user.emails_adicionais] : []
  logoUrlAtual.value = user.logo_url || ''
  removerLogoFlag.value = false
  form.senha_atual = ''
  form.nova_senha = ''
  form.confirmar_senha = ''
  form.notif_medicao_retornada = user.notif_medicao_retornada ?? true
  form.notif_medicao_aprovada = user.notif_medicao_aprovada ?? true
  form.notif_nova_vistoria = user.notif_nova_vistoria ?? true
  form.notif_diario_visto = user.notif_diario_visto ?? true
  form.notif_diario_comentado = user.notif_diario_comentado ?? true
  form.notif_alerta_diario = user.notif_alerta_diario ?? true
  form.notif_nova_medicao = user.notif_nova_medicao ?? true
  form.notif_novo_diario = user.notif_novo_diario ?? true
  form.notif_somente_obras_vinculadas = user.notif_somente_obras_vinculadas ?? false
}

onMounted(async () => {
  if (authStore.user) {
    popularFormulario(authStore.user)
  }
  try {
    const user = await authStore.fetchMe()
    popularFormulario(user)
  } catch (e) {
    // Tratado pelo interceptor / auth
  }
})

async function salvarPerfil() {
  if (form.nova_senha && form.nova_senha !== form.confirmar_senha) {
    $q.notify({
      type: 'negative',
      message: 'A nova senha e a confirmação de senha não coincidem.',
    })
    return
  }

  if (form.nova_senha && !form.senha_atual) {
    $q.notify({
      type: 'negative',
      message: 'Informe a senha atual para definir uma nova senha.',
    })
    return
  }

  saving.value = true
  try {
    let payload
    if (authStore.isEmpresa && (logoArquivo.value || removerLogoFlag.value)) {
      payload = new FormData()
      payload.append('nome', form.nome)
      payload.append('email', form.email || '')
      payload.append('emails_adicionais', JSON.stringify(form.emails_adicionais || []))
      payload.append('notif_medicao_retornada', form.notif_medicao_retornada)
      payload.append('notif_medicao_aprovada', form.notif_medicao_aprovada)
      payload.append('notif_nova_vistoria', form.notif_nova_vistoria)
      payload.append('notif_diario_visto', form.notif_diario_visto)
      payload.append('notif_diario_comentado', form.notif_diario_comentado)
      payload.append('notif_alerta_diario', form.notif_alerta_diario)
      payload.append('notif_nova_medicao', form.notif_nova_medicao)
      payload.append('notif_novo_diario', form.notif_novo_diario)
      if (form.nova_senha) {
        payload.append('senha_atual', form.senha_atual)
        payload.append('nova_senha', form.nova_senha)
      }
      if (removerLogoFlag.value) {
        payload.append('remover_logo', 'true')
      } else if (logoArquivo.value) {
        payload.append('logo', logoArquivo.value)
      }
    } else {
      payload = {
        nome: form.nome,
        email: form.email,
        notif_medicao_retornada: form.notif_medicao_retornada,
        notif_medicao_aprovada: form.notif_medicao_aprovada,
        notif_nova_vistoria: form.notif_nova_vistoria,
        notif_diario_visto: form.notif_diario_visto,
        notif_diario_comentado: form.notif_diario_comentado,
        notif_alerta_diario: form.notif_alerta_diario,
        notif_nova_medicao: form.notif_nova_medicao,
        notif_novo_diario: form.notif_novo_diario,
        notif_somente_obras_vinculadas: form.notif_somente_obras_vinculadas,
      }

      if (authStore.isEmpresa) {
        payload.emails_adicionais = form.emails_adicionais
      }

      if (form.nova_senha) {
        payload.senha_atual = form.senha_atual
        payload.nova_senha = form.nova_senha
      }
    }

    const updatedUser = await authStore.updateProfile(payload)
    logoArquivo.value = null
    if (logoPreviewUrl.value) {
      URL.revokeObjectURL(logoPreviewUrl.value)
      logoPreviewUrl.value = ''
    }
    popularFormulario(updatedUser)

    $q.notify({
      type: 'positive',
      message: 'Perfil atualizado com sucesso!',
    })
  } catch (error) {
    const errorData = error.response?.data
    let msg = 'Erro ao salvar alterações.'
    if (errorData) {
      if (typeof errorData === 'string') msg = errorData
      else if (errorData.detail) msg = errorData.detail
      else if (errorData.senha_atual) msg = Array.isArray(errorData.senha_atual) ? errorData.senha_atual[0] : errorData.senha_atual
      else if (errorData.email) msg = Array.isArray(errorData.email) ? errorData.email[0] : errorData.email
    }
    $q.notify({
      type: 'negative',
      message: msg,
    })
  } finally {
    saving.value = false
  }
}
</script>
