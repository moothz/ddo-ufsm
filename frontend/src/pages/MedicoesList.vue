<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Medições de Obra</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <q-btn
          outline
          color="secondary"
          icon="trending_up"
          label="PDF Reajuste"
          no-caps
          :loading="exportandoReajustePdf"
          @click="exportarPdfReajuste"
        />
        <q-btn
          color="secondary"
          icon="picture_as_pdf"
          label="Exportar PDF"
          unelevated
          no-caps
          @click="abrirModalExportar"
        />
        <q-btn-dropdown
          v-if="authStore.isEmpresa"
          split
          color="primary"
          icon="add"
          label="Nova Medição"
          unelevated
          no-caps
          :to="novaMedicaoRoute"
        >
          <q-list>
            <q-item clickable v-close-popup :to="`/empresa/obras/${obraId}/medicoes/nova?tipo=contrato`">
              <q-item-section avatar><q-icon name="engineering" color="primary" /></q-item-section>
              <q-item-section>
                <q-item-label>Medição da Obra (Contrato)</q-item-label>
                <q-item-label caption>Itens do orçamento original</q-item-label>
              </q-item-section>
            </q-item>
            <q-item clickable v-close-popup :to="`/empresa/obras/${obraId}/medicoes/nova?tipo=aditivo`">
              <q-item-section avatar><q-icon name="post_add" color="secondary" /></q-item-section>
              <q-item-section>
                <q-item-label>Medição de Aditivo</q-item-label>
                <q-item-label caption>Itens de uma planilha aditiva</q-item-label>
              </q-item-section>
            </q-item>
            <q-item clickable v-close-popup :to="`/empresa/obras/${obraId}/medicoes/nova?tipo=reajuste`">
              <q-item-section avatar><q-icon name="trending_up" color="amber-10" /></q-item-section>
              <q-item-section>
                <q-item-label>Medição de Reajuste Contratual</q-item-label>
                <q-item-label caption>Nota separada sobre medição base</q-item-label>
              </q-item-section>
            </q-item>
          </q-list>
        </q-btn-dropdown>
        <q-btn
          outline
          color="primary"
          icon="request_quote"
          label="Ver Orçamentos"
          no-caps
          :to="getRotaOrcamento()"
        />
      </div>
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="medicoes" :obra-data="obra" />

    <!-- Abas: Boletins de Medição | Resumo de Quantidades Lado a Lado -->
    <q-card class="card-rounded shadow-1 q-mb-md">
      <q-tabs
        v-model="abaMedicoes"
        dense
        align="left"
        active-color="primary"
        indicator-color="primary"
        no-caps
        @update:model-value="onAbaMedicoesChange"
      >
        <q-tab name="boletins" icon="receipt_long" label="Boletins de Medição" />
        <q-tab name="resumo" icon="view_column" label="Resumo de Quantidades (Lado a Lado)" />
      </q-tabs>
    </q-card>

    <!-- Banner de Alerta de Medição Retornada (Empresa) -->
    <q-banner
      v-if="temMedicaoRetornada && authStore.isEmpresa"
      class="bg-warning text-dark card-rounded q-mb-lg shadow-1"
      rounded
    >
      <template v-slot:avatar>
        <q-icon name="warning" color="dark" size="32px" />
      </template>
      <div class="text-weight-bold text-subtitle1">Atenção: Existem medições devolvidas pela fiscalização!</div>
      <div>
        Uma ou mais medições foram retornadas com apontamentos ou pendências técnicas. Verifique as justificativas e faça as correções necessárias para re-submissão.
      </div>
    </q-banner>

    <template v-if="abaMedicoes === 'boletins'">
    <!-- Filtros e Busca -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section class="q-py-sm">
        <div class="row q-col-gutter-md items-center">
          <div class="col-12 col-sm-5 col-md-4">
            <q-select
              v-model="filtroTipo"
              dense
              outlined
              :options="[
                { label: 'Todos os Tipos', value: null },
                { label: 'Medição da Obra (Contrato)', value: 'contrato' },
                { label: 'Medição de Aditivo', value: 'aditivo' },
                { label: 'Medição de Reajuste', value: 'reajuste' },
              ]"
              emit-value
              map-options
              label="Tipo de Medição"
              @update:model-value="carregarMedicoes"
            />
          </div>
          <div class="col-12 col-sm-4 col-md-3">
            <q-select
              v-model="filtroStatus"
              dense
              outlined
              :options="[
                { label: 'Todos os Status', value: null },
                { label: 'Rascunho', value: 'rascunho' },
                { label: 'Submetida', value: 'submetida' },
                { label: 'Aprovada', value: 'aprovada' },
                { label: 'Retornada', value: 'retornada' },
              ]"
              emit-value
              map-options
              label="Filtrar por Status"
              @update:model-value="carregarMedicoes"
            />
          </div>

          <div class="col-12 col-sm-auto">
            <q-btn
              flat
              dense
              color="grey-7"
              icon="clear"
              label="Limpar Filtros"
              no-caps
              @click="limparFiltros"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Seleção Rápida de Medições (clique para abrir direto) -->
    <q-card v-if="medicoesOrdenadas.length > 0" class="card-rounded shadow-1 q-mb-md">
      <q-card-section class="q-py-sm q-px-md">
        <div class="row items-center q-gutter-xs">
          <div class="row items-center q-gutter-xs q-mr-sm">
            <q-icon name="receipt_long" color="primary" size="18px" />
            <span class="text-caption text-weight-bold text-primary">Abrir medição:</span>
          </div>
          <q-btn
            v-for="m in medicoesOrdenadas"
            :key="m.id"
            outline
            dense
            no-caps
            size="sm"
            color="primary"
            :to="getRotaDetalhe(m)"
            class="q-px-sm medicao-quick-btn"
          >
            <span
              class="status-dot q-mr-xs"
              :class="`bg-${getStatusColor(m.status)}`"
            />
            <span class="text-weight-bold">Medição {{ m.numero }}</span>
            <span v-if="getTipoSufixo(m)" class="q-ml-xs text-caption" style="opacity: 0.85;">
              ({{ getTipoSufixo(m) }})
            </span>
            <q-tooltip>
              <div class="text-weight-bold">
                Medição #{{ String(m.numero).padStart(2, '0') }} — {{ getTipoLabel(m) }}
              </div>
              <div>
                Status: {{ m.status_display || m.status }} | Valor: {{ formatMoeda(m.valor_total) }}
              </div>
              <div v-if="m.data_inicio && m.data_fim">
                Período: {{ formatData(m.data_inicio) }} a {{ formatData(m.data_fim) }}
              </div>
              <div class="text-italic q-mt-xs">Clique para abrir esta medição</div>
            </q-tooltip>
          </q-btn>
        </div>
      </q-card-section>
    </q-card>

    <!-- Tabela de Medições -->
    <q-card class="card-rounded shadow-1">
      <q-table
        :rows="medicoes"
        :columns="colunas"
        row-key="id"
        :loading="loading"
        flat
        no-data-label="Nenhuma medição cadastrada nesta obra."
      >
        <!-- Custom Slot: Número -->
        <template v-slot:body-cell-numero="props">
          <q-td :props="props">
            <div class="row items-center q-gutter-xs">
              <span class="text-weight-bold text-primary">#{{ props.row.numero }}</span>
              <q-badge v-if="props.row.flag_retorno" color="negative" dense>
                Retornada
              </q-badge>
            </div>
          </q-td>
        </template>

        <!-- Custom Slot: Tipo / Planilha -->
        <template v-slot:body-cell-tipo_medicao="props">
          <q-td :props="props">
            <q-badge
              :color="getTipoColor(props.row.tipo_medicao)"
              :text-color="props.row.tipo_medicao === 'reajuste' ? 'dark' : 'white'"
              class="text-weight-bold"
            >
              {{ getTipoLabel(props.row) }}
            </q-badge>
            <div v-if="props.row.descricao_referencia" class="text-caption text-grey-7 q-mt-xs">
              {{ props.row.descricao_referencia }}
            </div>
          </q-td>
        </template>

        <!-- Custom Slot: Período -->
        <template v-slot:body-cell-periodo="props">
          <q-td :props="props">
            <span v-if="props.row.data_inicio && props.row.data_fim">
              {{ formatData(props.row.data_inicio) }} a {{ formatData(props.row.data_fim) }}
            </span>
            <span v-else class="text-grey-5">—</span>
          </q-td>
        </template>

        <!-- Custom Slot: Status -->
        <template v-slot:body-cell-status="props">
          <q-td :props="props">
            <q-chip
              :color="getStatusColor(props.row.status)"
              text-color="white"
              dense
              class="text-weight-bold"
            >
              {{ props.row.status_display || props.row.status }}
            </q-chip>
          </q-td>
        </template>

        <!-- Custom Slot: Valor Total -->
        <template v-slot:body-cell-valor_total="props">
          <q-td :props="props" class="text-right">
            <div class="text-weight-bold text-primary">
              {{ formatMoeda(props.row.valor_total) }}
            </div>
            <div v-if="props.row.percentual_obra !== undefined" class="text-caption text-grey-7">
              {{ formatPercentual(props.row.percentual_obra) }} da obra
            </div>
          </q-td>
        </template>

        <!-- Custom Slot: Datas -->
        <template v-slot:body-cell-data_criacao="props">
          <q-td :props="props">
            {{ formatData(props.row.data_criacao) }}
          </q-td>
        </template>

        <template v-slot:body-cell-data_aprovacao="props">
          <q-td :props="props">
            <span v-if="props.row.data_aprovacao">
              {{ formatData(props.row.data_aprovacao) }}
              <span class="text-caption text-grey-6" v-if="props.row.aprovada_por_nome">
                ({{ props.row.aprovada_por_nome }})
              </span>
            </span>
            <span v-else class="text-grey-5">—</span>
          </q-td>
        </template>

        <!-- Custom Slot: Ações -->
        <template v-slot:body-cell-acoes="props">
          <q-td :props="props" class="text-right">
            <div class="row items-center justify-end q-gutter-xs">
              <q-btn
                flat
                dense
                round
                color="secondary"
                icon="picture_as_pdf"
                @click="exportarMedicaoUnica(props.row)"
              >
                <q-tooltip>Exportar PDF Desta Medição</q-tooltip>
              </q-btn>

              <q-btn
                flat
                dense
                round
                color="primary"
                icon="visibility"
                :to="getRotaDetalhe(props.row)"
              >
                <q-tooltip>Ver Detalhes</q-tooltip>
              </q-btn>

              <q-btn
                v-if="authStore.isEmpresa && ['rascunho', 'retornada'].includes(props.row.status)"
                flat
                dense
                round
                color="secondary"
                icon="edit"
                :to="`/empresa/obras/${obraId}/medicoes/${props.row.id}/editar`"
              >
                <q-tooltip>Editar Medição</q-tooltip>
              </q-btn>
            </div>
          </q-td>
        </template>
      </q-table>
    </q-card>
    </template>

    <!-- Aba Resumo de Quantidades (Todas as Medições Lado a Lado) -->
    <template v-else>
      <q-card class="card-rounded shadow-1">
        <q-card-section class="row items-center justify-between q-col-gutter-sm">
          <div class="row items-center q-gutter-sm">
            <q-icon name="view_column" color="primary" size="22px" />
            <span class="text-subtitle1 text-weight-bold text-primary">
              Resumo de Quantidades por Medição — {{ resumoQuantidades?.orcamento_titulo || 'Orçamento Original' }}
            </span>
          </div>
          <div class="row items-center q-gutter-sm">
            <q-select
              v-if="orcamentosOptions.length > 1"
              v-model="orcamentoResumoId"
              :options="orcamentosOptions"
              emit-value
              map-options
              dense
              outlined
              label="Planilha"
              style="min-width: 200px;"
              @update:model-value="carregarResumoQuantidades"
            />
            <q-input
              v-model="buscaResumo"
              dense
              outlined
              clearable
              placeholder="Filtrar item..."
              style="min-width: 200px;"
            >
              <template v-slot:prepend><q-icon name="search" size="18px" /></template>
            </q-input>
          </div>
        </q-card-section>
        <q-separator />

        <q-card-section class="q-pa-none">
          <div v-if="loadingResumo" class="text-center q-py-xl">
            <q-spinner-dots size="48px" color="primary" />
          </div>
          <div v-else-if="!resumoQuantidades || !resumoQuantidades.itens?.length" class="text-center text-grey-6 q-py-xl">
            Nenhum item orçamentário disponível nesta planilha.
          </div>
          <div v-else class="q-pa-sm overflow-auto">
            <table class="tabela-resumo-qtd full-width">
              <thead>
                <tr>
                  <th style="min-width: 58px;">Item</th>
                  <th style="min-width: 72px;" class="text-center">Código</th>
                  <th style="min-width: 250px;">Descrição</th>
                  <th style="min-width: 48px;" class="text-center">Und.</th>
                  <th style="min-width: 84px;" class="text-right">Quant. Contr.</th>
                  <th
                    v-for="mc in resumoQuantidades.medicoes"
                    :key="mc.id"
                    class="text-right cursor-pointer"
                    style="min-width: 86px;"
                    @click="router.push(getRotaDetalhe(mc))"
                  >
                    <div>{{ mc.label }}</div>
                    <div class="text-weight-regular" style="font-size: 10px; opacity: 0.85;">{{ mc.status_display }}</div>
                  </th>
                  <th style="min-width: 90px;" class="text-right">Total Aprov.</th>
                  <th style="min-width: 72px;" class="text-right">% Aprov.</th>
                  <th style="min-width: 86px;" class="text-right">Saldo Qtd.</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="it in itensResumoFiltrados"
                  :key="it.id"
                  :class="{
                    'linha-grupo': it.eh_item_pai,
                    'linha-acima': !it.eh_item_pai && it.acima_contratado
                  }"
                >
                  <td class="text-weight-bold nowrap">{{ it.codigo }}</td>
                  <td class="text-center text-caption">{{ it.eh_item_pai ? '' : it.codigo_composicao }}</td>
                  <td>
                    {{ it.descricao }}
                    <q-badge v-if="!it.eh_item_pai && it.acima_contratado" color="negative" dense class="q-ml-xs">
                      Acima do contratado
                    </q-badge>
                  </td>
                  <td class="text-center">{{ it.eh_item_pai ? '' : it.unidade }}</td>
                  <td class="text-right nowrap">{{ it.eh_item_pai ? '' : formatQtd(it.quantidade_contratada) }}</td>
                  <td
                    v-for="mc in resumoQuantidades.medicoes"
                    :key="mc.id"
                    class="text-right nowrap"
                    :class="(!it.eh_item_pai && (it.quantidades_por_medicao?.[String(mc.id)] || 0) > 0) ? 'text-primary text-weight-bold cell-medida' : 'text-grey-5'"
                  >
                    {{ it.eh_item_pai ? '' : formatQtd(it.quantidades_por_medicao?.[String(mc.id)] || 0) }}
                  </td>
                  <td class="text-right text-weight-bold nowrap">
                    {{ it.eh_item_pai ? '' : formatQtd(it.total_medido_aprovado) }}
                  </td>
                  <td class="text-right nowrap">
                    {{ it.eh_item_pai ? '' : formatPercentual(it.pct_acumulado) }}
                  </td>
                  <td class="text-right nowrap" :class="it.acima_contratado ? 'text-negative text-weight-bold' : ''">
                    {{ it.eh_item_pai ? '' : formatQtd(it.saldo_quantidade) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </q-card-section>
      </q-card>
    </template>

    <!-- Modal Seleção de Medições para Exportação em PDF -->
    <q-dialog v-model="modalExportarAberto">
      <q-card style="min-width: 480px; max-width: 600px;" class="card-rounded">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
            <q-icon name="picture_as_pdf" color="secondary" size="24px" />
            <span>Exportar Relatório de Medições</span>
          </div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />

        <q-card-section>
          <div class="text-body2 text-grey-8 q-mb-md">
            Selecione quais medições devem estar presentes na exportação do relatório PDF:
          </div>

          <div class="row items-center q-gutter-sm q-mb-md">
            <q-btn
              outline
              dense
              size="sm"
              color="primary"
              label="Marcar Todas"
              icon="done_all"
              no-caps
              @click="marcarTodasMedicoes"
            />
            <q-btn
              outline
              dense
              size="sm"
              color="grey-7"
              label="Desmarcar Todas"
              icon="remove_done"
              no-caps
              @click="desmarcarTodasMedicoes"
            />
            <q-space />
            <span class="text-caption text-grey-7">
              {{ medicoesSelecionadasIds.length }} de {{ medicoes.length }} selecionada(s)
            </span>
          </div>

          <q-scroll-area style="height: 240px;" class="bg-grey-1 rounded-borders q-pa-sm border">
            <div v-if="medicoes.length === 0" class="text-center text-grey-6 q-pa-md">
              Nenhuma medição disponível para exportação.
            </div>
            <q-list separator v-else>
              <q-item
                v-for="m in medicoes"
                :key="m.id"
                clickable
                @click="toggleMedicaoSelecao(m.id)"
                class="q-py-xs"
              >
                <q-item-section side>
                  <q-checkbox
                    :model-value="medicoesSelecionadasIds.includes(m.id)"
                    @update:model-value="toggleMedicaoSelecao(m.id)"
                  />
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-bold text-primary">
                    #{{ m.numero }} — Lançada em {{ formatData(m.data_criacao) }}
                  </q-item-label>
                  <q-item-label caption>
                    <span v-if="m.data_inicio && m.data_fim">
                      Período: {{ formatData(m.data_inicio) }} a {{ formatData(m.data_fim) }} |
                    </span>
                    Valor: {{ formatMoeda(m.valor_total) }}
                  </q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-badge :color="getStatusColor(m.status)" dense>
                    {{ m.status_display || m.status }}
                  </q-badge>
                </q-item-section>
              </q-item>
            </q-list>
          </q-scroll-area>
        </q-card-section>

        <q-separator />
        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="secondary"
            icon="download"
            label="Baixar Relatório PDF"
            unelevated
            no-caps
            :loading="exportandoPdf"
            :disable="medicoesSelecionadasIds.length === 0"
            @click="confirmarExportacaoPdf"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import apiService from 'src/services/api'
import ObraTabNav from 'src/components/ObraTabNav.vue'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const obraId = computed(() => route.params.id || route.params.obraId)
const obra = ref(null)
const medicoes = ref([])
const loading = ref(false)
const exportandoPdf = ref(false)
const exportandoReajustePdf = ref(false)
const filtroStatus = ref(null)
const filtroTipo = ref(null)

const abaMedicoes = ref('boletins')
const orcamentosObra = ref([])
const orcamentoResumoId = ref(null)
const resumoQuantidades = ref(null)
const loadingResumo = ref(false)
const buscaResumo = ref('')

const orcamentosOptions = computed(() =>
  orcamentosObra.value.map(o => ({
    label: o.titulo_exibicao || (o.tipo === 'aditivo' ? `Aditivo ${o.numero_aditivo}` : 'Orçamento Original'),
    value: o.id,
  }))
)

const itensResumoFiltrados = computed(() => {
  const lista = resumoQuantidades.value?.itens || []
  const termo = (buscaResumo.value || '').trim().toLowerCase()
  if (!termo) return lista
  return lista.filter(it =>
    String(it.codigo || '').toLowerCase().includes(termo) ||
    String(it.codigo_composicao || '').toLowerCase().includes(termo) ||
    String(it.descricao || '').toLowerCase().includes(termo)
  )
})

function formatQtd(val) {
  const num = Number(val)
  if (!num || isNaN(num)) return '0'
  return Number(num.toFixed(4)).toLocaleString('pt-BR', { maximumFractionDigits: 4 })
}

async function onAbaMedicoesChange(novaAba) {
  if (novaAba === 'resumo' && !resumoQuantidades.value) {
    await carregarOrcamentosEResumo()
  }
}

async function carregarOrcamentosEResumo() {
  if (!obraId.value) return
  try {
    const resOrcs = await apiService.getOrcamentos(obraId.value)
    orcamentosObra.value = Array.isArray(resOrcs.data) ? resOrcs.data : []
    if (!orcamentoResumoId.value && orcamentosObra.value.length > 0) {
      const orig = orcamentosObra.value.find(o => o.tipo === 'original') || orcamentosObra.value[0]
      orcamentoResumoId.value = orig.id
    }
  } catch {
    orcamentosObra.value = []
  }
  await carregarResumoQuantidades()
}

async function carregarResumoQuantidades() {
  if (!obraId.value) return
  loadingResumo.value = true
  try {
    const params = { obra: obraId.value }
    if (orcamentoResumoId.value) params.orcamento_id = orcamentoResumoId.value
    const res = await apiService.getResumoQuantidadesMedicoes(params)
    resumoQuantidades.value = res.data
  } catch {
    resumoQuantidades.value = null
  } finally {
    loadingResumo.value = false
  }
}

const novaMedicaoRoute = computed(() => {
  const tipo = filtroTipo.value || 'contrato'
  return `/empresa/obras/${obraId.value}/medicoes/nova?tipo=${tipo}`
})

const modalExportarAberto = ref(false)
const medicoesSelecionadasIds = ref([])

const colunas = [
  { name: 'numero', label: 'Nº Medição', field: 'numero', align: 'left', sortable: true },
  { name: 'tipo_medicao', label: 'Tipo / Planilha', field: 'tipo_medicao', align: 'left', sortable: true },
  { name: 'periodo', label: 'Período', field: 'periodo', align: 'left' },
  { name: 'data_criacao', label: 'Data de Lançamento', field: 'data_criacao', align: 'left', sortable: true },
  { name: 'valor_total', label: 'Valor Total Medido', field: 'valor_total', align: 'right', sortable: true },
  { name: 'status', label: 'Status', field: 'status', align: 'center', sortable: true },
  { name: 'data_aprovacao', label: 'Data de Aprovação', field: 'data_aprovacao', align: 'left' },
  { name: 'acoes', label: 'Ações', align: 'right' },
]

const temMedicaoRetornada = computed(() => {
  return medicoes.value.some(m => m.flag_retorno || m.status === 'retornada')
})

const TIPO_ORDER = { contrato: 0, aditivo: 1, reajuste: 2 }

const medicoesOrdenadas = computed(() => {
  return [...medicoes.value].sort((a, b) => {
    const numDiff = (Number(a.numero) || 0) - (Number(b.numero) || 0)
    if (numDiff !== 0) return numDiff
    const tipoDiff = (TIPO_ORDER[a.tipo_medicao] ?? 9) - (TIPO_ORDER[b.tipo_medicao] ?? 9)
    if (tipoDiff !== 0) return tipoDiff
    return (Number(a.id) || 0) - (Number(b.id) || 0)
  })
})

function getTipoSufixo(row) {
  if (row.tipo_medicao === 'reajuste') return 'Reajuste'
  if (row.tipo_medicao === 'aditivo') return `Aditivo ${row.orcamento_numero_aditivo || ''}`.trim()
  return ''
}

function abrirModalExportar() {
  medicoesSelecionadasIds.value = medicoes.value.map(m => m.id)
  modalExportarAberto.value = true
}

function marcarTodasMedicoes() {
  medicoesSelecionadasIds.value = medicoes.value.map(m => m.id)
}

function desmarcarTodasMedicoes() {
  medicoesSelecionadasIds.value = []
}

function toggleMedicaoSelecao(id) {
  const idx = medicoesSelecionadasIds.value.indexOf(id)
  if (idx > -1) {
    medicoesSelecionadasIds.value.splice(idx, 1)
  } else {
    medicoesSelecionadasIds.value.push(id)
  }
}

async function confirmarExportacaoPdf() {
  if (!obraId.value || medicoesSelecionadasIds.value.length === 0) return
  exportandoPdf.value = true
  try {
    const params = {
      medicoes_ids: medicoesSelecionadasIds.value.join(','),
      download: true,
    }
    const res = await apiService.getRelatorioMedicoes(obraId.value, params)
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `resumo_medicoes_${obra.value?.id_obra?.replace('/', '_') || obraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    modalExportarAberto.value = false
    $q.notify({ type: 'positive', message: 'Relatório de medições gerado com sucesso!' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar relatório em PDF das medições.' })
  } finally {
    exportandoPdf.value = false
  }
}

async function exportarPdfReajuste() {
  if (!obraId.value) return
  exportandoReajustePdf.value = true
  try {
    const res = await apiService.getRelatorioReajuste(obraId.value, { download: true })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `reajuste_${obra.value?.id_obra?.replace('/', '_') || obraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    $q.notify({ type: 'positive', message: 'Demonstrativo de reajustes exportado com sucesso!' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar PDF do reajuste.' })
  } finally {
    exportandoReajustePdf.value = false
  }
}

async function exportarMedicaoUnica(medicao) {
  if (!obraId.value || !medicao) return
  try {
    const res = await apiService.getRelatorioMedicoes(obraId.value, {
      medicao_id: medicao.id,
      download: true,
    })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const prefix = medicao.tipo_medicao === 'reajuste'
      ? 'reajuste_medicao_'
      : (medicao.tipo_medicao === 'aditivo' ? 'aditivo_medicao_' : 'medicao_')
    link.setAttribute('download', `${prefix}${medicao.numero}_${obra.value?.id_obra?.replace('/', '_') || obraId.value}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    $q.notify({ type: 'positive', message: `Relatório da Medição #${medicao.numero} exportado com sucesso!` })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar relatório da medição.' })
  }
}

async function carregarObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getObra(obraId.value)
    obra.value = res.data
  } catch (err) {
    console.error(err)
  }
}

async function carregarMedicoes() {
  if (!obraId.value) return
  loading.value = true
  try {
    const params = { obra: obraId.value }
    if (filtroStatus.value) params.status = filtroStatus.value
    if (filtroTipo.value) params.tipo_medicao = filtroTipo.value

    const res = await apiService.getMedicoes(params)
    medicoes.value = res.data.results || res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de medições.' })
  } finally {
    loading.value = false
  }
}

function limparFiltros() {
  filtroStatus.value = null
  filtroTipo.value = null
  carregarMedicoes()
}

function getTipoColor(tipo) {
  if (tipo === 'aditivo') return 'secondary'
  if (tipo === 'reajuste') return 'amber-8'
  return 'primary'
}

function getTipoLabel(row) {
  if (row.tipo_medicao === 'aditivo') {
    return row.orcamento_titulo || `Aditivo ${String(row.orcamento_numero_aditivo || 1).padStart(2, '0')}`
  }
  if (row.tipo_medicao === 'reajuste') {
    return 'Reajuste Contratual'
  }
  return 'Contrato Original'
}

function getStatusColor(status) {
  const map = {
    rascunho: 'grey-7',
    submetida: 'secondary',
    aprovada: 'accent',
    retornada: 'negative',
  }
  return map[status] || 'grey'
}

function getRotaDetalhe(medicao) {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/medicoes/${medicao.id}`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${obraId.value}/medicoes/${medicao.id}`
  return `/empresa/obras/${obraId.value}/medicoes/${medicao.id}`
}

function getRotaOrcamento() {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/orcamento`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${obraId.value}/orcamento`
  return `/empresa/obras/${obraId.value}/orcamento`
}

function voltar() {
  if (authStore.isProinfra) router.push(`/admin/obras/${obraId.value}`)
  else if (authStore.isEngenheiro) router.push('/engenheiro/obras')
  else router.push('/empresa/obras')
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatPercentual(val) {
  const num = Number(val) || 0
  return `${num.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`
}

function formatData(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleDateString('pt-BR')
}

onMounted(async () => {
  await carregarObra()
  await carregarMedicoes()
})
</script>

<style scoped>
.tabela-resumo-qtd {
  border-collapse: collapse;
  font-size: 12px;
}
.tabela-resumo-qtd th,
.tabela-resumo-qtd td {
  border: 1px solid #d9e1ec;
  padding: 5px 7px;
}
.tabela-resumo-qtd thead th {
  background-color: var(--q-primary);
  color: #ffffff;
  font-weight: 700;
}
.linha-grupo td {
  background-color: #dbe7f5;
  color: var(--q-primary);
  font-weight: 700;
}
.linha-acima td {
  background-color: #fee2e2 !important;
}
.cell-medida {
  background-color: #fff9c4;
}
.nowrap {
  white-space: nowrap;
}
.medicao-quick-btn {
  border-radius: 6px;
}
.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
</style>
