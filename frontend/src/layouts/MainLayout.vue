<template>
  <q-layout view="lHh Lpr lFf">
    <!-- Header Institucional -->
    <q-header elevated class="bg-primary text-white">
      <q-toolbar>
        <q-btn
          flat
          dense
          round
          icon="menu"
          aria-label="Menu"
          @click="toggleLeftDrawer"
        />

        <q-toolbar-title class="row items-center q-gutter-sm">
          <div
            v-if="identidadeStore.logo_url"
            class="bg-white rounded-borders flex flex-center"
            style="width: 34px; height: 34px; padding: 2px;"
          >
            <img
              :src="identidadeStore.logo_url"
              :alt="identidadeStore.instituicao_sigla || 'Logo'"
              style="max-width: 100%; max-height: 100%; object-fit: contain;"
            />
          </div>
          <q-avatar v-else size="32px" square>
            <q-icon name="apartment" size="28px" />
          </q-avatar>
          <div>
            <div class="text-weight-bold text-subtitle1">{{ identidadeStore.sistema_nome || 'Controle de Obras' }}</div>
            <div class="text-caption text-blue-2" style="font-size: 10px; line-height: 10px;">{{ identidadeStore.orgaoInstituicao }}</div>
          </div>
        </q-toolbar-title>

        <!-- Barra de Simulação de Acesso (Impersonação) -->
        <q-btn
          v-if="authStore.isImpersonating"
          color="warning"
          text-color="dark"
          dense
          no-caps
          icon="admin_panel_settings"
          :label="`Voltar para Admin ${identidadeStore.orgao_sigla || 'PROINFRA'}`"
          class="q-mr-sm text-weight-bold"
          @click="voltarAoAdmin"
        >
          <q-tooltip>Sair da visualização como {{ authStore.user?.nome }} e retornar ao painel {{ identidadeStore.orgao_sigla || 'administrativo' }}</q-tooltip>
        </q-btn>

        <!-- Sino de Notificações -->
        <q-btn flat round dense icon="notifications" class="q-mr-xs" @click="notificacoesStore.fetchLista()">
          <q-badge v-if="notificacoesStore.contador > 0" color="negative" floating>
            {{ notificacoesStore.contador }}
          </q-badge>
          <q-menu anchor="bottom end" self="top end">
            <q-list style="min-width: 320px; max-width: 380px;">
              <div class="row items-center justify-between q-pa-sm bg-grey-1">
                <span class="text-weight-bold text-primary text-subtitle2">Notificações</span>
                <q-btn
                  v-if="notificacoesStore.contador > 0"
                  flat
                  dense
                  size="xs"
                  color="primary"
                  label="Marcar todas como lidas"
                  no-caps
                  @click="notificacoesStore.marcarTodasLidas"
                />
              </div>
              <q-separator />

              <div v-if="notificacoesStore.loading" class="text-center q-pa-md">
                <q-spinner-dots size="24px" color="primary" />
              </div>

              <div v-else-if="notificacoesStore.lista.length === 0" class="q-pa-md text-center text-grey-6 text-caption">
                Nenhuma notificação encontrada.
              </div>

              <q-item
                v-for="notif in notificacoesStore.lista.slice(0, 5)"
                :key="notif.id"
                clickable
                v-ripple
                :class="notif.lida ? 'bg-white' : 'bg-blue-1'"
                @click="abrirNotificacao(notif)"
              >
                <q-item-section avatar>
                  <q-icon
                    :name="getNotifIcon(notif.tipo)"
                    :color="notif.lida ? 'grey-6' : 'primary'"
                    size="22px"
                  />
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-bold text-caption ellipsis">
                    {{ notif.titulo }}
                  </q-item-label>
                  <q-item-label caption class="ellipsis-2-lines text-grey-7" style="font-size: 11px;">
                    {{ notif.mensagem }}
                  </q-item-label>
                </q-item-section>
              </q-item>

              <q-separator />
              <q-item clickable v-ripple to="/notificacoes" class="text-center text-primary text-weight-medium">
                <q-item-section>Ver todas as notificações</q-item-section>
              </q-item>
            </q-list>
          </q-menu>
        </q-btn>

        <!-- Menu do Usuário -->
        <q-btn flat no-caps class="q-ml-sm">
          <q-avatar size="28px" color="secondary" text-color="white" class="q-mr-xs">
            <q-icon name="person" size="18px" />
          </q-avatar>
          <div class="gt-xs text-body2">{{ authStore.user?.nome || 'Usuário' }}</div>
          <q-menu anchor="bottom end" self="top end">
            <q-list style="min-width: 180px">
              <q-item clickable v-ripple to="/perfil">
                <q-item-section avatar><q-icon name="account_circle" /></q-item-section>
                <q-item-section>Meu Perfil</q-item-section>
              </q-item>
              <q-separator />
              <q-item clickable v-ripple @click="handleLogout" class="text-negative">
                <q-item-section avatar><q-icon name="logout" color="negative" /></q-item-section>
                <q-item-section>Sair</q-item-section>
              </q-item>
            </q-list>
          </q-menu>
        </q-btn>
      </q-toolbar>
    </q-header>

    <!-- Sidebar / Drawer -->
    <q-drawer
      v-model="leftDrawerOpen"
      show-if-above
      bordered
      class="bg-grey-1"
    >
      <q-list>
        <q-item-label header class="text-weight-bold text-grey-8">
          {{ userRoleLabel }}
        </q-item-label>

        <!-- Menus PROINFRA -->
        <template v-if="authStore.isProinfra">
          <q-item clickable v-ripple to="/admin/dashboard" exact active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="dashboard" /></q-item-section>
            <q-item-section>Dashboard Geral</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/admin/obras" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="construction" /></q-item-section>
            <q-item-section>Obras</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/admin/engenheiros" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="engineering" /></q-item-section>
            <q-item-section>Fiscais</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/admin/empresas" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="business" /></q-item-section>
            <q-item-section>Empresas</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/admin/configuracoes" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="settings" /></q-item-section>
            <q-item-section>Configurações</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/admin/auditoria" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="manage_search" /></q-item-section>
            <q-item-section>Auditoria</q-item-section>
          </q-item>
        </template>

        <!-- Menus Engenheiro -->
        <template v-else-if="authStore.isEngenheiro">
          <q-item clickable v-ripple to="/engenheiro/obras" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="domain" /></q-item-section>
            <q-item-section>Obras</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/engenheiro/auditoria" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="manage_search" /></q-item-section>
            <q-item-section>Auditoria</q-item-section>
          </q-item>
        </template>

        <!-- Menus Empresa -->
        <template v-else-if="authStore.isEmpresa">
          <q-item clickable v-ripple to="/empresa/obras" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="domain" /></q-item-section>
            <q-item-section>Minhas Obras</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/empresa/diarios/publicar" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="edit_note" /></q-item-section>
            <q-item-section>Publicar Diário</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/empresa/colaboradores" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="people" /></q-item-section>
            <q-item-section>Funcionários</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/empresa/equipe" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="badge" /></q-item-section>
            <q-item-section>Equipe / Acessos</q-item-section>
          </q-item>
        </template>

        <!-- Link Comum: Transparência Pública -->
        <q-separator class="q-my-sm" />
        <q-item clickable v-ripple to="/obras" target="_blank">
          <q-item-section avatar><q-icon name="public" /></q-item-section>
          <q-item-section>Painel Público</q-item-section>
        </q-item>
      </q-list>

      <div class="q-pa-md text-center text-caption text-grey-6" style="font-size: 11px; opacity: 0.78;">
        <a
          href="https://www.ufsm.br/pro-reitorias/proinfra"
          target="_blank"
          rel="noopener noreferrer"
          class="footer-credit-link"
        >Desenvolvido pela UFSM</a>
      </div>
    </q-drawer>

    <!-- Conteúdo Principal -->
    <q-page-container>
      <router-view />
    </q-page-container>
  </q-layout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import { useNotificacoesStore } from 'src/stores/notificacoes'
import { useIdentidadeStore } from 'src/stores/identidade'

const router = useRouter()
const authStore = useAuthStore()
const notificacoesStore = useNotificacoesStore()
const identidadeStore = useIdentidadeStore()

const leftDrawerOpen = ref(false)
let pollingTimer = null

function toggleLeftDrawer() {
  leftDrawerOpen.value = !leftDrawerOpen.value
}

const userRoleLabel = computed(() => {
  if (authStore.isProinfra) return `Administração ${identidadeStore.orgao_sigla || 'PROINFRA'}`
  if (authStore.isEngenheiro) return 'Fiscalização Engenheiro'
  if (authStore.isEmpresa) return 'Área da Empresa Contratada'
  return 'Navegação'
})

function voltarAoAdmin() {
  const adminUser = authStore.revertImpersonation()
  if (adminUser) {
    router.push('/admin/dashboard')
  }
}

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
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

async function abrirNotificacao(notif) {
  if (!notif.lida) {
    try {
      await notificacoesStore.marcarLida(notif.id)
    } catch (e) {
      console.error(e)
    }
  }
  if (notif.link) {
    router.push(notif.link)
  }
}

onMounted(() => {
  if (authStore.isAuthenticated) {
    notificacoesStore.fetchContador()
    // Polling a cada 60 segundos
    pollingTimer = setInterval(() => {
      notificacoesStore.fetchContador()
    }, 60000)
  }
})

onUnmounted(() => {
  if (pollingTimer) clearInterval(pollingTimer)
})
</script>
