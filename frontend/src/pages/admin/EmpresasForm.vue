<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" to="/admin/empresas" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ isEdit ? 'Editar Empresa' : 'Cadastrar Nova Empresa' }}
          </h1>
          <div class="text-caption text-grey-7">
            {{ isEdit ? `Atualização dos dados da empresa ${form.razao_social || form.nome}` : 'Informe os dados da empresa contratada para acesso e emissão de diários' }}
          </div>
        </div>
      </div>
    </div>

    <div class="row justify-center">
      <div class="col-12 col-md-8 col-lg-6">
        <q-card class="card-rounded shadow-1">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="business" size="22px" />
              <span>Dados da Empresa</span>
            </div>
          </q-card-section>

          <q-separator />

          <q-card-section>
            <q-form @submit="salvarEmpresa" class="q-gutter-md">
              <q-input
                v-model="form.razao_social"
                label="Razão Social *"
                outlined
                dense
                lazy-rules
                :rules="[val => !!val || 'Informe a Razão Social da empresa']"
                placeholder="Ex: Construtora Exemplo LTDA"
              >
                <template v-slot:prepend><q-icon name="apartment" /></template>
              </q-input>

              <q-input
                v-model="form.nome"
                label="Nome Fantasia *"
                outlined
                dense
                lazy-rules
                :rules="[val => !!val || 'Informe o Nome Fantasia da empresa']"
                placeholder="Ex: Construtora Exemplo"
              >
                <template v-slot:prepend><q-icon name="storefront" /></template>
              </q-input>

              <q-input
                v-model="form.cnpj"
                label="CNPJ (login) *"
                outlined
                dense
                mask="##.###.###/####-##"
                unmasked-value
                lazy-rules
                :rules="[val => !!val || 'Informe o CNPJ', val => (val && val.length === 14) || 'CNPJ deve conter 14 dígitos']"
                placeholder="00.000.000/0000-00"
              >
                <template v-slot:prepend><q-icon name="badge" /></template>
              </q-input>

              <q-input
                v-model="form.email"
                type="email"
                label="E-mail de Contato Principal"
                outlined
                dense
                lazy-rules
                :rules="[val => !val || /.+@.+\..+/.test(val) || 'Informe um e-mail válido']"
                placeholder="contato@empresa.com.br"
              >
                <template v-slot:prepend><q-icon name="email" /></template>
              </q-input>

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
                      placeholder="Ex: obras@empresa.com.br"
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
                <div v-if="form.emails_adicionais.length > 0" class="row q-gutter-xs q-mt-xs">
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
              </div>

              <!-- Logo da Empresa -->
              <div class="row items-center q-gutter-md q-pa-sm bg-grey-1 rounded-borders">
                <div
                  class="flex flex-center bg-white rounded-borders q-pa-xs"
                  style="width: 96px; height: 62px; border: 1px dashed #bdbdbd; overflow: hidden;"
                >
                  <img
                    v-if="logoPreviewAtual"
                    :src="logoPreviewAtual"
                    alt="Logo da Empresa"
                    style="max-width: 100%; max-height: 100%; object-fit: contain;"
                  />
                  <q-icon v-else name="business" size="28px" color="grey-5" />
                </div>
                <div class="col">
                  <q-file
                    v-model="logoArquivo"
                    label="Logo da Empresa (opcional)"
                    outlined
                    dense
                    clearable
                    accept="image/*"
                    class="bg-white"
                    @update:model-value="onSelecionarLogo"
                  >
                    <template v-slot:prepend><q-icon name="image" /></template>
                  </q-file>
                  <q-btn
                    v-if="logoPreviewAtual"
                    flat
                    dense
                    size="sm"
                    color="negative"
                    icon="delete"
                    label="Remover logo"
                    no-caps
                    class="q-mt-xs"
                    @click="removerLogoAtual"
                  />
                </div>
              </div>

              <q-input
                v-model="form.senha"
                type="password"
                :label="isEdit ? 'Nova Senha (deixe em branco para manter)' : 'Senha de Acesso *'"
                outlined
                dense
                lazy-rules
                :rules="[val => isEdit || !!val || 'Informe a senha de acesso', val => !val || val.length >= 6 || 'Mínimo de 6 caracteres']"
              >
                <template v-slot:prepend><q-icon name="lock" /></template>
              </q-input>

              <q-toggle
                v-model="form.ativo"
                label="Empresa Ativa no Sistema"
                color="positive"
              />

              <div class="row justify-end q-gutter-md q-pt-md">
                <q-btn flat label="Cancelar" to="/admin/empresas" no-caps />
                <q-btn
                  type="submit"
                  color="primary"
                  icon="save"
                  :label="isEdit ? 'Salvar Alterações' : 'Cadastrar Empresa'"
                  unelevated
                  no-caps
                  :loading="saving"
                />
              </div>
            </q-form>
          </q-card-section>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()

const isEdit = computed(() => !!route.params.id)
const saving = ref(false)
const novoEmailAdicional = ref('')
const logoArquivo = ref(null)
const logoPreviewUrl = ref('')
const logoUrlAtual = ref('')
const removerLogoFlag = ref(false)

const form = reactive({
  nome: '',
  razao_social: '',
  cnpj: '',
  email: '',
  emails_adicionais: [],
  senha: '',
  ativo: true,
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

async function carregarEmpresa() {
  if (!isEdit.value) return
  try {
    const res = await apiService.getEmpresa(route.params.id)
    const emp = res.data
    form.nome = emp.nome || ''
    form.razao_social = emp.razao_social || ''
    form.cnpj = emp.cnpj || ''
    form.email = emp.email || ''
    form.emails_adicionais = Array.isArray(emp.emails_adicionais) ? [...emp.emails_adicionais] : []
    logoUrlAtual.value = emp.logo_url || ''
    removerLogoFlag.value = false
    form.senha = ''
    form.ativo = emp.ativo ?? true
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da empresa.' })
  }
}

async function salvarEmpresa() {
  saving.value = true
  try {
    let payload
    if (logoArquivo.value || removerLogoFlag.value) {
      payload = new FormData()
      payload.append('nome', form.nome)
      payload.append('razao_social', form.razao_social)
      payload.append('cnpj', form.cnpj)
      payload.append('email', form.email || '')
      payload.append('emails_adicionais', JSON.stringify(form.emails_adicionais || []))
      payload.append('ativo', form.ativo)
      if (form.senha) {
        payload.append('senha', form.senha)
      }
      if (removerLogoFlag.value) {
        payload.append('remover_logo', 'true')
      } else if (logoArquivo.value) {
        payload.append('logo', logoArquivo.value)
      }
    } else {
      payload = {
        nome: form.nome,
        razao_social: form.razao_social,
        cnpj: form.cnpj,
        email: form.email || null,
        emails_adicionais: form.emails_adicionais || [],
        ativo: form.ativo,
      }

      if (form.senha) {
        payload.senha = form.senha
      }
    }

    if (isEdit.value) {
      await apiService.updateEmpresa(route.params.id, payload)
      $q.notify({ type: 'positive', message: 'Empresa atualizada com sucesso!' })
    } else {
      await apiService.createEmpresa(payload)
      $q.notify({ type: 'positive', message: 'Empresa cadastrada com sucesso!' })
    }

    router.push('/admin/empresas')
  } catch (error) {
    const errData = error.response?.data
    let msg = 'Erro ao salvar empresa.'
    if (errData) {
      if (typeof errData === 'string') {
        msg = errData.includes('<html') ? 'Erro no servidor ao salvar empresa.' : errData
      } else if (errData.detail) {
        msg = errData.detail
      } else if (errData.cnpj) {
        msg = `CNPJ: ${Array.isArray(errData.cnpj) ? errData.cnpj[0] : errData.cnpj}`
      } else if (errData.email) {
        msg = `E-mail: ${Array.isArray(errData.email) ? errData.email[0] : errData.email}`
      } else {
        const firstKey = Object.keys(errData)[0]
        if (firstKey) {
          const val = errData[firstKey]
          msg = `${firstKey}: ${Array.isArray(val) ? val[0] : val}`
        }
      }
    }
    $q.notify({ type: 'negative', message: msg })
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  if (isEdit.value) {
    carregarEmpresa()
  }
})
</script>
