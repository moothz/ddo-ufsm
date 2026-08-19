<template>
  <q-page class="q-pa-lg">
    <div class="q-mb-lg">
      <div class="text-h5 text-weight-bold text-primary">Obras em Andamento</div>
      <div class="text-subtitle2 text-grey-7">Acompanhamento e transparência das obras da UFSM</div>
    </div>

    <!-- Barra de Filtros / Busca -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-md-6">
        <q-input v-model="searchQuery" outlined dense placeholder="Buscar por nome, objeto ou endereço..." clearable>
          <template v-slot:append><q-icon name="search" /></template>
        </q-input>
      </div>
      <div class="col-12 col-md-4">
        <q-select
          v-model="filtroStatus"
          :options="['Todos', 'Ativa', 'Paralisada', 'Concluída']"
          outlined
          dense
          label="Status"
        />
      </div>
    </div>

    <!-- Grid de Obras -->
    <div class="row q-col-gutter-md">
      <div class="col-12 col-sm-6 col-md-4">
        <q-card class="shadow-1 card-rounded cursor-pointer" @click="$router.push('/obras/1')">
          <q-card-section>
            <div class="row justify-between items-center q-mb-xs">
              <span class="text-caption text-weight-bold text-primary">Obra #079/2025</span>
              <q-badge color="positive" label="Ativa" />
            </div>
            <div class="text-subtitle1 text-weight-bold text-dark ellipsis-2-lines">
              Construção do Bloco Novo — Campus Cachoeira do Sul
            </div>
            <div class="text-caption text-grey-7 q-mt-xs">
              <q-icon name="place" size="14px" /> Cachoeira do Sul - RS
            </div>
          </q-card-section>

          <q-separator />

          <q-card-section class="q-pt-sm">
            <div class="row justify-between text-caption q-mb-xs">
              <span>Progresso Executado:</span>
              <span class="text-weight-bold">35%</span>
            </div>
            <q-linear-progress :value="0.35" color="accent" size="8px" class="rounded-borders" />
          </q-card-section>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script setup>
import { ref } from 'vue'

const searchQuery = ref('')
const filtroStatus = ref('Todos')
</script>
