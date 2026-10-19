<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header e Ações -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="$router.back()" />
        <div>
          <div class="row items-center q-gutter-sm">
            <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
              Planilha Orçamentária
            </h1>
            <q-badge v-if="orcamento && orcamento.reajuste_ativo" color="warning" text-color="dark" class="text-weight-bold">
              Reajuste Ativo (+{{ formatPercent(orcamento.reajuste_percentual) }})
            </q-badge>
          </div>
          <div class="text-caption text-grey-7">
            {{ obra ? `[${obra.id_obra}] ${obra.nome || obra.objeto_contratado}` : 'Carregando obra...' }}
          </div>
        </div>
      </div>

      <!-- Botões de Ação -->
      <div class="row items-center q-gutter-sm">
        <q-btn
          color="secondary"
          icon="picture_as_pdf"
          label="Exportar PDF"
          unelevated
          no-caps
          :loading="exportandoPdf"
          :disable="!orcamento"
          @click="exportarPdf"
        />

        <template v-if="podeEditar">
          <q-btn
            v-if="orcamento"
            color="negative"
            icon="delete_forever"
            label="Excluir Planilha"
            outline
            no-caps
            :loading="excluindoOrcamento"
            @click="confirmarExclusaoOrcamento"
          >
            <q-tooltip>Excluir toda a planilha orçamentária desta obra</q-tooltip>
          </q-btn>

          <q-btn
            color="primary"
            icon="tune"
            label="Reajuste"
            outline
            no-caps
            :disable="!orcamento"
            @click="abrirModalReajuste"
          >
            <q-tooltip>Configurar percentual e data-base do reajuste contratual</q-tooltip>
          </q-btn>

          <q-btn
            color="primary"
            icon="upload_file"
            :label="orcamento ? 'Reimportar Planilha' : 'Importar Planilha'"
            unelevated
            no-caps
            @click="abrirModalImportar"
          >
            <q-tooltip>Importar arquivo Excel exportado do OrcaFascio</q-tooltip>
          </q-btn>
        </template>
      </div>
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="orcamento" :obra-data="obra" />

    <!-- Cards de Resumo Financeiro -->
    <div class="row q-col-gutter-md q-mb-lg" v-if="orcamento">
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-primary text-white">
          <q-card-section>
            <div class="text-caption text-blue-2">Valor Total do Orçamento</div>
            <div class="text-h6 text-weight-bold">{{ formatMoeda(orcamento.valor_total_reajustado || orcamento.valor_total_base) }}</div>
            <div class="text-caption text-blue-2" v-if="orcamento.reajuste_ativo">
              Base: {{ formatMoeda(orcamento.valor_total_base) }}
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-secondary text-white">
          <q-card-section>
            <div class="text-caption text-blue-1">Total de Itens</div>
            <div class="text-h6 text-weight-bold">{{ orcamento.total_itens || 0 }} itens</div>
            <div class="text-caption text-blue-1">{{ itensFolhaCount }} subitens com medição</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-grey-9 text-white">
          <q-card-section>
            <div class="text-caption text-grey-4">Reajuste Contratual</div>
            <div class="text-subtitle1 text-weight-bold">
              {{ orcamento.reajuste_percentual > 0 ? formatPercent(orcamento.reajuste_percentual) : 'Sem reajuste' }}
            </div>
            <div class="text-caption text-grey-4">
              {{ orcamento.reajuste_data_base ? `Data base: ${formatData(orcamento.reajuste_data_base)}` : 'Sem data base' }}
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-accent text-white">
          <q-card-section>
            <div class="text-caption text-green-1">Data da Importação</div>
            <div class="text-subtitle1 text-weight-bold">{{ formatDataHora(orcamento.importado_em) }}</div>
            <div class="text-caption text-green-1">Planilha OrcaFascio</div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Barra de Filtros e Busca -->
    <q-card class="card-rounded shadow-1 q-mb-md" v-if="orcamento">
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center justify-between">
          <div class="col-12 col-md-6">
            <q-input
              v-model="filtroTexto"
              dense
              outlined
              placeholder="Buscar por código, descrição ou composição..."
              clearable
            >
              <template v-slot:prepend><q-icon name="search" /></template>
            </q-input>
          </div>
          <div class="col-12 col-md-6 text-right q-gutter-sm">
            <q-btn flat dense icon="refresh" label="Atualizar" color="primary" no-caps @click="carregarOrcamento" :loading="loading" />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Tabela Hierárquica do Orçamento -->
    <q-card class="card-rounded shadow-1" v-if="orcamento">
      <div class="table-responsive">
        <q-markup-table flat dense separator="cell" class="orcamento-table">
          <thead>
            <tr class="bg-grey-2 text-primary text-weight-bold">
              <th class="text-left col-item">Item</th>
              <th class="text-left col-codigo">Código / Banco</th>
              <th class="text-left col-descricao">Descrição do Serviço / Insumo</th>
              <th class="text-center col-und">Und</th>
              <th class="text-right col-qtd">Qtd.</th>
              <th class="text-right col-unitario">V. Unit. (R$)</th>
              <th class="text-right col-total">Total (R$)</th>
              <th class="text-right col-mo">M.O. Unit.</th>
              <th class="text-right col-mat">MAT. Unit.</th>
              <th class="text-center col-acoes" v-if="podeEditar">Ações</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="item in itensFiltrados"
              :key="item.id"
              :class="{
                'linha-pai bg-blue-1 text-weight-bold': item.eh_item_pai && !String(item.codigo).includes('.'),
                'linha-subpai bg-blue-grey-1 text-weight-bold': item.eh_item_pai && String(item.codigo).includes('.'),
                'linha-filho': !item.eh_item_pai
              }"
            >
              <!-- Código com indentação visual compacta -->
              <td class="text-left col-item" :style="{ paddingLeft: getPaddingPorNivel(item.codigo) }">
                <span :class="{ 'text-primary text-weight-bolder': item.eh_item_pai }">
                  {{ item.codigo }}
                </span>
              </td>

              <!-- Código Composição / Banco -->
              <td class="text-left text-caption col-codigo">
                <span v-if="item.codigo_composicao" class="text-weight-medium">{{ item.codigo_composicao }}</span>
                <span v-if="item.banco" class="text-grey-6 block text-caption">({{ item.banco }})</span>
              </td>

              <!-- Descrição com quebra de linha e Tooltip personalizada -->
              <td class="text-left col-descricao">
                <div
                  :class="{ 'text-weight-bold text-primary': item.eh_item_pai }"
                  class="descricao-wrapper"
                >
                  <span class="descricao-texto">{{ item.descricao }}</span>
                  <q-tooltip
                    v-if="item.descricao"
                    class="bg-primary text-white text-body2 shadow-4 q-pa-sm"
                    style="max-width: 500px; font-size: 12.5px; line-height: 1.45;"
                    anchor="top middle"
                    self="bottom middle"
                    :offset="[0, 8]"
                  >
                    <div class="text-weight-bold text-blue-2 q-mb-xs">
                      Item {{ item.codigo }} {{ item.codigo_composicao ? `— ${item.codigo_composicao}` : '' }}
                    </div>
                    <div>{{ item.descricao }}</div>
                  </q-tooltip>
                </div>
              </td>

              <!-- Unidade -->
              <td class="text-center text-caption col-und">{{ item.eh_item_pai ? '' : (item.unidade || '-') }}</td>

              <!-- Quantidade Contratada -->
              <td class="text-right col-qtd">
                {{ item.eh_item_pai ? '' : formatNumero(item.quantidade_contratada) }}
              </td>

              <!-- Valor Unitário (com indicador de reajuste se ativo) -->
              <td class="text-right col-unitario">
                <template v-if="!item.eh_item_pai">
                  <span>{{ formatMoeda(item.valor_unitario_reajustado) }}</span>
                  <q-icon
                    v-if="orcamento.reajuste_ativo && item.valor_unitario_reajustado !== item.valor_unitario"
                    name="info"
                    size="14px"
                    color="warning"
                    class="q-ml-xs"
                  >
                    <q-tooltip>Valor Base: {{ formatMoeda(item.valor_unitario) }} (+{{ formatPercent(orcamento.reajuste_percentual) }})</q-tooltip>
                  </q-icon>
                </template>
              </td>

              <!-- Total do Item -->
              <td class="text-right text-weight-bold col-total" :class="item.eh_item_pai ? 'text-primary' : ''">
                {{ formatMoeda(item.valor_total_reajustado) }}
              </td>

              <!-- Mão de Obra -->
              <td class="text-right text-caption text-grey-8 col-mo">
                {{ item.eh_item_pai || item.valor_unitario_mo == 0 ? '-' : formatMoeda(item.valor_unitario_mo) }}
              </td>

              <!-- Material -->
              <td class="text-right text-caption text-grey-8 col-mat">
                {{ item.eh_item_pai || item.valor_unitario_mat == 0 ? '-' : formatMoeda(item.valor_unitario_mat) }}
              </td>

              <!-- Ações -->
              <td class="text-center col-acoes q-gutter-xs" v-if="podeEditar">
                <q-btn
                  flat
                  round
                  dense
                  color="secondary"
                  icon="edit"
                  size="sm"
                  @click="abrirModalEditarItem(item)"
                >
                  <q-tooltip>Editar Item</q-tooltip>
                </q-btn>
                <q-btn
                  flat
                  round
                  dense
                  color="negative"
                  icon="delete"
                  size="sm"
                  @click="confirmarExclusaoItem(item)"
                >
                  <q-tooltip>Excluir Item</q-tooltip>
                </q-btn>
              </td>
            </tr>
          </tbody>
          <tfoot>
            <tr class="bg-grey-3 text-weight-bolder text-primary">
              <td colspan="6" class="text-right text-subtitle2">TOTAL GERAL DO ORÇAMENTO:</td>
              <td class="text-right text-subtitle2 text-primary">
                {{ formatMoeda(orcamento.valor_total_reajustado || orcamento.valor_total_base) }}
              </td>
              <td colspan="3"></td>
            </tr>
          </tfoot>
        </q-markup-table>
      </div>
    </q-card>

    <!-- Estado Vazio (Sem Orçamento) -->
    <q-card v-else-if="!loading" class="card-rounded shadow-1 text-center q-pa-xl">
      <q-icon name="assignment_late" size="64px" color="grey-5" class="q-mb-md" />
      <div class="text-h6 text-grey-8">Nenhum orçamento cadastrado para esta obra</div>
      <div class="text-body2 text-grey-6 q-mb-lg">
        Importe uma planilha orçamentária no formato Excel (.xlsx) exportada do OrcaFascio.
      </div>
      <q-btn
        v-if="podeEditar"
        color="primary"
        icon="upload_file"
        label="Importar Orçamento Agora"
        unelevated
        no-caps
        @click="abrirModalImportar"
      />
    </q-card>

    <!-- Modal de Importação Excel -->
    <q-dialog v-model="modalImportarAberto">
      <q-card style="min-width: 420px;" class="card-rounded">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary">
            {{ orcamento ? 'Substituir Orçamento (Excel)' : 'Importar Orçamento (Excel)' }}
          </div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />

        <q-card-section class="q-gutter-md">
          <div class="text-caption text-grey-8">
            Selecione a planilha (.xlsx) gerada pelo OrcaFascio contendo a aba sintética com M.O., MAT. e BDI.
          </div>

          <q-file
            v-model="arquivoExcel"
            label="Selecione o arquivo .xlsx *"
            outlined
            dense
            accept=".xlsx"
            clearable
          >
            <template v-slot:prepend><q-icon name="attach_file" /></template>
          </q-file>

          <q-banner v-if="orcamento" class="bg-warning text-dark rounded-borders" dense>
            <template v-slot:avatar><q-icon name="warning" color="dark" /></template>
            Aviso: Esta obra já possui um orçamento. A importação substituirá todos os itens existentes.
          </q-banner>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="primary"
            icon="upload"
            label="Processar Importação"
            unelevated
            no-caps
            :loading="importando"
            :disable="!arquivoExcel"
            @click="executarImportacao"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Modal de Reajuste -->
    <q-dialog v-model="modalReajusteAberto">
      <q-card style="min-width: 380px;" class="card-rounded">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary">Configurar Reajuste Contratual</div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />

        <q-card-section class="q-gutter-md">
          <q-input
            v-model="formReajuste.percentual"
            type="number"
            step="0.01"
            label="Percentual de Reajuste (%) *"
            outlined
            dense
            hint="Ex: 5.5 para 5,5%"
          >
            <template v-slot:append>%</template>
          </q-input>

          <q-input
            v-model="formReajuste.data_base"
            type="date"
            label="Data Base do Reajuste *"
            outlined
            dense
            stack-label
            hint="A partir desta data o reajuste é aplicado automaticamente"
          />
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="primary"
            label="Salvar Reajuste"
            unelevated
            no-caps
            :loading="salvandoReajuste"
            @click="executarReajuste"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Modal de Edição Manual de Item -->
    <q-dialog v-model="modalEditarItemAberto">
      <q-card style="min-width: 480px;" class="card-rounded" v-if="itemEdicao">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary">
            Editar Item {{ itemEdicao.codigo }}
          </div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />

        <q-card-section class="q-gutter-md">
          <div class="row q-col-gutter-sm">
            <div class="col-4">
              <q-input v-model="itemEdicao.codigo" label="Código *" outlined dense />
            </div>
            <div class="col-4">
              <q-input v-model="itemEdicao.codigo_composicao" label="Composição" outlined dense />
            </div>
            <div class="col-4">
              <q-input v-model="itemEdicao.unidade" label="Unidade" outlined dense />
            </div>
          </div>

          <q-input
            v-model="itemEdicao.descricao"
            type="textarea"
            rows="2"
            label="Descrição do Item *"
            outlined
            dense
          />

          <div class="row q-col-gutter-sm" v-if="!itemEdicao.eh_item_pai">
            <div class="col-6">
              <q-input
                v-model="itemEdicao.quantidade_contratada"
                type="number"
                step="0.0001"
                label="Qtd. Contratada *"
                outlined
                dense
              />
            </div>
            <div class="col-6">
              <q-input
                v-model="itemEdicao.valor_unitario"
                type="number"
                step="0.01"
                label="Valor Unitário Base (R$) *"
                outlined
                dense
              />
            </div>
          </div>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="primary"
            label="Salvar Alterações"
            unelevated
            no-caps
            :loading="salvandoItem"
            @click="salvarItemEdicao"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import ObraTabNav from 'src/components/ObraTabNav.vue'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const authStore = useAuthStore()

const obraId = computed(() => route.params.id)
const obra = ref(null)
const orcamento = ref(null)
const loading = ref(false)
const exportandoPdf = ref(false)
const filtroTexto = ref('')

async function exportarPdf() {
  if (!obraId.value) return
  exportandoPdf.value = true
  try {
    const res = await apiService.getRelatorioOrcamento(obraId.value, { download: true })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `orcamento_${obra.value?.id_obra?.replace('/', '_') || obraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    $q.notify({ type: 'positive', message: 'Relatório de orçamento exportado com sucesso!' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar relatório em PDF do orçamento.' })
  } finally {
    exportandoPdf.value = false
  }
}

const podeEditar = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEngenheiro) {
    if (obra.value?.is_vinculado) return true
    const siape = authStore.user?.siape
    if (siape && Array.isArray(obra.value?.engenheiros_detalhes)) {
      return obra.value.engenheiros_detalhes.some(e => String(e.siape) === String(siape))
    }
  }
  return false
})

const itensFolhaCount = computed(() => {
  if (!orcamento.value || !orcamento.value.itens) return 0
  return orcamento.value.itens.filter(i => !i.eh_item_pai).length
})

const itensFiltrados = computed(() => {
  if (!orcamento.value || !orcamento.value.itens) return []
  if (!filtroTexto.value) return orcamento.value.itens
  const q = filtroTexto.value.toLowerCase()
  return orcamento.value.itens.filter(i =>
    (i.codigo && i.codigo.toLowerCase().includes(q)) ||
    (i.descricao && i.descricao.toLowerCase().includes(q)) ||
    (i.codigo_composicao && i.codigo_composicao.toLowerCase().includes(q))
  )
})

// Modais
const modalImportarAberto = ref(false)
const arquivoExcel = ref(null)
const importando = ref(false)
const excluindoOrcamento = ref(false)

const modalReajusteAberto = ref(false)
const formReajuste = reactive({
  percentual: '',
  data_base: '',
})
const salvandoReajuste = ref(false)

const modalEditarItemAberto = ref(false)
const itemEdicao = ref(null)
const salvandoItem = ref(false)

async function carregarObra() {
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da obra.' })
  }
}

async function carregarOrcamento() {
  loading.value = true
  try {
    const res = await apiService.getOrcamento(obraId.value)
    orcamento.value = res.data
  } catch (e) {
    if (e.response?.status === 404) {
      orcamento.value = null
    } else {
      $q.notify({ type: 'negative', message: 'Erro ao carregar orçamento.' })
    }
  } finally {
    loading.value = false
  }
}

function getPaddingPorNivel(codigo) {
  if (!codigo) return '6px'
  const dots = (codigo.match(/\./g) || []).length
  return `${6 + dots * 6}px`
}

function abrirModalImportar() {
  arquivoExcel.value = null
  modalImportarAberto.value = true
}

function confirmarExclusaoOrcamento() {
  if (!orcamento.value) return
  $q.dialog({
    title: 'Excluir Planilha Orçamentária',
    message: 'Tem certeza que deseja excluir toda a planilha orçamentária desta obra? Todos os itens cadastrados serão removidos permanentemente.',
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Sim, Excluir Planilha', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    excluindoOrcamento.value = true
    try {
      await apiService.deleteOrcamento(obraId.value)
      orcamento.value = null
      $q.notify({ type: 'positive', message: 'Planilha orçamentária excluída com sucesso.' })
    } catch (e) {
      const msg = e.response?.data?.detail || 'Erro ao excluir planilha orçamentária.'
      $q.notify({ type: 'negative', message: msg })
    } finally {
      excluindoOrcamento.value = false
    }
  })
}

async function processarEnvioImportacao(substituir = false) {
  importando.value = true
  try {
    const formData = new FormData()
    formData.append('arquivo', arquivoExcel.value)
    if (substituir) {
      formData.append('substituir', 'true')
    }
    await apiService.importarOrcamento(obraId.value, formData, substituir ? { substituir: 'true' } : undefined)
    $q.notify({ type: 'positive', message: 'Orçamento importado com sucesso!' })
    modalImportarAberto.value = false
    await carregarOrcamento()
  } catch (e) {
    const msg = e.response?.data?.detail || e.response?.data?.error || 'Erro ao importar planilha.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    importando.value = false
  }
}

function executarImportacao() {
  if (!arquivoExcel.value) return
  if (orcamento.value) {
    $q.dialog({
      title: 'Confirmar Substituição de Orçamento',
      message: 'A reimportação irá substituir integralmente todos os dados e itens do orçamento existente para esta obra. Deseja prosseguir?',
      cancel: { label: 'Cancelar', flat: true },
      ok: { label: 'Substituir Dados Existentes', color: 'warning', textColor: 'dark' },
      persistent: true,
    }).onOk(() => {
      processarEnvioImportacao(true)
    })
  } else {
    processarEnvioImportacao(false)
  }
}

function abrirModalReajuste() {
  if (!orcamento.value) return
  formReajuste.percentual = orcamento.value.reajuste_percentual ? (Number(orcamento.value.reajuste_percentual) * 100).toFixed(2) : ''
  formReajuste.data_base = orcamento.value.reajuste_data_base || ''
  modalReajusteAberto.value = true
}

async function executarReajuste() {
  salvandoReajuste.value = true
  try {
    const percDecimal = Number(formReajuste.percentual) / 100.0
    const payload = {
      reajuste_percentual: percDecimal.toFixed(4),
      reajuste_data_base: formReajuste.data_base,
    }
    await apiService.configurarReajusteOrcamento(obraId.value, payload)
    $q.notify({ type: 'positive', message: 'Reajuste contratual salvo com sucesso!' })
    modalReajusteAberto.value = false
    await carregarOrcamento()
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.detail || 'Erro ao salvar reajuste contratual.',
    })
  } finally {
    salvandoReajuste.value = false
  }
}

function abrirModalEditarItem(item) {
  itemEdicao.value = { ...item }
  modalEditarItemAberto.value = true
}

async function salvarItemEdicao() {
  if (!itemEdicao.value) return
  salvandoItem.value = true
  try {
    await apiService.updateItemOrcamento(itemEdicao.value.id, {
      codigo: itemEdicao.value.codigo,
      codigo_composicao: itemEdicao.value.codigo_composicao,
      descricao: itemEdicao.value.descricao,
      unidade: itemEdicao.value.unidade,
      quantidade_contratada: itemEdicao.value.quantidade_contratada,
      valor_unitario: itemEdicao.value.valor_unitario,
    })
    $q.notify({ type: 'positive', message: 'Item atualizado com sucesso!' })
    modalEditarItemAberto.value = false
    await carregarOrcamento()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao atualizar item do orçamento.' })
  } finally {
    salvandoItem.value = false
  }
}

function confirmarExclusaoItem(item) {
  $q.dialog({
    title: 'Confirmar Exclusão',
    message: `Deseja realmente excluir o item ${item.codigo} - ${item.descricao}?`,
    cancel: true,
    persistent: true,
  }).onOk(async () => {
    try {
      await apiService.deleteItemOrcamento(item.id)
      $q.notify({ type: 'positive', message: 'Item excluído com sucesso.' })
      await carregarOrcamento()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao excluir item do orçamento.' })
    }
  })
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatNumero(val) {
  if (val === null || val === undefined) return '0'
  return Number(val).toLocaleString('pt-BR', { minimumFractionDigits: 0, maximumFractionDigits: 4 })
}

function formatPercent(val) {
  if (!val) return '0%'
  return `${(Number(val) * 100).toFixed(2)}%`
}

function formatData(dataStr) {
  if (!dataStr) return '-'
  const partes = dataStr.split('-')
  if (partes.length === 3) return `${partes[2]}/${partes[1]}/${partes[0]}`
  return dataStr
}

function formatDataHora(dtStr) {
  if (!dtStr) return '-'
  const d = new Date(dtStr)
  return d.toLocaleDateString('pt-BR')
}

onMounted(async () => {
  await Promise.all([carregarObra(), carregarOrcamento()])
})
</script>

<style scoped>
.table-responsive {
  width: 100%;
  overflow-x: auto;
}

.orcamento-table {
  width: 100%;
  table-layout: auto;
}

.orcamento-table th {
  white-space: nowrap;
  font-size: 11.5px;
  padding: 8px 6px;
  background-color: #f1f5f9;
  letter-spacing: -0.2px;
}

.orcamento-table td {
  padding: 6px 6px;
  font-size: 12.5px;
  vertical-align: middle;
}

.col-item {
  width: 60px;
  min-width: 48px;
  max-width: 65px;
  white-space: nowrap;
}

.col-codigo {
  width: 90px;
  min-width: 80px;
  max-width: 105px;
  white-space: nowrap;
  line-height: 1.2;
}

.col-descricao {
  white-space: normal !important;
  word-break: break-word;
  min-width: 240px;
}

.descricao-wrapper {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.35;
  cursor: pointer;
}

.col-und {
  width: 45px;
  min-width: 40px;
  max-width: 50px;
  white-space: nowrap;
}

.col-qtd {
  width: 75px;
  min-width: 65px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.col-unitario {
  width: 105px;
  min-width: 95px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.col-total {
  width: 115px;
  min-width: 105px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.col-mo, .col-mat {
  width: 80px;
  min-width: 70px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.col-acoes {
  width: 70px;
  min-width: 65px;
  white-space: nowrap;
}

.linha-pai {
  border-top: 2px solid #21376b;
  border-bottom: 2px solid #21376b;
}

.linha-subpai {
  border-top: 1px solid #607d8b;
  border-bottom: 1px solid #607d8b;
}
</style>
