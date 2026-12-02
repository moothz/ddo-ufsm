<template>
  <q-page class="q-pa-md q-pa-md-lg">
    <!-- Header -->
    <div class="row items-center justify-between q-mb-lg">
      <div class="row items-center q-gutter-sm">
        <q-btn flat round icon="arrow_back" color="primary" @click="voltar" />
        <div>
          <h1 class="text-h5 text-weight-bold text-primary q-ma-none">Central de Notificações</h1>
          <div class="text-caption text-grey-7">
            Avisos de novas publicações de diários, medições, vistorias e alertas técnicos
          </div>
        </div>
      </div>

      <div class="row items-center q-gutter-sm" v-if="notificacoesStore.contador > 0">
        <q-btn
          outline
          color="primary"
          icon="done_all"
          label="Marcar Todas como Lidas"
          no-caps
          @click="marcarTodasLidas"
        />
      </div>
    </div>

    <!-- Filtros -->
    <q-card class="card-rounded shadow-1 q-mb-lg">
      <q-card-section class="q-py-sm">
        <div class="row items-center justify-between q-gutter-sm">
          <div class="row q-gutter-sm items-center">
            <q-btn
              :flat="filtroLida !== null"
              :unelevated="filtroLida === null"
              :color="filtroLida === null ? 'primary' : 'grey-7'"
              label="Todas"
              dense
              no-caps
              class="q-px-sm"
              @click="setFiltro(null)"
            />
            <q-btn
              :flat="filtroLida !== false"
              :unelevated="filtroLida === false"
              :color="filtroLida === false ? 'primary' : 'grey-7'"
              label="Não Lidas"
              dense
              no-caps
              class="q-px-sm"
              @click="setFiltro(false)"
            >
              <q-badge v-if="notificacoesStore.contador > 0" color="negative" class="q-ml-xs">
                {{ notificacoesStore.contador }}
              </q-badge>
            </q-btn>
            <q-btn
              :flat="filtroLida !== true"
              :unelevated="filtroLida === true"
              :color="filtroLida === true ? 'primary' : 'grey-7'"
              label="Lidas"
              dense
              no-caps
              class="q-px-sm"
              @click="setFiltro(true)"
            />
          </div>

          <q-toggle
            v-if="authStore.isProinfra || authStore.isEngenheiro"
            v-model="somenteMinhasObras"
            color="primary"
            dense
            label="Somente obras em que sou fiscal"
            :disable="salvandoPref"
            @update:model-value="alternarSomenteMinhasObras"
          />
        </div>
      </q-card-section>
    </q-card>

    <!-- Lista de Notificações -->
    <q-card class="card-rounded shadow-1">
      <div v-if="loading" class="text-center q-py-xl">
        <q-spinner-dots size="48px" color="primary" />
      </div>

      <div v-else-if="notificacoes.length === 0" class="text-center q-py-xl">
        <q-icon name="notifications_none" size="64px" color="grey-4" />
        <div class="text-h6 text-grey-6 q-mt-md">Nenhuma notificação encontrada</div>
        <div class="text-caption text-grey-5">
          Quando houver movimentações nas obras, você será informado aqui.
        </div>
      </div>

      <q-list v-else separator>
        <q-item
          v-for="notif in notificacoes"
          :key="notif.id"
          clickable
          v-ripple
          :class="notif.lida ? 'bg-white' : 'bg-blue-1'"
          class="q-py-md cursor-pointer"
          @click="clicarNotificacao(notif)"
        >
          <q-item-section avatar>
            <q-avatar
              :color="getAvatarBg(notif.tipo)"
              :text-color="getAvatarColor(notif.tipo)"
              size="42px"
            >
              <q-icon :name="getNotifIcon(notif.tipo)" size="24px" />
            </q-avatar>
          </q-item-section>

          <q-item-section>
            <div class="row items-center justify-between">
              <div class="text-subtitle2 text-weight-bold text-grey-9">
                {{ notif.titulo }}
                <q-badge v-if="!notif.lida" color="primary" dense class="q-ml-xs">Nova</q-badge>
              </div>
              <div class="text-caption text-grey-6">
                {{ formatDataHora(notif.criado_em) }}
              </div>
            </div>

            <div class="text-body2 text-grey-8 q-mt-xs">
              {{ notif.mensagem }}
            </div>
          </q-item-section>

          <q-item-section side v-if="!notif.lida">
            <q-btn
              flat
              dense
              round
              icon="check"
              color="primary"
              @click.stop="marcarLida(notif)"
            >
              <q-tooltip>Marcar como lida</q-tooltip>
            </q-btn>
          </q-item-section>
        </q-item>
      </q-list>
    </q-card>
  </q-page>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import { useNotificacoesStore } from 'src/stores/notificacoes'
import apiService from 'src/services/api'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const router = useRouter()
const authStore = useAuthStore()
const notificacoesStore = useNotificacoesStore()

const notificacoes = ref([])
const loading = ref(false)
const filtroLida = ref(null)
const somenteMinhasObras = ref(Boolean(authStore.user?.notif_somente_obras_vinculadas))
const salvandoPref = ref(false)

async function alternarSomenteMinhasObras(val) {
  salvandoPref.value = true
  try {
    await authStore.updateProfile({ notif_somente_obras_vinculadas: Boolean(val) })
    await carregarNotificacoes()
    $q.notify({
      type: 'positive',
      message: val
        ? 'Exibindo e recebendo notificações somente das obras em que você é fiscal.'
        : 'Exibindo e recebendo notificações de todas as obras.',
    })
  } catch (e) {
    somenteMinhasObras.value = !val
    $q.notify({ type: 'negative', message: 'Erro ao atualizar preferência de notificações.' })
  } finally {
    salvandoPref.value = false
  }
}

async function carregarNotificacoes() {
  loading.value = true
  try {
    const params = {}
    if (filtroLida.value !== null) {
      params.lida = filtroLida.value
    }
    const res = await apiService.getNotificacoes(params)
    notificacoes.value = res.data.results || res.data || []
    await notificacoesStore.fetchContador()
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao carregar notificações.' })
  } finally {
    loading.value = false
  }
}

function setFiltro(val) {
  filtroLida.value = val
  carregarNotificacoes()
}

async function marcarLida(notif) {
  try {
    await notificacoesStore.marcarLida(notif.id)
    notif.lida = true
    $q.notify({ type: 'positive', message: 'Notificação marcada como lida.' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao marcar notificação.' })
  }
}

async function marcarTodasLidas() {
  try {
    await notificacoesStore.marcarTodasLidas()
    notificacoes.value.forEach(n => { n.lida = true })
    $q.notify({ type: 'positive', message: 'Todas as notificações foram marcadas como lidas.' })
  } catch (e) {
    $q.notify({ type: 'negative', message: 'Erro ao marcar notificações como lidas.' })
  }
}

async function clicarNotificacao(notif) {
  if (!notif.lida) {
    await marcarLida(notif)
  }
  if (notif.link) {
    router.push(notif.link)
  }
}

function getNotifIcon(tipo) {
  const map = {
    novo_diario: 'menu_book',
    diario_visto: 'visibility',
    diario_comentado: 'comment',
    nova_medicao: 'payments',
    medicao_aprovada: 'check_circle',
    medicao_retornada: 'report_problem',
    nova_vistoria: 'engineering',
    alerta_diario: 'warning',
    problema_obra: 'report_problem',
  }
  return map[tipo] || 'notifications'
}

function getAvatarBg(tipo) {
  const map = {
    medicao_aprovada: 'green-1',
    medicao_retornada: 'red-1',
    problema_obra: 'red-1',
    alerta_diario: 'amber-1',
    nova_vistoria: 'blue-1',
  }
  return map[tipo] || 'blue-1'
}

function getAvatarColor(tipo) {
  const map = {
    medicao_aprovada: 'accent',
    medicao_retornada: 'negative',
    problema_obra: 'negative',
    alerta_diario: 'warning',
    nova_vistoria: 'primary',
  }
  return map[tipo] || 'primary'
}

function voltar() {
  router.back()
}

function formatDataHora(dataStr) {
  if (!dataStr) return ''
  const d = new Date(dataStr)
  return d.toLocaleString('pt-BR')
}

onMounted(() => {
  carregarNotificacoes()
})
</script>
