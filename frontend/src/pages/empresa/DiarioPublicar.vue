<template>
  <q-page class="q-pa-lg">
    <div class="q-mb-lg">
      <div class="text-h5 text-weight-bold text-primary">Publicar Diário de Obra</div>
      <div class="text-subtitle2 text-grey-7">Registro diário de atividades, mão de obra e fotos</div>
    </div>

    <q-card class="card-rounded">
      <q-card-section>
        <q-form class="q-gutter-md">
          <q-input
            v-model="descricao"
            type="textarea"
            label="Descrição das atividades do dia"
            outlined
            rows="5"
          />

          <div class="text-subtitle2 text-grey-8 q-mt-md">Fotos / Vídeos / Áudios</div>
          <q-file
            v-model="anexos"
            label="Selecionar arquivos ou tirar fotos"
            outlined
            multiple
            append
            accept="image/*,video/*,audio/*"
          >
            <template v-slot:prepend><q-icon name="attach_file" /></template>
          </q-file>

          <div class="q-mt-lg">
            <q-btn label="Publicar Diário" color="primary" unelevated no-caps icon="send" />
          </div>
        </q-form>
      </q-card-section>
    </q-card>
  </q-page>
</template>

<script setup>
import { ref } from 'vue'

const descricao = ref('')
const anexos = ref(null)
</script>
