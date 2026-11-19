<template>
  <q-page class="q-pa-md q-pa-lg">
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" to="/admin/obras" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">
            {{ isEdit ? 'Editar Obra' : 'Cadastrar Nova Obra' }}
          </h1>
          <div class="text-caption text-grey-7">
            {{ isEdit ? `Atualização dos dados da obra ${form.id_obra || ''}` : 'Preencha as informações contratuais e técnicas da obra' }}
          </div>
        </div>
      </div>
    </div>

    <q-form @submit="salvarObra">
      <div class="row q-col-gutter-lg">
        <!-- Coluna Esquerda: Dados Principais e Contrato -->
        <div class="col-12 col-md-7">
          <q-card class="card-rounded shadow-1 q-mb-lg">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="description" size="22px" />
                <span>Dados Contratuais e Descrição</span>
              </div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <div class="row q-col-gutter-md">
                <div class="col-12 col-sm-8">
                  <q-input
                    v-model="form.nome"
                    label="Nome / Título da Obra *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Informe o nome ou título da obra']"
                    placeholder="Ex: Reforma do Prédio 10 - CE"
                  />
                </div>
                <div class="col-12 col-sm-4">
                  <q-input
                    v-model="form.id_obra"
                    label="ID da Obra (opcional)"
                    outlined
                    dense
                    placeholder="Ex: 001/2026 (auto)"
                    hint="Deixe vazio para gerar automaticamente"
                  />
                </div>

                <div class="col-12 col-sm-6">
                  <q-input
                    v-model="form.numero_contrato"
                    label="Número do Contrato *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Informe o número do contrato']"
                    placeholder="Ex: 079/2025"
                  />
                </div>
                <div class="col-12 col-sm-6">
                  <q-input
                    v-model="form.numero_processo"
                    label="Número do Processo *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Informe o número do processo']"
                    placeholder="Ex: 23081.012345/2025-10"
                  />
                </div>

                <div class="col-12">
                  <q-input
                    v-model="form.objeto_contratado"
                    type="textarea"
                    rows="3"
                    label="Objeto Contratado *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Descreva o objeto contratado']"
                    placeholder="Descrição detalhada do objeto da licitação/contrato..."
                  />
                </div>

                <div class="col-12">
                  <q-input
                    v-model="form.endereco"
                    type="textarea"
                    rows="2"
                    label="Endereço / Localização da Obra *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => !!val || 'Informe o endereço da obra']"
                    placeholder="Ex: Campus Camobi - Av. Roraima nº 1000, Prédio 10"
                  />
                </div>
              </div>
            </q-card-section>
          </q-card>

          <q-card class="card-rounded shadow-1">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="payments" size="22px" />
                <span>Valores, Quantidade e Prazos</span>
              </div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <div class="row q-col-gutter-md">
                <div class="col-12 col-sm-4">
                  <q-input
                    v-model="form.valor_contrato"
                    type="number"
                    step="0.01"
                    label="Valor do Contrato (R$) *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => val !== '' && val !== null && Number(val) >= 0 || 'Informe um valor válido']"
                  >
                    <template v-slot:prepend><span class="text-caption text-grey-7">R$</span></template>
                  </q-input>
                </div>
                <div class="col-12 col-sm-4">
                  <q-input
                    v-model="form.quantidade"
                    type="number"
                    step="0.01"
                    label="Quantidade *"
                    outlined
                    dense
                    lazy-rules
                    :rules="[val => val !== '' && val !== null && Number(val) >= 0 || 'Informe a quantidade']"
                  />
                </div>
                <div class="col-12 col-sm-4">
                  <q-select
                    v-model="form.unidade"
                    :options="unidadeOptions"
                    label="Unidade *"
                    outlined
                    dense
                    use-input
                    new-value-mode="add-unique"
                    emit-value
                    map-options
                    lazy-rules
                    :rules="[val => !!val || 'Selecione ou informe a unidade']"
                    hint="Digite para criar nova ou selecione"
                  >
                    <template v-slot:append>
                      <q-btn flat round dense icon="add" size="sm" color="primary" @click.stop="promptNovaUnidade">
                        <q-tooltip>Adicionar nova unidade</q-tooltip>
                      </q-btn>
                    </template>
                  </q-select>
                </div>

                <div class="col-12 col-sm-6">
                  <q-input
                    v-model="form.data_inicio"
                    type="date"
                    label="Data de Início"
                    outlined
                    dense
                    stack-label
                  />
                </div>
                <div class="col-12 col-sm-6">
                  <q-input
                    v-model="form.previsao_termino"
                    type="date"
                    label="Previsão de Término"
                    outlined
                    dense
                    stack-label
                  />
                </div>

                <div class="col-12 col-sm-6">
                  <q-input
                    v-model.number="form.numero_aditivos"
                    type="number"
                    min="0"
                    label="Número de Aditivos"
                    outlined
                    dense
                  />
                </div>
                <div class="col-12 col-sm-6">
                  <q-input
                    v-model.number="form.limiar_alerta_dias"
                    type="number"
                    min="1"
                    label="Limiar Alerta Sem Diário (dias)"
                    outlined
                    dense
                    hint="Dispara alerta após N dias sem publicação"
                  />
                </div>
              </div>
            </q-card-section>
          </q-card>
        </div>

        <!-- Coluna Direita: Vínculos e Status -->
        <div class="col-12 col-md-5">
          <q-card class="card-rounded shadow-1 q-mb-lg">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="toggle_on" size="22px" />
                <span>Status da Obra</span>
              </div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <q-select
                v-model="form.status"
                :options="statusOptions"
                label="Status da Obra *"
                outlined
                dense
                emit-value
                map-options
              />
            </q-card-section>
          </q-card>

          <q-card class="card-rounded shadow-1 q-mb-lg">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="business" size="22px" />
                <span>Empresa Contratada *</span>
              </div>
              <div class="text-caption text-grey-6">Empresa executora responsável pela obra</div>
            </q-card-section>
            <q-separator />
            <q-card-section class="q-gutter-y-md">
              <q-select
                v-model="form.empresa"
                :options="empresasOptions"
                label="Selecione a Empresa *"
                outlined
                dense
                emit-value
                map-options
                lazy-rules
                :rules="[val => !!val || 'Selecione a empresa executora']"
                :loading="loadingEmpresas"
              >
                <template v-slot:no-option>
                  <q-item>
                    <q-item-section class="text-grey">Nenhuma empresa cadastrada</q-item-section>
                  </q-item>
                </template>
              </q-select>

              <q-input
                v-model="form.preposto_nome"
                label="Nome do Preposto da Empresa"
                outlined
                dense
                placeholder="Nome do preposto / representante na obra"
              >
                <template v-slot:prepend><q-icon name="person_outline" /></template>
              </q-input>

              <q-input
                v-model="form.preposto_telefone"
                label="Telefone de Contato do Preposto"
                outlined
                dense
                placeholder="Ex: (55) 99999-9999"
              >
                <template v-slot:prepend><q-icon name="phone" /></template>
              </q-input>
            </q-card-section>
          </q-card>

          <!-- Card Gestor do Contrato -->
          <q-card class="card-rounded shadow-1 q-mb-lg">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="manage_accounts" size="22px" />
                <span>Gestor do Contrato</span>
              </div>
              <div class="text-caption text-grey-6">Profissional responsável pela gestão do contrato</div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <q-select
                v-model="form.gestor_contrato"
                :options="engenheirosOptions"
                label="Selecione o Gestor do Contrato"
                outlined
                dense
                clearable
                emit-value
                map-options
                popup-content-style="max-height: 280px;"
                :loading="loadingEngenheiros"
              >
                <template v-slot:no-option>
                  <q-item>
                    <q-item-section class="text-grey">Nenhum profissional cadastrado</q-item-section>
                  </q-item>
                </template>
              </q-select>
            </q-card-section>
          </q-card>

          <!-- Card Fiscais Vinculados -->
          <q-card class="card-rounded shadow-1">
            <q-card-section>
              <div class="text-subtitle1 text-weight-bold text-primary row items-center q-gutter-sm">
                <q-icon name="engineering" size="22px" />
                <span>Fiscais</span>
              </div>
              <div class="text-caption text-grey-6">Profissionais fiscais vinculados à fiscalização</div>
            </q-card-section>
            <q-separator />
            <q-card-section>
              <q-select
                v-model="form.engenheiros"
                :options="engenheirosOptions"
                label="Selecione os Fiscais"
                outlined
                dense
                multiple
                use-chips
                emit-value
                map-options
                popup-content-style="max-height: 280px;"
                :loading="loadingEngenheiros"
              >
                <template v-slot:no-option>
                  <q-item>
                    <q-item-section class="text-grey">Nenhum fiscal cadastrado</q-item-section>
                  </q-item>
                </template>
              </q-select>
            </q-card-section>
          </q-card>
        </div>
      </div>

      <!-- Botões de Ação -->
      <div class="row justify-end q-gutter-md q-mt-lg">
        <q-btn flat label="Cancelar" to="/admin/obras" no-caps />
        <q-btn
          type="submit"
          color="primary"
          icon="save"
          :label="isEdit ? 'Salvar Alterações' : 'Cadastrar Obra'"
          unelevated
          no-caps
          :loading="saving"
        />
      </div>
    </q-form>
  </q-page>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'
import { toTitleCase } from 'src/utils/formatters'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()

const isEdit = computed(() => !!route.params.id)
const saving = ref(false)
const loadingEmpresas = ref(false)
const loadingEngenheiros = ref(false)

const empresasOptions = ref([])
const engenheirosOptions = ref([])

const statusOptions = [
  { label: 'Ativa', value: 'ativa' },
  { label: 'Paralisada', value: 'paralisada' },
  { label: 'Concluída', value: 'concluida' },
  { label: 'Cancelada', value: 'cancelada' },
]

const unidadeOptions = ref([
  'm²',
  'un',
  'hrs',
  'm³',
  'km',
  'vb',
  'cj',
  'kg',
])

function promptNovaUnidade() {
  $q.dialog({
    title: 'Nova Unidade de Medida',
    message: 'Informe a sigla da unidade (ex: sc, ton, mes):',
    prompt: {
      model: '',
      type: 'text',
      isValid: val => !!val && val.trim().length > 0,
    },
    cancel: true,
    persistent: true,
  }).onOk(val => {
    const limpo = val.trim()
    if (limpo && !unidadeOptions.value.includes(limpo)) {
      unidadeOptions.value.push(limpo)
    }
    form.unidade = limpo
  })
}

const form = reactive({
  nome: '',
  id_obra: '',
  numero_contrato: '',
  numero_processo: '',
  objeto_contratado: '',
  endereco: '',
  quantidade: '',
  unidade: 'm²',
  valor_contrato: '',
  data_inicio: '',
  previsao_termino: '',
  numero_aditivos: 0,
  limiar_alerta_dias: 5,
  status: 'ativa',
  empresa: null,
  preposto_nome: '',
  preposto_telefone: '',
  gestor_contrato: null,
  engenheiros: [],
})

async function carregarEmpresas() {
  loadingEmpresas.value = true
  try {
    const res = await apiService.getEmpresas()
    const lista = res.data.results || res.data
    empresasOptions.value = lista.map(emp => ({
      label: `${emp.razao_social || emp.nome} (${formatCnpj(emp.cnpj)})`,
      value: emp.id,
    }))
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de empresas.' })
  } finally {
    loadingEmpresas.value = false
  }
}

async function carregarEngenheiros() {
  loadingEngenheiros.value = true
  try {
    const res = await apiService.getEngenheiros({ page_size: 500, todos: 'true' })
    const lista = res.data.results || res.data
    engenheirosOptions.value = lista.map(eng => {
      const nome = toTitleCase(eng.nome)
      const cargo = eng.cargo ? `(${eng.cargo}) ` : ''
      const siape = eng.siape ? `(${eng.siape})` : ''
      return {
        label: `${nome} ${cargo}${siape}`.trim(),
        value: eng.id,
      }
    })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar lista de fiscais.' })
  } finally {
    loadingEngenheiros.value = false
  }
}

async function carregarDadosObra() {
  if (!isEdit.value) return
  try {
    const res = await apiService.getObra(route.params.id)
    const obra = res.data
    form.nome = obra.nome || ''
    form.id_obra = obra.id_obra || ''
    form.numero_contrato = obra.numero_contrato || ''
    form.numero_processo = obra.numero_processo || ''
    form.objeto_contratado = obra.objeto_contratado || ''
    form.endereco = obra.endereco || ''
    form.quantidade = obra.quantidade ?? obra.area_total ?? ''
    form.unidade = obra.unidade || 'm²'
    if (form.unidade && !unidadeOptions.value.includes(form.unidade)) {
      unidadeOptions.value.push(form.unidade)
    }
    form.valor_contrato = obra.valor_contrato || ''
    form.data_inicio = obra.data_inicio || ''
    form.previsao_termino = obra.previsao_termino || ''
    form.numero_aditivos = obra.numero_aditivos || 0
    form.limiar_alerta_dias = obra.limiar_alerta_dias || 5
    form.status = obra.status || 'ativa'
    form.empresa = obra.empresa || obra.empresa_detalhes?.id || null
    form.preposto_nome = obra.preposto_nome || ''
    form.preposto_telefone = obra.preposto_telefone || ''
    form.gestor_contrato = obra.gestor_contrato || obra.gestor_contrato_detalhes?.id || null
    form.engenheiros = (obra.engenheiros || obra.engenheiros_detalhes || []).map(eng => typeof eng === 'object' ? eng.id : eng)
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar dados da obra para edição.' })
  }
}

function formatCnpj(cnpj) {
  if (!cnpj || cnpj.length !== 14) return cnpj || ''
  return cnpj.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5')
}

async function salvarObra() {
  saving.value = true
  try {
    const payload = {
      nome: form.nome,
      numero_contrato: form.numero_contrato,
      numero_processo: form.numero_processo,
      objeto_contratado: form.objeto_contratado,
      endereco: form.endereco,
      quantidade: form.quantidade,
      unidade: form.unidade,
      valor_contrato: form.valor_contrato,
      data_inicio: form.data_inicio || null,
      previsao_termino: form.previsao_termino || null,
      numero_aditivos: form.numero_aditivos,
      limiar_alerta_dias: form.limiar_alerta_dias,
      status: form.status,
      empresa: form.empresa,
      preposto_nome: (form.preposto_nome || '').trim(),
      preposto_telefone: (form.preposto_telefone || '').trim(),
      gestor_contrato: form.gestor_contrato || null,
      engenheiros: form.engenheiros,
    }

    if (form.id_obra) {
      payload.id_obra = form.id_obra
    }

    if (isEdit.value) {
      await apiService.updateObra(route.params.id, payload)
      $q.notify({ type: 'positive', message: 'Obra atualizada com sucesso!' })
    } else {
      await apiService.createObra(payload)
      $q.notify({ type: 'positive', message: 'Obra cadastrada com sucesso!' })
    }

    router.push('/admin/obras')
  } catch (error) {
    const errData = error.response?.data
    let msg = 'Erro ao salvar obra.'
    if (errData) {
      if (typeof errData === 'string') msg = errData
      else if (errData.detail) msg = errData.detail
      else if (errData.id_obra) msg = `ID da Obra: ${errData.id_obra[0]}`
      else if (errData.numero_contrato) msg = `Contrato: ${errData.numero_contrato[0]}`
      else if (errData.empresa) msg = `Empresa: ${errData.empresa[0]}`
    }
    $q.notify({ type: 'negative', message: msg })
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await Promise.all([carregarEmpresas(), carregarEngenheiros()])
  if (isEdit.value) {
    await carregarDadosObra()
  }
})
</script>
