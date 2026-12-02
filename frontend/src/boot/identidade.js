import { boot } from 'quasar/wrappers'
import { useIdentidadeStore } from 'src/stores/identidade'

export default boot(({ store }) => {
  const identidadeStore = useIdentidadeStore(store)
  identidadeStore.aplicarTema()
  identidadeStore.fetchIdentidade()
})
