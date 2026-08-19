<template>
  <q-layout view="lHh Lpr lFf">
    <!-- Header UFSM -->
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
          <q-avatar size="32px" square>
            <q-icon name="apartment" size="28px" />
          </q-avatar>
          <div>
            <div class="text-weight-bold text-subtitle1">Diário de Obras</div>
            <div class="text-caption text-blue-2" style="font-size: 10px; line-height: 10px;">PROINFRA UFSM</div>
          </div>
        </q-toolbar-title>

        <!-- Sino de Notificações -->
        <q-btn flat round dense icon="notifications" class="q-mr-xs">
          <q-badge v-if="notificacoesStore.contador > 0" color="negative" floating>
            {{ notificacoesStore.contador }}
          </q-badge>
          <q-menu anchor="bottom end" self="top end">
            <q-list style="min-width: 280px">
              <q-item-label header class="text-weight-bold text-primary">Notificações</q-item-label>
              <q-separator />
              <q-item v-if="notificacoesStore.contador === 0" clickable v-ripple>
                <q-item-section class="text-grey text-caption text-center">Nenhuma nova notificação</q-item-section>
              </q-item>
              <q-item v-else clickable v-ripple to="/notificacoes">
                <q-item-section>Você tem {{ notificacoesStore.contador }} nova(s) notificação(ões)</q-item-section>
              </q-item>
              <q-separator />
              <q-item clickable v-ripple to="/notificacoes" class="text-center text-primary text-weight-medium">
                <q-item-section>Ver todas</q-item-section>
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
            <q-item-section>Engenheiros</q-item-section>
          </q-item>

          <q-item clickable v-ripple to="/admin/empresas" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="business" /></q-item-section>
            <q-item-section>Empresas</q-item-section>
          </q-item>
        </template>

        <!-- Menus Engenheiro -->
        <template v-else-if="authStore.isEngenheiro">
          <q-item clickable v-ripple to="/engenheiro/obras" active-class="text-primary bg-blue-1">
            <q-item-section avatar><q-icon name="domain" /></q-item-section>
            <q-item-section>Minhas Obras</q-item-section>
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
        </template>

        <!-- Link Comum: Transparência Pública -->
        <q-separator class="q-my-sm" />
        <q-item clickable v-ripple to="/obras" target="_blank">
          <q-item-section avatar><q-icon name="public" /></q-item-section>
          <q-item-section>Painel Público</q-item-section>
        </q-item>
      </q-list>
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

const router = useRouter()
const authStore = useAuthStore()
const notificacoesStore = useNotificacoesStore()

const leftDrawerOpen = ref(false)
let pollingTimer = null

function toggleLeftDrawer() {
  leftDrawerOpen.value = !leftDrawerOpen.value
}

const userRoleLabel = computed(() => {
  if (authStore.isProinfra) return 'Administração PROINFRA'
  if (authStore.isEngenheiro) return 'Fiscalização Engenheiro'
  if (authStore.isEmpresa) return 'Área da Empresa Contratada'
  return 'Navegação'
})

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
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
