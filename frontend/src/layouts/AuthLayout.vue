<template>
  <q-layout view="lHh Lpr lFf" class="bg-grey-2">
    <q-page-container>
      <q-page class="column flex-center q-pa-md">
        <router-view />
        <div class="text-caption text-grey-6 q-mt-md" style="font-size: 11px; opacity: 0.8;">
          <a
            href="https://www.ufsm.br/pro-reitorias/proinfra"
            target="_blank"
            rel="noopener noreferrer"
            class="footer-credit-link"
          >Desenvolvido pela UFSM</a>
        </div>
      </q-page>
    </q-page-container>
  </q-layout>
</template>

<script setup>
defineOptions({
  name: 'AuthLayout'
})
</script>
