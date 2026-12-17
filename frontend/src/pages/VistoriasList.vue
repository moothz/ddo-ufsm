<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Vistorias Técnicas</h1>
          <div class="text-caption text-grey-7" v-if="obra">
            [{{ obra.id_obra }}] {{ obra.nome || obra.objeto_contratado }}
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm">
        <q-btn
          v-if="podeCadastrarVistoria"
          color="negative"
          icon="report_problem"
          label="Reportar problema em obra"
          unelevated
          no-caps
          @click="abrirModalProblema"
        />
        <q-btn
          v-if="podeCadastrarVistoria"
          color="primary"
          icon="add"
          label="Nova Vistoria"
          unelevated
          no-caps
          :to="getRotaNovaVistoria()"
        />
        <q-btn
          outline
          color="primary"
          icon="photo_library"
          label="Galeria da Obra"
          no-caps
          :to="getRotaGaleria()"
        />
      </div>
    </div>

    <ObraTabNav :obra-id="obraId" active-tab="vistorias" :obra-data="obra" />

    <!-- Problemas Urgentes Reportados em Obra -->
    <q-card v-if="problemasObra.length > 0" class="card-rounded shadow-1 q-mb-lg border-left-problema">
      <q-card-section class="row items-center justify-between q-py-sm bg-red-1">
        <div class="row items-center q-gutter-sm text-negative text-weight-bold">
          <q-icon name="report_problem" size="22px" />
          <span>Problemas Reportados em Obra ({{ problemasObra.length }})</span>
        </div>
      </q-card-section>
      <q-separator />
      <q-list separator>
        <q-item v-for="prob in problemasObra" :key="prob.id" class="q-py-sm">
          <q-item-section>
            <div class="row items-center justify-between q-mb-xs">
              <span class="text-caption text-weight-bold text-negative">
                Reportado por {{ prob.reportado_por_nome }}
              </span>
              <span class="text-caption text-grey-6">{{ formatDataHora(prob.criado_em) }}</span>
            </div>
            <div class="text-body2 text-grey-9" style="white-space: pre-wrap;">{{ prob.descricao }}</div>
          </q-item-section>
        </q-item>
      </q-list>
    </q-card>

    <!-- Lista / Timeline de Vistorias -->
    <div v-if="loading" class="text-center q-py-xl">
      <q-spinner-dots size="48px" color="primary" />
    </div>

    <div v-else-if="vistorias.length === 0" class="text-center q-py-xl">
      <q-icon name="assignment_turned_in" size="64px" color="grey-4" />
      <div class="text-h6 text-grey-6 q-mt-md">Nenhuma vistoria técnica registrada nesta obra</div>
      <div class="text-caption text-grey-5">
        As vistorias realizadas pela fiscalização técnica serão listadas aqui.
      </div>
    </div>

    <div v-else class="q-gutter-y-md">
      <q-card
        v-for="vistoria in vistorias"
        :key="vistoria.id"
        class="card-rounded shadow-1"
        :class="{ 'border-left-pre-medicao': vistoria.tipo === 'pre_medicao' }"
      >
        <q-card-section>
          <!-- Topo do Card -->
          <div class="row items-center justify-between q-mb-sm">
            <div class="row items-center q-gutter-xs">
              <q-chip
                dense
                size="sm"
                :color="vistoria.tipo === 'pre_medicao' ? 'indigo-1' : 'blue-1'"
                :text-color="vistoria.tipo === 'pre_medicao' ? 'indigo-9' : 'primary'"
                class="text-weight-bold"
              >
                {{ vistoria.tipo_display || (vistoria.tipo === 'pre_medicao' ? 'Pré-Medição' : 'Ordinária') }}
              </q-chip>

              <!-- Status Pré-Medição -->
              <template v-if="vistoria.tipo === 'pre_medicao'">
                <q-chip
                  v-if="vistoria.status === 'concluida'"
                  dense
                  size="sm"
                  color="positive"
                  text-color="white"
                  icon="check_circle"
                >
                  Concluída (Liberada p/ Aprovação)
                </q-chip>
                <q-chip
                  v-else
                  dense
                  size="sm"
                  color="warning"
                  text-color="dark"
                  icon="hourglass_top"
                >
                  Aguardando Pareceres ({{ vistoria.pareceres ? vistoria.pareceres.length : 0 }}/{{ (vistoria.pareceres?.length || 0) + (vistoria.fiscais_pendentes?.length || 0) }})
                </q-chip>

                <q-chip
                  v-for="medVinc in (vistoria.medicoes_vinculadas || [])"
                  :key="medVinc.id"
                  clickable
                  dense
                  size="sm"
                  color="blue-1"
                  text-color="primary"
                  icon="link"
                  :removable="podeVincularMedicao && medVinc.status !== 'aprovada'"
                  @click="irParaMedicao(medVinc.id)"
                  @remove="confirmarDesvincularMedicaoIndividual(vistoria, medVinc)"
                >
                  Medição #{{ String(medVinc.numero).padStart(2, '0') }} — {{ medVinc.orcamento_titulo }}
                  <span v-if="medVinc.status_display" class="q-ml-xs text-weight-regular">
                    ({{ medVinc.status_display }})
                  </span>
                  <q-tooltip>Abrir Medição #{{ medVinc.numero }} ({{ medVinc.orcamento_titulo }})</q-tooltip>
                </q-chip>
              </template>

              <div class="row items-center q-gutter-xs q-ml-sm">
                <q-icon name="engineering" size="20px" color="primary" />
                <span class="text-subtitle2 text-weight-bold text-grey-9">
                  {{ vistoria.engenheiro_nome || 'Fiscal Responsável' }}
                </span>
                <span class="text-caption text-grey-6" v-if="vistoria.engenheiro_siape">
                  (Matrícula: {{ vistoria.engenheiro_siape }})
                </span>
              </div>
            </div>

            <div class="row items-center q-gutter-sm">
              <div class="text-caption text-grey-7">
                {{ formatDataHora(vistoria.data_vistoria) }}
              </div>
              <q-btn
                flat
                dense
                round
                color="secondary"
                icon="picture_as_pdf"
                @click="exportarPdfVistoria(vistoria)"
              >
                <q-tooltip>Exportar Relatório PDF da Vistoria</q-tooltip>
              </q-btn>
            </div>
          </div>

          <!-- Condições Climáticas da Vistoria -->
          <div v-if="vistoria.clima && vistoria.clima.length > 0" class="row items-center q-gutter-xs q-mb-md">
            <span class="text-caption text-grey-7 q-mr-xs">Clima:</span>
            <q-chip
              v-for="c in vistoria.clima"
              :key="c"
              dense
              size="sm"
              color="blue-1"
              text-color="primary"
              icon="wb_sunny"
            >
              {{ c }}
            </q-chip>
          </div>

          <!-- Descrição Geral (ou Vistoria Ordinária) -->
          <div v-if="vistoria.descricao" class="text-body1 text-grey-9 q-mb-md" style="white-space: pre-wrap;">
            {{ vistoria.descricao }}
          </div>

          <!-- Pareceres dos Fiscais (quando tipo = pre_medicao) -->
          <div v-if="vistoria.tipo === 'pre_medicao'" class="q-my-md bg-grey-1 q-pa-md card-rounded">
            <div class="row items-center justify-between q-gutter-y-xs q-mb-sm">
              <div class="text-subtitle2 text-weight-bold text-primary row items-center q-gutter-xs">
                <q-icon name="rate_review" size="18px" />
                <span>Pareceres Técnicos dos Fiscais da Obra</span>
              </div>

              <div class="row items-center q-gutter-xs">
                <!-- Botão para registrar meu parecer se o fiscal ainda não registrou -->
                <q-btn
                  v-if="podeRegistrarMeuParecer(vistoria)"
                  color="primary"
                  size="sm"
                  icon="edit_note"
                  label="Registrar Meu Parecer"
                  unelevated
                  no-caps
                  @click="abrirModalParecer(vistoria)"
                />
                <q-btn
                  v-if="podeVincularMedicao"
                  outline
                  color="primary"
                  size="sm"
                  icon="add_link"
                  :label="(vistoria.medicoes_vinculadas?.length > 0) ? 'Vincular Mais Boletins' : 'Vincular a Boletim'"
                  no-caps
                  @click="abrirModalVincularMedicao(vistoria)"
                />
              </div>
            </div>

            <!-- Fiscais que faltam preencher -->
            <div v-if="vistoria.fiscais_pendentes && vistoria.fiscais_pendentes.length > 0" class="q-mb-sm">
              <span class="text-caption text-warning text-weight-bold">
                Aguardando parecer de:
              </span>
              <q-chip
                v-for="pend in vistoria.fiscais_pendentes"
                :key="pend.id"
                dense
                size="xs"
                color="amber-1"
                text-color="brown"
                icon="schedule"
              >
                {{ pend.nome }} ({{ pend.cargo || 'Fiscal' }})
              </q-chip>
            </div>

            <!-- Lista de Pareceres já Registrados -->
            <div v-if="vistoria.pareceres && vistoria.pareceres.length > 0" class="q-gutter-y-sm">
              <q-card
                v-for="par in vistoria.pareceres"
                :key="par.id"
                bordered
                flat
                class="bg-white q-pa-sm"
              >
                <div class="row items-center justify-between q-mb-xs">
                  <div class="row items-center q-gutter-xs">
                    <q-icon name="check_circle" size="16px" color="positive" />
                    <span class="text-subtitle2 text-weight-bold text-grey-9">{{ par.engenheiro_nome }}</span>
                    <span class="text-caption text-grey-6">({{ par.engenheiro_cargo || 'Fiscal' }} - Matrícula: {{ par.engenheiro_siape }})</span>
                  </div>
                  <div class="text-caption text-grey-5">{{ formatDataHora(par.criado_em) }}</div>
                </div>
                <div class="text-body2 text-grey-8" style="white-space: pre-wrap;">{{ par.descricao }}</div>
              </q-card>
            </div>
            <div v-else class="text-caption text-grey-6 italic">
              Nenhum parecer cadastrado nesta vistoria.
            </div>
          </div>

          <!-- Galeria de Fotos Anexas -->
          <div v-if="vistoria.fotos && vistoria.fotos.length > 0" class="q-mt-md">
            <div class="text-caption text-weight-bold text-grey-8 q-mb-xs">
              Registros Fotográficos ({{ vistoria.fotos.length }} fotos):
            </div>
            <div class="row q-col-gutter-sm">
              <div
                v-for="(foto, index) in vistoria.fotos"
                :key="foto.id"
                class="col-6 col-sm-4 col-md-3 col-lg-2"
              >
                <q-img
                  :src="foto.arquivo_url || foto.arquivo"
                  :ratio="4/3"
                  class="rounded-borders cursor-pointer foto-thumb"
                  @click="abrirLightbox(vistoria.fotos, index)"
                >
                  <template v-slot:error>
                    <div class="absolute-full flex flex-center bg-negative text-white text-caption">
                      Erro na imagem
                    </div>
                  </template>
                  <div class="absolute-top-left bg-transparent q-pa-xs">
                    <q-badge
                      :color="foto.publico ? 'positive' : 'grey-8'"
                      class="text-weight-bold"
                    >
                      <q-icon :name="foto.publico ? 'public' : 'lock'" size="11px" class="q-mr-xs" />
                      {{ foto.publico ? 'Pública' : 'Privada' }}
                    </q-badge>
                  </div>
                  <div v-if="podeAlterarFotos" class="absolute-top-right bg-transparent q-pa-xs">
                    <q-btn
                      round
                      dense
                      size="xs"
                      :color="foto.publico ? 'positive' : 'grey-9'"
                      :icon="foto.publico ? 'public' : 'lock'"
                      :loading="atualizandoFotoId === foto.id"
                      @click.stop="alternarVisibilidadeFoto(foto)"
                    >
                      <q-tooltip>
                        {{ foto.publico ? 'Foto pública — clique para tornar privada' : 'Foto privada — clique para tornar pública' }}
                      </q-tooltip>
                    </q-btn>
                  </div>
                  <div v-if="foto.legenda" class="absolute-bottom text-caption q-pa-xs text-center ellipsis">
                    {{ foto.legenda }}
                  </div>
                </q-img>
              </div>
            </div>
          </div>
        </q-card-section>
      </q-card>
    </div>

    <!-- Lightbox de Fotos -->
    <q-dialog v-model="lightboxAberto" maximized>
      <q-card class="bg-dark text-white flex flex-center full-height">
        <q-btn
          flat
          round
          dense
          icon="close"
          color="white"
          class="absolute-top-right q-ma-md z-top"
          v-close-popup
        />
        <div class="text-center full-width" v-if="fotosAtivas[fotoIndex]">
          <img
            :src="fotosAtivas[fotoIndex].arquivo_url || fotosAtivas[fotoIndex].arquivo"
            style="max-height: 80vh; max-width: 90vw; object-fit: contain;"
          />
          <div class="q-mt-sm text-subtitle1" v-if="fotosAtivas[fotoIndex].legenda">
            {{ fotosAtivas[fotoIndex].legenda }}
          </div>
          <div class="q-mt-xs text-caption text-grey-4">
            Foto {{ fotoIndex + 1 }} de {{ fotosAtivas.length }}
            <q-badge
              :color="fotosAtivas[fotoIndex].publico ? 'positive' : 'grey-7'"
              class="q-ml-sm"
            >
              <q-icon :name="fotosAtivas[fotoIndex].publico ? 'public' : 'lock'" size="11px" class="q-mr-xs" />
              {{ fotosAtivas[fotoIndex].publico ? 'Pública' : 'Privada' }}
            </q-badge>
          </div>
          <div v-if="podeAlterarFotos" class="q-mt-sm">
            <q-btn
              outline
              dense
              no-caps
              size="sm"
              :color="fotosAtivas[fotoIndex].publico ? 'warning' : 'positive'"
              :icon="fotosAtivas[fotoIndex].publico ? 'lock' : 'public'"
              :label="fotosAtivas[fotoIndex].publico ? 'Tornar Privada' : 'Tornar Pública'"
              :loading="atualizandoFotoId === fotosAtivas[fotoIndex].id"
              @click="alternarVisibilidadeFoto(fotosAtivas[fotoIndex])"
            />
          </div>
          <div class="q-mt-sm row justify-center q-gutter-md">
            <q-btn
              flat
              round
              icon="chevron_left"
              color="white"
              size="lg"
              :disable="fotoIndex === 0"
              @click="fotoIndex--"
            />
            <q-btn
              flat
              round
              icon="chevron_right"
              color="white"
              size="lg"
              :disable="fotoIndex === fotosAtivas.length - 1"
              @click="fotoIndex++"
            />
          </div>
        </div>
      </q-card>
    </q-dialog>

    <!-- Modal Registrar Parecer em Vistoria Pré-Medição -->
    <q-dialog v-model="modalParecerAberto">
      <q-card style="min-width: 500px; max-width: 700px;" class="card-rounded">
        <q-card-section class="row items-center justify-between q-pb-none">
          <div class="text-h6 text-primary text-weight-bold row items-center q-gutter-sm">
            <q-icon name="edit_note" />
            <span>Registrar Meu Parecer Técnico</span>
          </div>
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section>
          <div class="text-caption text-grey-7 q-mb-md">
            Vistoria Pré-Medição #{{ vistoriaSelecionada?.id }} — Obra [{{ obra?.id_obra }}].<br>
            Insira o parecer da sua disciplina (mesmo que não tenha havido avanço ou execução de serviços na sua área neste período):
          </div>

          <q-form @submit.prevent="salvarParecer" class="q-gutter-y-md">
            <q-input
              v-model="parecerTexto"
              type="textarea"
              rows="5"
              outlined
              label="Parecer da Fiscalização *"
              placeholder="Ex: Instalações elétricas vistoriadas e conformes. Ou: Sem serviços de elétrica executados nesta medição."
              :rules="[val => (val && val.trim().length >= 5) || 'Informe ao menos 5 caracteres no parecer.']"
            />

            <div class="row justify-end q-gutter-sm q-mt-md">
              <q-btn flat label="Cancelar" color="grey-7" v-close-popup no-caps />
              <q-btn
                type="submit"
                color="primary"
                label="Confirmar Parecer"
                icon="check"
                unelevated
                no-caps
                :loading="salvandoParecer"
              />
            </div>
          </q-form>
        </q-card-section>
      </q-card>
    </q-dialog>

    <!-- Modal Vincular Vistoria Pré-Medição a um ou mais Boletins de Medição -->
    <q-dialog v-model="modalVincularMedicaoAberto">
      <q-card style="min-width: 460px; max-width: 620px;" class="card-rounded">
        <q-card-section class="row items-center justify-between q-pb-none">
          <div class="text-h6 text-primary text-weight-bold row items-center q-gutter-sm">
            <q-icon name="add_link" />
            <span>Vincular Vistoria #{{ vistoriaModalVincular?.id }} a Boletim(ns)</span>
          </div>
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section class="q-gutter-y-md">
          <div class="text-caption text-grey-7">
            Selecione um ou mais boletins de medição (Contrato, Aditivo ou Reajuste) para vincular a este relatório de Vistoria Pré-Medição:
          </div>

          <q-select
            v-model="medicoesParaVincularIds"
            :options="medicoesSemVistoriaOptions"
            option-value="value"
            option-label="label"
            emit-value
            map-options
            multiple
            use-chips
            outlined
            :loading="carregandoMedicoesSemVistoria"
            label="Boletim(ns) de Medição *"
          >
            <template v-slot:no-option>
              <q-item>
                <q-item-section class="text-grey text-caption">
                  Nenhum boletim em aberto disponível para novo vínculo nesta obra.
                </q-item-section>
              </q-item>
            </template>
          </q-select>

          <div class="row justify-end q-gutter-sm q-mt-md">
            <q-btn flat label="Cancelar" color="grey-7" v-close-popup no-caps />
            <q-btn
              color="primary"
              label="Vincular Selecionada(s)"
              icon="link"
              unelevated
              no-caps
              :disable="!medicoesParaVincularIds || medicoesParaVincularIds.length === 0"
              :loading="vinculandoMedicao"
              @click="confirmarVincularMedicao"
            />
          </div>
        </q-card-section>
      </q-card>
    </q-dialog>

    <!-- Modal Reportar Problema em Obra -->
    <q-dialog v-model="modalProblemaAberto">
      <q-card style="min-width: 460px; max-width: 640px;" class="card-rounded">
        <q-card-section class="row items-center justify-between q-pb-none">
          <div class="text-h6 text-negative text-weight-bold row items-center q-gutter-sm">
            <q-icon name="report_problem" />
            <span>Reportar Problema em Obra</span>
          </div>
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section class="q-gutter-y-md">
          <q-banner class="bg-red-1 text-negative card-rounded" dense>
            <template v-slot:avatar><q-icon name="email" color="negative" /></template>
            <div class="text-caption">
              Esta ocorrência será registrada com prioridade e <strong>encaminhada imediatamente por e-mail</strong> para a empresa contratada e para todos os fiscais cadastrados na obra.
            </div>
          </q-banner>

          <q-input
            v-model="problemaDescricao"
            type="textarea"
            rows="5"
            outlined
            autofocus
            label="Descrição do problema / ocorrência *"
            placeholder="Descreva livremente o problema observado em obra, riscos ou providências urgentes necessárias..."
          />

          <div class="row justify-end q-gutter-sm">
            <q-btn flat label="Cancelar" color="grey-7" v-close-popup no-caps />
            <q-btn
              color="negative"
              icon="send"
              label="Registrar e Enviar Alerta"
              unelevated
              no-caps
              :loading="enviandoProblema"
              :disable="!problemaDescricao.trim()"
              @click="enviarProblemaObra"
            />
          </div>
        </q-card-section>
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
const vistorias = ref([])
const loading = ref(false)

const lightboxAberto = ref(false)
const fotosAtivas = ref([])
const fotoIndex = ref(0)

const modalParecerAberto = ref(false)
const vistoriaSelecionada = ref(null)
const parecerTexto = ref('')
const salvandoParecer = ref(false)

const modalVincularMedicaoAberto = ref(false)
const vistoriaModalVincular = ref(null)
const medicoesSemVistoria = ref([])
const medicoesParaVincularIds = ref([])
const carregandoMedicoesSemVistoria = ref(false)
const vinculandoMedicao = ref(false)

const problemasObra = ref([])
const modalProblemaAberto = ref(false)
const problemaDescricao = ref('')
const enviandoProblema = ref(false)

const podeCadastrarVistoria = computed(() => {
  if (authStore.isProinfra) return true
  if (authStore.isEngenheiro) return !!obra.value?.is_vinculado
  return false
})

const podeAlterarFotos = computed(() => podeCadastrarVistoria.value)
const atualizandoFotoId = ref(null)

async function alternarVisibilidadeFoto(foto) {
  if (!foto) return
  const novoStatus = !foto.publico
  atualizandoFotoId.value = foto.id
  try {
    const res = await apiService.updateFotoVistoria(foto.id, { publico: novoStatus })
    foto.publico = res.data?.publico ?? novoStatus
    $q.notify({
      type: 'positive',
      message: foto.publico ? 'Foto marcada como pública.' : 'Foto marcada como privada.',
    })
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.detail || 'Erro ao alterar visibilidade da foto.',
    })
  } finally {
    atualizandoFotoId.value = null
  }
}

const podeVincularMedicao = computed(() => podeCadastrarVistoria.value)

const medicoesSemVistoriaOptions = computed(() => {
  return medicoesSemVistoria.value.map(m => {
    const tipoPlanilha = m.orcamento_titulo || (m.tipo_medicao === 'reajuste' ? 'Reajuste Contratual' : 'Contrato Original')
    const valor = Number(m.valor_total || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
    const pct = m.percentual_obra !== null && m.percentual_obra !== undefined
      ? ` (${Number(m.percentual_obra).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%)`
      : ''
    const statusLabel = m.status_display || m.status
    const atualTag = m.vistoria_pre_medicao ? ` [Vinculada à Vistoria #${m.vistoria_pre_medicao}]` : ''
    return {
      value: m.id,
      label: `#${m.numero} [${tipoPlanilha}] (${statusLabel}) — ${valor}${pct}${atualTag}`,
    }
  })
})

function podeRegistrarMeuParecer(vistoria) {
  if (!authStore.isEngenheiro && !authStore.isProinfra) return false
  if (vistoria.tipo !== 'pre_medicao') return false
  if (vistoria.tem_medicao_aprovada || vistoria.medicao_vinculada_status === 'aprovada') return false

  // Se for PROINFRA / admin sempre pode
  if (authStore.isProinfra) return true
  if (!obra.value?.is_vinculado) return false

  // Se for engenheiro fiscal vinculado à obra e ainda estiver pendente
  const meuSiape = authStore.user?.siape
  const meuEngenheiroId = authStore.user?.engenheiro_id
  const meuNome = authStore.user?.nome?.trim().toLowerCase()
  const pendente = vistoria.fiscais_pendentes?.some(f =>
    (meuSiape && f.siape === meuSiape) ||
    (meuEngenheiroId && f.id === meuEngenheiroId) ||
    (meuNome && f.nome?.trim().toLowerCase() === meuNome)
  )
  return !!pendente
}

function getRotaMedicao(medId) {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/medicoes/${medId}`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${obraId.value}/medicoes/${medId}`
  return `/empresa/obras/${obraId.value}/medicoes/${medId}`
}

function irParaMedicao(medId) {
  if (!medId) return
  router.push(getRotaMedicao(medId))
}

async function abrirModalVincularMedicao(vistoria) {
  vistoriaModalVincular.value = vistoria
  medicoesParaVincularIds.value = []
  modalVincularMedicaoAberto.value = true
  carregandoMedicoesSemVistoria.value = true
  try {
    const res = await apiService.getMedicoes({ obra: obraId.value })
    const lista = Array.isArray(res.data) ? res.data : (res.data?.results || [])
    const jaVinculadasIds = new Set((vistoria.medicoes_vinculadas || []).map(mv => mv.id))
    medicoesSemVistoria.value = lista
      .filter(m => m.status !== 'aprovada' && !jaVinculadasIds.has(m.id))
      .sort((a, b) => b.numero - a.numero)
  } catch {
    medicoesSemVistoria.value = []
    $q.notify({ type: 'negative', message: 'Erro ao carregar medições disponíveis.' })
  } finally {
    carregandoMedicoesSemVistoria.value = false
  }
}

async function confirmarVincularMedicao() {
  if (!vistoriaModalVincular.value || !medicoesParaVincularIds.value.length) return
  vinculandoMedicao.value = true
  try {
    const res = await apiService.vincularMedicaoVistoria(
      vistoriaModalVincular.value.id,
      null,
      { medicoes_ids: medicoesParaVincularIds.value }
    )
    $q.notify({ type: 'positive', message: res.data?.mensagem || 'Vistoria vinculada ao(s) boletim(ns) com sucesso!' })
    modalVincularMedicaoAberto.value = false
    await carregarVistorias()
  } catch (e) {
    const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao vincular vistoria à medição.'
    $q.notify({ type: 'negative', message: msg })
  } finally {
    vinculandoMedicao.value = false
  }
}

function confirmarDesvincularMedicaoIndividual(vistoria, medVinc) {
  $q.dialog({
    title: 'Desvincular Boletim de Medição',
    message: `Deseja remover o vínculo da Vistoria Pré-Medição #${vistoria.id} com a Medição #${medVinc.numero} (${medVinc.orcamento_titulo})?`,
    cancel: { label: 'Cancelar', flat: true },
    ok: { label: 'Desvincular', color: 'negative' },
    persistent: true,
  }).onOk(async () => {
    try {
      const res = await apiService.vincularMedicaoVistoria(vistoria.id, medVinc.id, { desvincular: true })
      $q.notify({ type: 'positive', message: res.data?.mensagem || 'Vínculo removido com sucesso!' })
      await carregarVistorias()
    } catch (e) {
      const msg = e.response?.data?.erro || e.response?.data?.detail || 'Erro ao desvincular medição.'
      $q.notify({ type: 'negative', message: msg })
    }
  })
}

function abrirModalParecer(vistoria) {
  vistoriaSelecionada.value = vistoria
  parecerTexto.value = ''
  modalParecerAberto.value = true
}

async function salvarParecer() {
  if (!vistoriaSelecionada.value || !parecerTexto.value.trim()) return
  salvandoParecer.value = true
  try {
    await apiService.registrarParecerVistoria(vistoriaSelecionada.value.id, {
      descricao: parecerTexto.value.trim(),
    })
    $q.notify({ type: 'positive', message: 'Seu parecer técnico foi registrado com sucesso!' })
    modalParecerAberto.value = false
    await carregarVistorias()
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.erro || 'Erro ao registrar parecer técnico.'
    })
  } finally {
    salvandoParecer.value = false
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

async function carregarVistorias() {
  if (!obraId.value) return
  loading.value = true
  try {
    const res = await apiService.getVistorias({ obra: obraId.value })
    vistorias.value = res.data.results || res.data || []
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar vistorias da obra.' })
  } finally {
    loading.value = false
  }
}

async function exportarPdfVistoria(vistoria) {
  try {
    $q.loading.show({ message: 'Gerando relatório PDF da vistoria...' })
    const res = await apiService.getRelatorioVistoria(vistoria.id, { download: true })
    const blob = new Blob([res.data], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `vistoria_${vistoria.id}_${obra.value?.id_obra?.replace('/', '_') || 'obra'}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)

    $q.notify({ type: 'positive', message: 'Relatório da vistoria exportado com sucesso!' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao gerar relatório em PDF da vistoria.' })
  } finally {
    $q.loading.hide()
  }
}

function abrirLightbox(fotos, index) {
  fotosAtivas.value = fotos
  fotoIndex.value = index
  lightboxAberto.value = true
}

function getRotaNovaVistoria() {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/vistorias/nova`
  return `/engenheiro/obras/${obraId.value}/vistorias/nova`
}

function getRotaGaleria() {
  if (authStore.isProinfra) return `/admin/obras/${obraId.value}/galeria`
  if (authStore.isEngenheiro) return `/engenheiro/obras/${obraId.value}/galeria`
  return `/empresa/obras/${obraId.value}/galeria`
}

function voltar() {
  router.back()
}

function formatDataHora(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleString('pt-BR')
}

async function carregarProblemasObra() {
  if (!obraId.value) return
  try {
    const res = await apiService.getProblemasObra({ obra: obraId.value })
    problemasObra.value = res.data.results || res.data || []
  } catch {
    problemasObra.value = []
  }
}

function abrirModalProblema() {
  problemaDescricao.value = ''
  modalProblemaAberto.value = true
}

async function enviarProblemaObra() {
  const texto = problemaDescricao.value.trim()
  if (!texto || !obra.value?.id) return
  enviandoProblema.value = true
  try {
    const res = await apiService.reportarProblemaObra({
      obra: obra.value.id,
      descricao: texto,
    })
    $q.notify({
      type: 'positive',
      message: res.data?.mensagem || 'Problema reportado e e-mails enviados com sucesso!',
    })
    modalProblemaAberto.value = false
    await carregarProblemasObra()
  } catch (e) {
    $q.notify({
      type: 'negative',
      message: e.response?.data?.erro || e.response?.data?.detail || 'Erro ao reportar problema.',
    })
  } finally {
    enviandoProblema.value = false
  }
}

onMounted(async () => {
  await carregarObra()
  await Promise.all([carregarVistorias(), carregarProblemasObra()])
})
</script>

<style scoped>
.border-left-pre-medicao {
  border-left: 5px solid #3f51b5;
}

.border-left-problema {
  border-left: 5px solid #dc3545;
}

.foto-thumb:hover {
  transform: scale(1.02);
  transition: transform 0.2s ease;
}
</style>
