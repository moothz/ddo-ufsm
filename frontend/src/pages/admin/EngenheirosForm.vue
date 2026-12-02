<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" to="/admin/engenheiros" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ isEdit ? 'Editar Profissional Fiscal' : 'Cadastrar Novo Profissional' }}
          </h1>
          <div class="text-caption text-grey-7">
            {{ isEdit ? `Atualização dos dados do fiscal ${form.nome}` : 'Informe os dados do profissional para acesso ao sistema' }}
          </div>
        </div>
      </div>
    </div>

    <div class="row justify-center">
      <div class="col-12 col-md-8 col-lg-6">
        <q-card class="card-rounded shadow-1">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="engineering" size="22px" />
              <span>Dados do Profissional</span>
            </div>
          </q-card-section>

          <q-separator />

          <q-card-section>
            <q-form @submit="salvarEngenheiro" class="q-gutter-md">
              <q-input
                v-model="form.nome"
                label="Nome Completo *"
                outlined
                dense
                lazy-rules
                :rules="[val => !!val || 'Informe o nome do profissional']"
              >
                <template v-slot:prepend><q-icon name="person" /></template>
              </q-input>

              <q-input
                v-model="form.cargo"
                label="Cargo / Função"
                outlined
                dense
                placeholder="Ex: Engenheiro Civil, Arquiteto, Técnico em Edificações"
              >
                <template v-slot:prepend><q-icon name="work" /></template>
              </q-input>

              <q-input
                v-model="form.siape"
                label="Matrícula (login) *"
                outlined
                dense
                lazy-rules
                :rules="[val => !!val || 'Informe a matrícula']"
                placeholder="Ex: 1234567"
              >
                <template v-slot:prepend><q-icon name="badge" /></template>
              </q-input>

              <q-input
                v-model="form.email"
                type="email"
                label="E-mail Institucional"
                outlined
                dense
                lazy-rules
                :rules="[val => !val || /.+@.+\..+/.test(val) || 'Informe um e-mail válido']"
                placeholder="exemplo@instituicao.gov.br"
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
                label="Profissional Ativo no Sistema"
                color="positive"
              />

              <div class="row justify-end q-gutter-md q-pt-md">
                <q-btn flat label="Cancelar" to="/admin/engenheiros" no-caps />
                <q-btn
                  type="submit"
                  color="primary"
                  icon="save"
                  :label="isEdit ? 'Salvar Alterações' : 'Cadastrar Profissional'"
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
  cargo: '',
  siape: '',
  email: '',
  senha: '',
  ativo: true,
})

async function carregarEngenheiro() {
  if (!isEdit.value) return
  try {
    const res = await apiService.getEngenheiro(route.params.id)
    const eng = res.data
    form.nome = eng.nome || ''
    form.cargo = eng.cargo || ''
    form.siape = eng.siape || ''
    form.email = eng.email || ''
    form.senha = ''
    form.ativo = eng.ativo ?? true
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados do fiscal.' })
  }
}

async function salvarEngenheiro() {
  saving.value = true
  try {
    const payload = {
      nome: form.nome,
      cargo: form.cargo || '',
      siape: form.siape,
      email: form.email || null,
      ativo: form.ativo,
    }

    if (form.senha) {
      payload.senha = form.senha
    }

    if (isEdit.value) {
      await apiService.updateEngenheiro(route.params.id, payload)
      $q.notify({ type: 'positive', message: 'Dados do fiscal atualizados com sucesso!' })
    } else {
      await apiService.createEngenheiro(payload)
      $q.notify({ type: 'positive', message: 'Profissional cadastrado com sucesso!' })
    }

    router.push('/admin/engenheiros')
  } catch (error) {
    const errData = error.response?.data
    let msg = 'Erro ao salvar engenheiro.'
    if (errData) {
      if (typeof errData === 'string') msg = errData
      else if (errData.detail) msg = errData.detail
      else if (errData.siape) msg = `Matrícula: ${errData.siape[0]}`
      else if (errData.email) msg = `E-mail: ${errData.email[0]}`
    }
    $q.notify({ type: 'negative', message: msg })
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  if (isEdit.value) {
    carregarEngenheiro()
  }
})
</script>
