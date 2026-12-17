<template>
  <q-card class="q-pa-lg shadow-3 card-rounded" style="width: 100%; max-width: 420px;">
    <q-card-section class="text-center q-pb-none">
      <div v-if="identidadeStore.logo_url" class="q-mb-sm flex flex-center">
        <img
          :src="identidadeStore.logo_url"
          :alt="identidadeStore.instituicao_sigla || 'Logo'"
          style="max-width: 140px; max-height: 68px; object-fit: contain;"
        />
      </div>
      <q-avatar v-else size="56px" square class="q-mb-sm">
        <q-icon name="apartment" size="48px" color="primary" />
      </q-avatar>
      <div class="text-h6 text-weight-bold text-primary">{{ identidadeStore.sistema_nome || 'Controle de Obras' }}</div>
      <div class="text-caption text-grey-7">{{ identidadeStore.subtituloInstitucional }}</div>
    </q-card-section>

    <q-card-section class="q-pt-md">
      <q-tabs
        v-model="tipoUsuario"
        dense
        class="text-grey"
        active-color="primary"
        indicator-color="primary"
        align="justify"
        narrow-indicator
      >
        <q-tab name="engenheiro" label="Engenheiro" icon="engineering" no-caps />
        <q-tab name="empresa" label="Empresa" icon="business" no-caps />
        <q-tab name="proinfra" :label="identidadeStore.orgao_sigla || 'PROINFRA'" icon="admin_panel_settings" no-caps />
      </q-tabs>

      <q-separator class="q-my-md" />

      <q-form @submit="onSubmit" class="q-gutter-md">
        <!-- Campo de Login Dinâmico -->
        <q-input
          v-if="tipoUsuario === 'engenheiro'"
          v-model="loginField"
          label="Matrícula"
          outlined
          dense
          lazy-rules
          :rules="[val => !!val || 'Informe sua matrícula']"
        >
          <template v-slot:prepend><q-icon name="badge" /></template>
        </q-input>

        <q-input
          v-else-if="tipoUsuario === 'empresa'"
          v-model="loginField"
          label="CNPJ ou CPF (apenas números)"
          outlined
          dense
          lazy-rules
          :rules="[
            val => !!val || 'Informe o CNPJ ou CPF',
            val => {
              const digits = val.replace(/\D/g, '')
              return digits.length === 11 || digits.length === 14 || 'Deve conter 11 (CPF) ou 14 dígitos (CNPJ)'
            }
          ]"
          hint="Digite 14 dígitos para CNPJ ou 11 dígitos para CPF"
        >
          <template v-slot:prepend><q-icon name="business" /></template>
        </q-input>

        <q-input
          v-else
          v-model="loginField"
          label="Usuário Administrador"
          outlined
          dense
          lazy-rules
          :rules="[val => !!val || 'Informe o usuário']"
        >
          <template v-slot:prepend><q-icon name="person" /></template>
        </q-input>

        <!-- Senha -->
        <q-input
          v-model="senha"
          type="password"
          label="Senha"
          outlined
          dense
          lazy-rules
          :rules="[val => !!val || 'Informe a senha']"
        >
          <template v-slot:prepend><q-icon name="lock" /></template>
        </q-input>

        <div class="q-mt-lg">
          <q-btn
            type="submit"
            color="primary"
            label="Entrar"
            class="full-width"
            unelevated
            :loading="authStore.loading"
          />
        </div>
      </q-form>
    </q-card-section>

    <q-card-section class="text-center q-pt-none">
      <q-btn flat dense no-caps label="Voltar ao Painel Público" to="/obras" color="secondary" />
    </q-card-section>
  </q-card>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from 'src/stores/auth'
import { useIdentidadeStore } from 'src/stores/identidade'
import { useQuasar } from 'quasar'

const $q = useQuasar()
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const identidadeStore = useIdentidadeStore()

const tipoUsuario = ref('engenheiro')
const loginField = ref('')
const senha = ref('')

watch(tipoUsuario, () => {
  loginField.value = ''
})

async function onSubmit() {
  try {
    let cleanLogin = loginField.value.trim()
    if (tipoUsuario.value === 'empresa') {
      cleanLogin = cleanLogin.replace(/\D/g, '')
    }
    const payload = {
      login: cleanLogin,
      senha: senha.value,
      tipo: tipoUsuario.value,
    }
    const response = await authStore.login(payload)
    $q.notify({
      type: 'positive',
      message: `Bem-vindo(a), ${response.user?.nome || 'Usuário'}!`,
    })

    const redirect = route.query.redirect
    if (redirect && !redirect.includes('/login')) {
      router.push(redirect)
    } else if (response.user?.tipo === 'proinfra') {
      router.push('/admin/dashboard')
    } else if (response.user?.tipo === 'engenheiro') {
      router.push('/engenheiro/obras')
    } else if (response.user?.tipo === 'empresa') {
      router.push('/empresa/obras')
    } else {
      router.push('/obras')
    }
  } catch (error) {
    const errorMsg =
      error.response?.data?.detail ||
      (error.response?.data?.non_field_errors && error.response.data.non_field_errors[0]) ||
      'Erro ao autenticar. Verifique suas credenciais.'
    $q.notify({
      type: 'negative',
      message: errorMsg,
    })
  }
}
</script>
