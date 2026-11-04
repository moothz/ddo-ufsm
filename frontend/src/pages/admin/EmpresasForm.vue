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
                label="E-mail de Contato"
                outlined
                dense
                lazy-rules
                :rules="[val => !val || /.+@.+\..+/.test(val) || 'Informe um e-mail válido']"
                placeholder="contato@empresa.com.br"
              >
                <template v-slot:prepend><q-icon name="email" /></template>
              </q-input>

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

const form = reactive({
  nome: '',
  razao_social: '',
  cnpj: '',
  email: '',
  senha: '',
  ativo: true,
})

async function carregarEmpresa() {
  if (!isEdit.value) return
  try {
    const res = await apiService.getEmpresa(route.params.id)
    const emp = res.data
    form.nome = emp.nome || ''
    form.razao_social = emp.razao_social || ''
    form.cnpj = emp.cnpj || ''
    form.email = emp.email || ''
    form.senha = ''
    form.ativo = emp.ativo ?? true
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da empresa.' })
  }
}

async function salvarEmpresa() {
  saving.value = true
  try {
    const payload = {
      nome: form.nome,
      razao_social: form.razao_social,
      cnpj: form.cnpj,
      email: form.email || null,
      ativo: form.ativo,
    }

    if (form.senha) {
      payload.senha = form.senha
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
