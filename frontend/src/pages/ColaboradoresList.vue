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
        <template v-slot:body-cell-obras="props">
          <q-td :props="props">
            <span v-if="!props.row.ativo" class="text-negative text-caption text-weight-bold">
              <q-badge color="negative" label="Inativo - Nenhuma Obra" />
            </span>
            <span v-else-if="!props.row.obras_detalhes || props.row.obras_detalhes.length === 0">
              <q-badge color="blue-2" text-color="primary" label="Todas as Obras" />
            </span>
            <div v-else class="row q-gutter-xs">
              <q-badge
                v-for="ob in props.row.obras_detalhes"
                :key="ob.id"
                color="primary"
                :label="ob.id_obra || `Obra #${ob.id}`"
              />
            </div>
          </q-td>
        </template>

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
      <q-card style="min-width: 380px; max-width: 520px;" class="card-rounded">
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

            <!-- Seleção de Obras Vinculadas -->
            <q-select
              v-model="formColaborador.obras"
              :options="opcoesObras"
              label="Obras Vinculadas"
              outlined
              dense
              multiple
              emit-value
              map-options
              use-chips
              :disable="formColaborador.inativo"
              hint="Se nenhuma obra for selecionada, o colaborador estará disponível em todas as obras da empresa."
            />

            <!-- Opção Inativo - Nenhuma Obra -->
            <div class="bg-grey-1 q-pa-sm rounded-borders">
              <q-checkbox
                v-model="formColaborador.inativo"
                label="Inativo - Nenhuma Obra"
                color="negative"
                dense
              />
              <div class="text-caption text-grey-6 q-ml-md" style="font-size: 11px;">
                Colaboradores inativos não aparecem nos diários de nenhuma obra.
              </div>
            </div>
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
const opcoesObras = ref([])
const loading = ref(false)
const filtroBusca = ref('')

const modalAberto = ref(false)
const salvando = ref(false)
const editandoId = ref(null)
const formColaborador = ref({
  nome: '',
  cargo: '',
  obras: [],
  inativo: false,
})

const colunas = [
  { name: 'nome', label: 'Nome do Colaborador', field: 'nome', align: 'left', sortable: true },
  { name: 'cargo', label: 'Cargo / Função', field: 'cargo', align: 'left', sortable: true },
  { name: 'obras', label: 'Obras Vinculadas', field: 'obras', align: 'left' },
  { name: 'ativo', label: 'Ativo para Diários', field: 'ativo', align: 'center', sortable: true },
  { name: 'acoes', label: 'Ações', align: 'right' },
]

async function carregarObras() {
  try {
    const res = await apiService.getObras()
    const lista = res.data.results || res.data || []
    opcoesObras.value = lista.map(o => ({
      label: `[${o.id_obra}] ${o.nome || o.objeto_contratado?.slice(0, 40)}`,
      value: o.id,
    }))
  } catch (e) {
    console.error('Erro ao carregar obras:', e)
  }
}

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
  formColaborador.value = { nome: '', cargo: '', obras: [], inativo: false }
  modalAberto.value = true
}

function editarColaborador(colab) {
  editandoId.value = colab.id
  formColaborador.value = {
    nome: colab.nome,
    cargo: colab.cargo,
    obras: colab.obras || (colab.obras_detalhes ? colab.obras_detalhes.map(o => o.id) : []),
    inativo: !colab.ativo,
  }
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
    const payload = {
      nome: formColaborador.value.nome,
      cargo: formColaborador.value.cargo,
      obras: formColaborador.value.inativo ? [] : (formColaborador.value.obras || []),
      ativo: !formColaborador.value.inativo,
    }

    if (editandoId.value) {
      await apiService.updateColaborador(editandoId.value, payload)
      $q.notify({ type: 'positive', message: 'Colaborador atualizado com sucesso!' })
    } else {
      await apiService.createColaborador(payload)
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
  carregarObras()
  carregarColaboradores()
})
</script>
