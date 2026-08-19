<template>
  <q-page class="q-pa-lg">
    <div class="q-mb-md">
      <q-btn flat icon="arrow_back" label="Voltar para lista" to="/obras" color="primary" class="q-pl-none" />
    </div>

    <div class="row q-col-gutter-lg">
      <div class="col-12 col-md-8">
        <q-card class="shadow-1 card-rounded q-mb-md">
          <q-card-section>
            <div class="row justify-between items-center q-mb-sm">
              <span class="text-h6 text-weight-bold text-primary">Construção do Bloco Novo</span>
              <q-badge color="positive" label="Ativa" class="text-body2 q-px-sm" />
            </div>
            <div class="text-body2 text-grey-8 q-mb-md">
              Objeto: Execução das obras civis para implantação do Bloco Acadêmico e Administrativo do Campus de Cachoeira do Sul.
            </div>

            <q-separator class="q-my-md" />

            <div class="row q-col-gutter-md text-caption">
              <div class="col-6 col-sm-4">
                <div class="text-grey-7">Localização:</div>
                <div class="text-weight-bold">Cachoeira do Sul - RS</div>
              </div>
              <div class="col-6 col-sm-4">
                <div class="text-grey-7">Área Total:</div>
                <div class="text-weight-bold">3.450 m²</div>
              </div>
              <div class="col-6 col-sm-4">
                <div class="text-grey-7">Início:</div>
                <div class="text-weight-bold">15/03/2025</div>
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Galeria Pública -->
        <q-card class="shadow-1 card-rounded">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-primary q-mb-sm">Galeria de Fotos da Obra</div>
            <div class="text-caption text-grey-7">Fotos públicas registradas nos diários de obra e vistorias</div>
          </q-card-section>
          <q-separator />
          <q-card-section>
            <div class="text-grey text-center q-py-lg">Nenhuma foto pública disponível no momento.</div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-md-4">
        <q-card class="shadow-1 card-rounded">
          <q-card-section class="text-center">
            <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Evolução da Obra</div>
            <q-circular-progress
              show-value
              font-size="20px"
              :value="35"
              size="120px"
              :thickness="0.2"
              color="accent"
              track-color="grey-3"
              class="q-ma-md"
            >
              35%
            </q-circular-progress>
            <div class="text-caption text-grey-7">Percentual físico executado</div>
          </q-card-section>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script setup>
defineOptions({
  name: 'ObraPublicaDetalhe'
})
</script>
