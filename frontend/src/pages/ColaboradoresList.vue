<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div>
        <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Equipe de Colaboradores</h1>
        <div class="text-caption text-grey-7">
          Gerenciamento da equipe alocada em canteiros de obras para inclusão nos Diários de Obra
        </div>
      </div>

      <div>
        <q-btn
          color="primary"
          icon="person_add"
          label="Novo Colaborador"
          unelevated
          no-caps
          @click="abrirModalCadastro"
        />
      </div>
    </div>

    <!-- Tabela / Lista de Colaboradores -->
    <q-card class="card-rounded shadow-1">
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center">
          <div class="col-12 col-sm-6 col-md-4">
            <q-input
              v-model="filtroBusca"
              dense
              outlined
              placeholder="Buscar por nome ou cargo..."
              @update:model-value="carregarColaboradores"
            >
              <template v-slot:append>
                <q-icon name="search" />
              </template>
            </q-input>
          </div>
        </div>
      </q-card-section>

      <q-separator />

      <q-table
        :rows="colaboradores"
        :columns="colunas"
        row-key="id"
        :loading="loading"
        flat
        no-data-label="Nenhum colaborador cadastrado."
      >
        <template v-slot:body-cell-ativo="props">
          <q-td :props="props" class="text-center">
            <q-toggle
              :model-value="props.row.ativo"
              color="accent"
              @update:model-value="alternarStatus(props.row)"
            />
          </q-td>
        </template>

        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-right">
            <q-btn
              flat
              dense
              round
              color="primary"
              icon="edit"
              @click="editarColaborador(props.row)"
            >
              <q-tooltip>Editar Colaborador</q-tooltip>
            </q-btn>
          </q-td>
        </template>
      </q-table>
    </q-card>

    <!-- Modal de Cadastro / Edição -->
    <q-dialog v-model="modalAberto">
      <q-card style="min-width: 380px; max-width: 480px;" class="card-rounded">
        <q-form @submit.prevent="salvarColaborador">
          <q-card-section class="row items-center justify-between">
            <div class="text-subtitle1 text-weight-bold text-primary">
              {{ editandoId ? 'Editar Colaborador' : 'Novo Colaborador' }}
            </div>
            <q-btn flat round dense icon="close" v-close-popup />
          </q-card-section>
          <q-separator />

          <q-card-section class="q-gutter-y-md">
            <q-input
              v-model="formColaborador.nome"
              label="Nome Completo *"
              outlined
              dense
              :rules="[val => !!val && val.trim().length > 2 || 'Informe o nome do colaborador']"
            />

            <q-input
              v-model="formColaborador.cargo"
              label="Cargo / Função (ex: Mestre de Obras, Pedreiro) *"
              outlined
              dense
              :rules="[val => !!val && val.trim().length > 2 || 'Informe o cargo/função']"
            />
          </q-card-section>

          <q-card-actions align="right" class="q-pa-md">
            <q-btn flat label="Cancelar" v-close-popup no-caps />
            <q-btn
              type="submit"
              color="primary"
              label="Salvar"
              unelevated
              no-caps
              :loading="salvando"
            />
          </q-card-actions>
        </q-form>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const colaboradores = ref([])
const loading = ref(false)
const filtroBusca = ref('')

const modalAberto = ref(false)
const salvando = ref(false)
const editandoId = ref(null)
const formColaborador = ref({
  nome: '',
  cargo: '',
})

const colunas = [
  { name: 'nome', label: 'Nome do Colaborador', field: 'nome', align: 'left', sortable: true },
  { name: 'cargo', label: 'Cargo / Função', field: 'cargo', align: 'left', sortable: true },
  { name: 'ativo', label: 'Ativo para Diários', field: 'ativo', align: 'center', sortable: true },
  { name: 'acoes', label: 'Ações', align: 'right' },
]

async function carregarColaboradores() {
  loading.value = true
  try {
    const params = {}
    if (filtroBusca.value) params.q = filtroBusca.value

    const res = await apiService.getColaboradores(params)
    colaboradores.value = res.data.results || res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar colaboradores.' })
  } finally {
    loading.value = false
  }
}

function abrirModalCadastro() {
  editandoId.value = null
  formColaborador.value = { nome: '', cargo: '' }
  modalAberto.value = true
}

function editarColaborador(colab) {
  editandoId.value = colab.id
  formColaborador.value = { nome: colab.nome, cargo: colab.cargo }
  modalAberto.value = true
}

async function alternarStatus(colab) {
  try {
    await apiService.toggleAtivoColaborador(colab.id)
    colab.ativo = !colab.ativo
    $q.notify({ type: 'positive', message: `Status de ${colab.nome} alterado.` })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao alterar status do colaborador.' })
  }
}

async function salvarColaborador() {
  salvando.value = true
  try {
    if (editandoId.value) {
      await apiService.updateColaborador(editandoId.value, formColaborador.value)
      $q.notify({ type: 'positive', message: 'Colaborador atualizado com sucesso!' })
    } else {
      await apiService.createColaborador(formColaborador.value)
      $q.notify({ type: 'positive', message: 'Colaborador cadastrado com sucesso!' })
    }
    modalAberto.value = false
    await carregarColaboradores()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao salvar colaborador.' })
  } finally {
    salvando.value = false
  }
}

onMounted(() => {
  carregarColaboradores()
})
</script>
