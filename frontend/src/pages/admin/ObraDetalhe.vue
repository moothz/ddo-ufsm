<template>
  <q-page class="q-pa-md q-pa-md-lg" v-if="obra">
    <!-- Header e Ações -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" to="/admin/obras" />
        <div>
          <div class="row items-center q-gutter-sm">
            <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
              [{{ obra.id_obra }}] {{ obra.nome || 'Obra' }}
            </h1>
            <q-chip :color="getStatusColor(obra.status)" text-color="white" dense class="text-weight-bold">
              {{ getStatusLabel(obra.status) }}
            </q-chip>
          </div>
          <div class="text-caption text-grey-7">Contrato: {{ obra.numero_contrato }} | Processo: {{ obra.numero_processo }}</div>
        </div>
      </div>

      <div class="row items-center q-gutter-xs">
        <q-btn
          color="primary"
          icon="dashboard"
          label="Dashboard"
          unelevated
          no-caps
          :to="`/admin/obras/${obra.id}/dashboard`"
        />
        <q-btn
          color="primary"
          icon="menu_book"
          label="Diários"
          unelevated
          no-caps
          :to="`/admin/obras/${obra.id}/diarios`"
        />
        <q-btn
          color="primary"
          icon="payments"
          label="Medições"
          unelevated
          no-caps
          :to="`/admin/obras/${obra.id}/medicoes`"
        />
        <q-btn
          color="primary"
          icon="request_quote"
          label="Orçamento"
          unelevated
          no-caps
          :to="`/admin/obras/${obra.id}/orcamento`"
        />
        <q-btn
          color="primary"
          icon="calendar_month"
          label="Cronograma"
          unelevated
          no-caps
          :to="`/admin/obras/${obra.id}/cronograma`"
        />
        <q-btn
          color="secondary"
          icon="photo_library"
          label="Galeria"
          unelevated
          no-caps
          :to="`/admin/obras/${obra.id}/galeria`"
        />
        <q-btn
          color="grey-8"
          icon="folder"
          label="Documentos"
          unelevated
          no-caps
          :to="`/admin/obras/${obra.id}/documentos`"
        />
        <q-btn
          outline
          color="primary"
          icon="edit"
          label="Editar"
          no-caps
          :to="`/admin/obras/${obra.id}/editar`"
        />
      </div>
    </div>

    <!-- KPIs Rápidos -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-primary text-white full-height">
          <q-card-section>
            <div class="text-caption text-blue-2">
              {{ (obra.aditivos_valor?.length > 0 || obra.reajustes_contratuais?.length > 0) ? 'Valor Atualizado do Contrato' : 'Valor do Contrato' }}
            </div>
            <div class="text-h6 text-weight-bold">{{ formatMoeda(obra.valor_contrato_atualizado ?? obra.valor_contrato) }}</div>
            <div
              v-if="obra.aditivos_valor?.length > 0 || obra.reajustes_contratuais?.length > 0"
              class="text-caption text-blue-2"
              style="font-size: 11px;"
            >
              Original: {{ formatMoeda(obra.valor_contrato) }}
              <span v-if="obra.aditivos_valor?.length > 0">
                • Adit.: {{ Number(obra.total_valor_aditivos) >= 0 ? '+' : '' }}{{ formatMoeda(obra.total_valor_aditivos) }}
              </span>
              <span v-if="obra.reajustes_contratuais?.length > 0">
                • Reaj.: {{ Number(obra.total_reajustes_contratuais) >= 0 ? '+' : '' }}{{ formatMoeda(obra.total_reajustes_contratuais) }}
              </span>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-secondary text-white full-height">
          <q-card-section>
            <div class="text-caption text-blue-1">Quantidade</div>
            <div class="text-h6 text-weight-bold">{{ obra.quantidade ?? obra.area_total }} {{ obra.unidade || 'm²' }}</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-grey-9 text-white full-height">
          <q-card-section>
            <div class="text-caption text-grey-4">Início / Previsão</div>
            <div class="text-subtitle1 text-weight-bold">
              {{ formatData(obra.data_inicio) }} → {{ formatData(obra.previsao_termino) }}
            </div>
            <div v-if="obra.prazo_total_dias !== null && obra.prazo_total_dias !== undefined" class="text-caption text-grey-4" style="font-size: 11px;">
              Prazo: {{ obra.prazo_total_dias }} dias
              <span v-if="obra.total_dias_aditivos > 0">
                ({{ obra.prazo_dias || 0 }} + {{ obra.total_dias_aditivos }} adit.)
              </span>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="card-rounded shadow-1 bg-accent text-white full-height">
          <q-card-section>
            <div class="text-caption text-green-1">Dias Decorridos</div>
            <div class="text-h6 text-weight-bold">{{ obra.dias_de_obra || 0 }} dias</div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Informações Detalhadas e Vínculos -->
    <div class="row q-col-gutter-lg">
      <!-- Coluna Esquerda: Dados do Contrato e Objeto -->
      <div class="col-12 col-md-6">
        <q-card class="card-rounded shadow-1 q-mb-lg">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="description" size="22px" />
              <span>Dados Contratuais e Objeto</span>
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-sm">
            <div>
              <span class="text-weight-bold text-grey-8">Objeto: </span>
              <span>{{ obra.objeto_contratado }}</span>
            </div>
            <div>
              <span class="text-weight-bold text-grey-8">Localização: </span>
              <span>{{ obra.endereco }}</span>
            </div>
            <div class="row q-col-gutter-md q-pt-sm">
              <div class="col-6">
                <span class="text-weight-bold text-grey-8">Prazo Original: </span>
                <span>{{ obra.prazo_dias !== null && obra.prazo_dias !== undefined ? `${obra.prazo_dias} dias` : 'Não definido' }}</span>
              </div>
              <div class="col-6">
                <span class="text-weight-bold text-grey-8">Previsão Original: </span>
                <span>{{ formatData(obra.previsao_termino_original) }}</span>
              </div>
              <div class="col-6">
                <span class="text-weight-bold text-grey-8">Planilhas de Aditivo: </span>
                <span>{{ obra.numero_aditivos }}</span>
              </div>
              <div class="col-6">
                <span class="text-weight-bold text-grey-8">Limiar de Alerta: </span>
                <span>{{ obra.limiar_alerta_dias }} dias sem diário</span>
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Card Histórico de Aditivos e Reajustes Contratuais -->
        <q-card
          v-if="(obra.aditivos_prazo && obra.aditivos_prazo.length > 0) || (obra.aditivos_valor && obra.aditivos_valor.length > 0) || (obra.reajustes_contratuais && obra.reajustes_contratuais.length > 0)"
          class="card-rounded shadow-1 q-mb-lg"
        >
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="history" size="22px" />
              <span>Histórico de Aditivos e Reajustes Contratuais</span>
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="q-gutter-y-md">
            <div v-if="obra.aditivos_prazo && obra.aditivos_prazo.length > 0">
              <div class="text-caption text-weight-bold text-primary q-mb-xs">
                Aditivos de Prazo (+{{ obra.total_dias_aditivos }} dias • Total: {{ obra.prazo_total_dias }} dias)
              </div>
              <q-list bordered separator class="rounded-borders">
                <q-item v-for="(ad, idx) in obra.aditivos_prazo" :key="ad.id || idx" dense>
                  <q-item-section avatar>
                    <q-badge color="primary" text-color="white">#{{ idx + 1 }}</q-badge>
                  </q-item-section>
                  <q-item-section>
                    <q-item-label class="text-weight-medium">+{{ ad.dias }} dia(s)</q-item-label>
                    <q-item-label v-if="ad.descricao" caption>{{ ad.descricao }}</q-item-label>
                  </q-item-section>
                  <q-item-section side>
                    <q-item-label class="text-weight-bold text-primary">
                      {{ ad.nova_previsao_termino ? formatData(ad.nova_previsao_termino) : '—' }}
                    </q-item-label>
                    <q-item-label caption>Nova previsão</q-item-label>
                  </q-item-section>
                </q-item>
              </q-list>
            </div>

            <div v-if="obra.aditivos_valor && obra.aditivos_valor.length > 0">
              <div class="row items-center q-gutter-xs q-mb-xs">
                <span class="text-caption text-weight-bold text-primary">
                  Aditivos de Valor ({{ Number(obra.total_valor_aditivos) >= 0 ? '+' : '' }}{{ formatMoeda(obra.total_valor_aditivos) }})
                </span>
                <q-badge
                  v-if="Number(obra.valor_contrato) > 0"
                  color="blue-1"
                  text-color="primary"
                  class="text-weight-bold q-px-sm"
                >
                  {{ formatPercentual(obra.percentual_aditivos_valor) }} do contrato
                </q-badge>
              </div>
              <q-list bordered separator class="rounded-borders">
                <q-item v-for="(ad, idx) in obra.aditivos_valor" :key="ad.id || idx" dense>
                  <q-item-section avatar>
                    <q-badge color="secondary" text-color="white">#{{ idx + 1 }}</q-badge>
                  </q-item-section>
                  <q-item-section>
                    <q-item-label class="text-weight-medium">
                      {{ Number(ad.valor) >= 0 ? '+' : '' }}{{ formatMoeda(ad.valor) }}
                      <span
                        v-if="Number(obra.valor_contrato) > 0 && ad.percentual_contrato !== undefined"
                        class="text-caption text-primary text-weight-bold q-ml-xs"
                      >
                        ({{ formatPercentual(ad.percentual_contrato) }})
                      </span>
                      <span
                        v-if="obra.reajustes_contratuais && obra.reajustes_contratuais.length > 0 && ad.sequencia"
                        class="text-caption text-grey-6 q-ml-xs"
                      >
                        (Seq. #{{ ad.sequencia }})
                      </span>
                    </q-item-label>
                    <q-item-label v-if="ad.descricao" caption>{{ ad.descricao }}</q-item-label>
                  </q-item-section>
                  <q-item-section side>
                    <q-item-label class="text-weight-bold text-primary">
                      {{ formatMoeda(ad.valor_contrato_atualizado) }}
                    </q-item-label>
                    <q-item-label caption>Valor atualizado</q-item-label>
                  </q-item-section>
                </q-item>
              </q-list>
            </div>

            <div v-if="obra.reajustes_contratuais && obra.reajustes_contratuais.length > 0">
              <div class="row items-center q-gutter-xs q-mb-xs">
                <span class="text-caption text-weight-bold text-primary">
                  Reajustes Contratuais ({{ Number(obra.total_reajustes_contratuais) >= 0 ? '+' : '' }}{{ formatMoeda(obra.total_reajustes_contratuais) }})
                </span>
                <q-badge
                  v-if="Number(obra.valor_contrato) > 0"
                  color="blue-1"
                  text-color="primary"
                  class="text-weight-bold q-px-sm"
                >
                  {{ formatPercentual(obra.percentual_reajustes_contratuais) }} do contrato
                </q-badge>
              </div>
              <q-list bordered separator class="rounded-borders">
                <q-item v-for="(reaj, idx) in obra.reajustes_contratuais" :key="reaj.id || idx" dense>
                  <q-item-section avatar>
                    <q-badge color="accent" text-color="white">#{{ idx + 1 }}</q-badge>
                  </q-item-section>
                  <q-item-section>
                    <q-item-label class="text-weight-medium">
                      {{ Number(reaj.valor) >= 0 ? '+' : '' }}{{ formatMoeda(reaj.valor) }}
                      <span
                        v-if="Number(obra.valor_contrato) > 0 && reaj.percentual_contrato !== undefined"
                        class="text-caption text-primary text-weight-bold q-ml-xs"
                      >
                        ({{ formatPercentual(reaj.percentual_contrato) }})
                      </span>
                      <span
                        v-if="obra.aditivos_valor && obra.aditivos_valor.length > 0 && reaj.sequencia"
                        class="text-caption text-grey-6 q-ml-xs"
                      >
                        (Seq. #{{ reaj.sequencia }})
                      </span>
                    </q-item-label>
                    <q-item-label v-if="reaj.descricao" caption>{{ reaj.descricao }}</q-item-label>
                  </q-item-section>
                  <q-item-section side>
                    <q-item-label class="text-weight-bold text-primary">
                      {{ formatMoeda(reaj.valor_contrato_atualizado) }}
                    </q-item-label>
                    <q-item-label caption>Valor atualizado</q-item-label>
                  </q-item-section>
                </q-item>
              </q-list>
            </div>

            <div
              v-if="(obra.aditivos_valor && obra.aditivos_valor.length > 0) || (obra.reajustes_contratuais && obra.reajustes_contratuais.length > 0)"
              class="row items-center justify-between q-pa-sm bg-grey-1 rounded-borders text-caption"
            >
              <span class="text-grey-8">
                Valor Original: <strong>{{ formatMoeda(obra.valor_contrato) }}</strong>
              </span>
              <span class="text-primary text-weight-bold">
                Valor Real Atualizado: {{ formatMoeda(obra.valor_contrato_atualizado) }}
              </span>
            </div>
          </q-card-section>
        </q-card>

        <!-- Card Empresa Contratada -->
        <q-card class="card-rounded shadow-1">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="business" size="22px" />
              <span>Empresa Executora</span>
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section v-if="obra.empresa_detalhes" class="q-gutter-xs">
            <div class="text-subtitle1 text-weight-bold">{{ obra.empresa_detalhes.razao_social || obra.empresa_detalhes.nome }}</div>
            <div
              v-if="obra.empresa_detalhes.razao_social && obra.empresa_detalhes.nome && obra.empresa_detalhes.nome !== obra.empresa_detalhes.razao_social"
              class="text-caption text-grey-7"
            >
              Nome Fantasia: {{ obra.empresa_detalhes.nome }}
            </div>
            <div class="text-body2 text-grey-8">CNPJ: {{ formatCnpj(obra.empresa_detalhes.cnpj) }}</div>
            <div class="text-body2 text-grey-8" v-if="obra.empresa_detalhes.email">E-mail: {{ obra.empresa_detalhes.email }}</div>
            <div
              v-if="obra.empresa_detalhes.emails_adicionais && obra.empresa_detalhes.emails_adicionais.length > 0"
              class="text-body2 text-grey-8"
            >
              E-mails adicionais: {{ obra.empresa_detalhes.emails_adicionais.join(', ') }}
            </div>
            <q-separator v-if="obra.preposto_nome || obra.preposto_telefone" class="q-my-sm" />
            <div v-if="obra.preposto_nome" class="text-body2 text-grey-8">
              <span class="text-weight-bold">Preposto: </span>{{ obra.preposto_nome }}
            </div>
            <div v-if="obra.preposto_telefone" class="text-body2 text-grey-8">
              <span class="text-weight-bold">Telefone do Preposto: </span>{{ obra.preposto_telefone }}
            </div>
            <div class="q-mt-sm">
              <q-badge :color="obra.empresa_detalhes.ativo ? 'positive' : 'negative'">
                {{ obra.empresa_detalhes.ativo ? 'Empresa Ativa' : 'Empresa Inativa' }}
              </q-badge>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Coluna Direita: Gestor do Contrato e Fiscais Vinculados -->
      <div class="col-12 col-md-6">
        <!-- Card Gestor do Contrato -->
        <q-card class="card-rounded shadow-1 q-mb-md">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="manage_accounts" size="22px" />
              <span>Gestor do Contrato</span>
            </div>
          </q-card-section>
          <q-separator />
          <q-card-section class="q-py-sm">
            <div v-if="obra.gestor_contrato_detalhes" class="row items-center q-gutter-md">
              <q-avatar color="blue-1" text-color="primary" icon="person" />
              <div>
                <div class="text-weight-bold text-dark">{{ toTitleCase(obra.gestor_contrato_detalhes.nome) }}</div>
                <div class="text-caption text-grey-7">
                  {{ obra.gestor_contrato_detalhes.cargo ? `${obra.gestor_contrato_detalhes.cargo} • ` : '' }}Matrícula: {{ obra.gestor_contrato_detalhes.siape }} • {{ obra.gestor_contrato_detalhes.email || 'Sem e-mail' }}
                </div>
              </div>
            </div>
            <div v-else class="text-caption text-grey-6 text-italic">
              Nenhum gestor de contrato designado.
            </div>
          </q-card-section>
        </q-card>

        <!-- Card Fiscais Vinculados -->
        <q-card class="card-rounded shadow-1">
          <q-card-section class="row justify-between items-center">
            <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
              <q-icon name="engineering" size="22px" />
              <span>Fiscais Vinculados</span>
            </div>
            <q-btn
              color="primary"
              icon="person_add"
              label="Vincular"
              dense
              no-caps
              unelevated
              class="q-px-sm"
              @click="abrirModalVincular"
            />
          </q-card-section>
          <q-separator />
          <q-card-section class="q-pa-none">
            <q-list separator v-if="obra.engenheiros_detalhes && obra.engenheiros_detalhes.length > 0">
              <q-item v-for="eng in obra.engenheiros_detalhes" :key="eng.id">
                <q-item-section avatar>
                  <q-avatar color="primary" text-color="white" icon="engineering" />
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-bold">{{ toTitleCase(eng.nome) }}</q-item-label>
                  <q-item-label caption>
                    {{ eng.cargo ? `${eng.cargo} • ` : '' }}Matrícula: {{ eng.siape }} | {{ eng.email || 'Sem e-mail' }}
                  </q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-btn
                    flat
                    round
                    dense
                    color="negative"
                    icon="person_remove"
                    @click="desvincularEngenheiro(eng)"
                  >
                    <q-tooltip>Desvincular Fiscal</q-tooltip>
                  </q-btn>
                </q-item-section>
              </q-item>
            </q-list>

            <div v-else class="text-center text-grey-7 q-pa-lg">
              <q-icon name="group_off" size="48px" color="grey-5" class="q-mb-sm" />
              <div>Nenhum fiscal vinculado a esta obra no momento.</div>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Modal Vincular Engenheiro -->
    <q-dialog v-model="modalVincularAberto">
      <q-card style="width: 520px; max-width: 95vw;" class="card-rounded">
        <q-card-section class="row items-center justify-between">
          <div class="text-subtitle1 text-weight-bold text-primary">Vincular Engenheiro Fiscal</div>
          <q-btn flat round dense icon="close" v-close-popup />
        </q-card-section>
        <q-separator />
        <q-card-section class="q-pa-md">
          <q-select
            v-model="engenheiroSelecionado"
            :options="opcoesEngenheiros"
            label="Selecione o Engenheiro"
            outlined
            dense
            emit-value
            map-options
            use-input
            input-debounce="0"
            @filter="filtrarEngenheiros"
            @popup-hide="resetarFiltro"
            popup-content-style="max-height: 280px;"
            options-dense
            clearable
          >
            <template v-slot:prepend>
              <q-icon name="search" />
            </template>
            <template v-slot:no-option>
              <q-item>
                <q-item-section class="text-grey-7">
                  Nenhum fiscal encontrado
                </q-item-section>
              </q-item>
            </template>
          </q-select>
        </q-card-section>
        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancelar" v-close-popup no-caps />
          <q-btn
            color="primary"
            label="Confirmar Vínculo"
            unelevated
            no-caps
            :loading="vinculando"
            :disable="!engenheiroSelecionado"
            @click="confirmarVinculo"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>

  <q-page v-else class="flex flex-center">
    <q-spinner-dots size="48px" color="primary" />
  </q-page>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'
import { toTitleCase, normalizarTexto } from 'src/utils/formatters'

const $q = useQuasar()
const route = useRoute()
const obra = ref(null)

const modalVincularAberto = ref(false)
const engenheiroSelecionado = ref(null)
const todosEngenheiros = ref([])
const opcoesEngenheiros = ref([])
const vinculando = ref(false)

const engenheirosDisponiveis = computed(() => {
  if (!obra.value || !obra.value.engenheiros_detalhes) return []
  const vinculadosIds = obra.value.engenheiros_detalhes.map(e => e.id)
  return todosEngenheiros.value
    .filter(e => !vinculadosIds.includes(e.id))
    .map(e => {
      const nomeFormatado = toTitleCase(e.nome)
      return {
        label: e.siape ? `${nomeFormatado} (${e.siape})` : nomeFormatado,
        value: e.id,
        nome: nomeFormatado,
        siape: e.siape ? String(e.siape) : '',
      }
    })
})

function filtrarEngenheiros(val, update) {
  update(() => {
    if (!val) {
      opcoesEngenheiros.value = engenheirosDisponiveis.value
      return
    }
    const needle = normalizarTexto(val).trim()
    opcoesEngenheiros.value = engenheirosDisponiveis.value.filter(e =>
      normalizarTexto(e.nome).includes(needle) ||
      (e.siape && e.siape.includes(needle)) ||
      normalizarTexto(e.label).includes(needle)
    )
  })
}

function resetarFiltro() {
  opcoesEngenheiros.value = engenheirosDisponiveis.value
}

async function carregarObra() {
  try {
    const res = await apiService.getObra(route.params.id)
    obra.value = res.data
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar detalhes da obra.' })
  }
}

async function abrirModalVincular() {
  engenheiroSelecionado.value = null
  try {
    const res = await apiService.getEngenheiros({ page_size: 500, todos: 'true' })
    todosEngenheiros.value = res.data.results || res.data
    opcoesEngenheiros.value = engenheirosDisponiveis.value
    modalVincularAberto.value = true
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de engenheiros.' })
  }
}

async function confirmarVinculo() {
  if (!engenheiroSelecionado.value) return
  vinculando.value = true
  try {
    const res = await apiService.vincularEngenheiro(obra.value.id, engenheiroSelecionado.value)
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Engenheiro vinculado com sucesso.' })
    modalVincularAberto.value = false
    await carregarObra()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao vincular engenheiro.' })
  } finally {
    vinculando.value = false
  }
}

function desvincularEngenheiro(eng) {
  $q.dialog({
    title: 'Desvincular Engenheiro',
    message: `Deseja desvincular o fiscal ${toTitleCase(eng.nome)} (${eng.siape}) desta obra?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Desvincular', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      const res = await apiService.desvincularEngenheiro(obra.value.id, eng.id)
      $q.notify({ type: 'positive', message: res.data?.mensagem || 'Engenheiro desvinculado com sucesso.' })
      await carregarObra()
    } catch (e) {
      $q.notify({ type: 'negative', message: 'Erro ao desvincular engenheiro.' })
    }
  })
}

function getStatusLabel(status) {
  const map = {
    ativa: 'Ativa',
    paralisada: 'Paralisada',
    concluida: 'Concluída',
    cancelada: 'Cancelada',
  }
  return map[status] || status
}

function getStatusColor(status) {
  const map = {
    ativa: 'positive',
    paralisada: 'warning',
    concluida: 'secondary',
    cancelada: 'negative',
  }
  return map[status] || 'grey'
}

function formatMoeda(val) {
  if (val === null || val === undefined) return 'R$ 0,00'
  return Number(val).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatPercentual(val) {
  const num = Number(val)
  if (Number.isNaN(num)) return '0,00%'
  return `${num.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`
}

function formatData(dataStr) {
  if (!dataStr) return 'Não definida'
  const partes = dataStr.split('-')
  if (partes.length === 3) return `${partes[2]}/${partes[1]}/${partes[0]}`
  return dataStr
}

function formatCnpj(cnpj) {
  if (!cnpj || cnpj.length !== 14) return cnpj || ''
  return cnpj.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5')
}

onMounted(() => {
  carregarObra()
})
</script>
