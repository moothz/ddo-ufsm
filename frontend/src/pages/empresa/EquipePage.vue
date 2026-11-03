<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <div class="row justify-between items-center q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Equipe e Usuários de Acesso</h1>
        <div class="text-caption text-grey-7">
          Cadastre profissionais da sua empresa (engenheiros residentes, proprietários, etc.) para acessarem o sistema com CPF
        </div>
      </div>
      <q-btn
        color="primary"
        icon="person_add"
        label="+ Novo Usuário"
        unelevated
        no-caps
        @click="abrirModalNovoMembro"
      />
    </div>

    <!-- Tabela de Membros -->
    <q-card class="card-rounded shadow-1">
      <q-table
        :rows="membros"
        :columns="columns"
        row-key="id"
        :loading="loading"
        no-data-label="Nenhum usuário adicional cadastrado. O acesso pode ser feito pelo CNPJ da empresa."
        class="no-shadow"
      >
        <!-- CPF Formatado -->
        <template v-slot:body-cell-cpf="props">
          <q-td :props="props">
            {{ formatCpf(props.row.cpf) }}
          </q-td>
        </template>

        <!-- Status Ativo -->
        <template v-slot:body-cell-ativo="props">
          <q-td :props="props" class="text-center">
            <q-chip
              dense
              size="sm"
              :color="props.row.ativo ? 'positive' : 'negative'"
              text-color="white"
              class="text-weight-bold"
            >
              {{ props.row.ativo ? 'Ativo' : 'Inativo' }}
            </q-chip>
          </q-td>
        </template>

        <!-- Ações -->
        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-center q-gutter-xs">
            <q-btn
              flat
              round
              dense
              color="secondary"
              icon="edit"
              @click="abrirModalEditarMembro(props.row)"
            >
              <q-tooltip>Editar Usuário</q-tooltip>
            </q-btn>
            <q-btn
              flat
              round
              dense
              color="negative"
              icon="delete"
              @click="confirmarExclusao(props.row)"
            >
              <q-tooltip>Remover Acesso</q-tooltip>
            </q-btn>
          </q-td>
        </template>
      </q-table>
    </q-card>

    <!-- Modal Novo / Editar Membro -->
    <q-dialog v-model="modalAberto" persistent>
      <q-card style="width: 100%; max-width: 500px;" class="card-rounded">
        <q-card-section>
          <div class="text-h6 text-primary text-weight-bold">
            {{ membroEditando ? 'Editar Usuário da Empresa' : 'Cadastrar Novo Usuário da Empresa' }}
          </div>
          <div class="text-caption text-grey-7">
            Este usuário terá acesso às mesmas obras vinculadas a sua empresa utilizando o CPF como login.
          </div>
        </q-card-section>

        <q-separator />

        <q-card-section>
          <q-form @submit="salvarMembro" class="q-gutter-md">
            <q-input
              v-model="form.nome"
              label="Nome Completo *"
              outlined
              dense
              lazy-rules
              :rules="[val => !!val || 'Informe o nome completo']"
            >
              <template v-slot:prepend><q-icon name="person" /></template>
            </q-input>

            <q-input
              v-model="form.cpf"
              label="CPF (login) *"
              outlined
              dense
              mask="###.###.###-##"
              unmasked-value
              lazy-rules
              :rules="[val => !!val && val.length === 11 || 'Informe um CPF válido com 11 dígitos']"
            >
              <template v-slot:prepend><q-icon name="badge" /></template>
            </q-input>

            <q-input
              v-model="form.cargo"
              label="Cargo / Função"
              outlined
              dense
              placeholder="Ex: Engenheiro Residente, Diretor, Mestre de Obras"
            >
              <template v-slot:prepend><q-icon name="work" /></template>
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
              v-model="form.senha"
              type="password"
              :label="membroEditando ? 'Nova Senha (deixe em branco para manter)' : 'Senha de Acesso (padrão: 123456)'"
              outlined
              dense
              lazy-rules
              :rules="[val => !val || val.length >= 6 || 'Mínimo de 6 caracteres']"
              placeholder="Digite uma senha ou deixe em branco para 123456"
            >
              <template v-slot:prepend><q-icon name="lock" /></template>
            </q-input>

            <q-toggle
              v-model="form.ativo"
              label="Usuário Ativo"
              color="positive"
            />

            <div class="row justify-end q-gutter-md q-pt-md">
              <q-btn flat label="Cancelar" v-close-popup no-caps />
              <q-btn
                type="submit"
                color="primary"
                :label="membroEditando ? 'Salvar Alterações' : 'Cadastrar'"
                unelevated
                no-caps
                :loading="salvando"
              />
            </div>
          </q-form>
        </q-card-section>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useQuasar } from 'quasar'
import apiService from 'src/services/api'

const $q = useQuasar()
const loading = ref(false)
const salvando = ref(false)
const membros = ref([])
const modalAberto = ref(false)
const membroEditando = ref(null)

const columns = [
  { name: 'nome', label: 'Nome Completo', field: 'nome', align: 'left', sortable: true },
  { name: 'cpf', label: 'CPF (Login)', field: 'cpf', align: 'left', sortable: true },
  { name: 'cargo', label: 'Cargo / Função', field: row => row.cargo || '-', align: 'left', sortable: true },
  { name: 'email', label: 'E-mail', field: row => row.email || '-', align: 'left', sortable: true },
  { name: 'ativo', label: 'Status', field: 'ativo', align: 'center', sortable: true },
  { name: 'acoes', label: 'Ações', align: 'center' },
]

const form = reactive({
  nome: '',
  cpf: '',
  cargo: '',
  email: '',
  senha: '',
  ativo: true,
})

function formatCpf(cpf) {
  if (!cpf || cpf.length !== 11) return cpf || '-'
  return cpf.replace(/^(\d{3})(\d{3})(\d{3})(\d{2})$/, '$1.$2.$3-$4')
}

async function carregarMembros() {
  loading.value = true
  try {
    const res = await apiService.getEmpresaMembros()
    membros.value = res.data.results || res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar equipe da empresa.' })
  } finally {
    loading.value = false
  }
}

function abrirModalNovoMembro() {
  membroEditando.value = null
  form.nome = ''
  form.cpf = ''
  form.cargo = ''
  form.email = ''
  form.senha = ''
  form.ativo = true
  modalAberto.value = true
}

function abrirModalEditarMembro(membro) {
  membroEditando.value = membro
  form.nome = membro.nome
  form.cpf = membro.cpf || ''
  form.cargo = membro.cargo || ''
  form.email = membro.email || ''
  form.senha = ''
  form.ativo = membro.ativo
  modalAberto.value = true
}

async function salvarMembro() {
  salvando.value = true
  try {
    const payload = {
      nome: form.nome,
      cpf: form.cpf,
      cargo: form.cargo || '',
      email: form.email || null,
      ativo: form.ativo,
    }
    if (form.senha) {
      payload.senha = form.senha
    }

    if (membroEditando.value) {
      await apiService.updateEmpresaMembro(membroEditando.value.id, payload)
      $q.notify({ type: 'positive', message: 'Usuário atualizado com sucesso!' })
    } else {
      await apiService.createEmpresaMembro(payload)
      $q.notify({ type: 'positive', message: 'Novo usuário cadastrado com sucesso!' })
    }

    modalAberto.value = false
    carregarMembros()
  } catch (error) {
    const err = error.response?.data
    let msg = 'Erro ao salvar usuário.'
    if (err) {
      if (typeof err === 'string') msg = err
      else if (err.cpf) msg = `CPF: ${err.cpf[0]}`
      else if (err.detail) msg = err.detail
    }
    $q.notify({ type: 'negative', message: msg })
  } finally {
    salvando.value = false
  }
}

function confirmarExclusao(membro) {
  $q.dialog({
    title: 'Excluir Usuário',
    message: `Tem certeza que deseja remover o acesso do usuário ${membro.nome} (CPF: ${formatCpf(membro.cpf)})?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Excluir', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteEmpresaMembro(membro.id)
      $q.notify({ type: 'positive', message: 'Acesso do usuário removido com sucesso.' })
      carregarMembros()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao remover usuário.' })
    }
  })
}

onMounted(() => {
  carregarMembros()
})
</script>
