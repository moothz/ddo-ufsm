import { defineStore } from 'pinia'
import { setCssVar } from 'quasar'
import apiService from 'src/services/api'

const CACHE_KEY = 'ddo_identidade_cache_v2'

const DEFAULTS = {
  instituicao_nome: '',
  instituicao_sigla: '',
  orgao_nome: '',
  orgao_sigla: 'PROINFRA',
  setor_nome: '',
  campus_padrao: '',
  cor_primaria: '#21376b',
  sistema_nome: 'Controle de Obras',
  logo_url: null,
}

function lerCache() {
  try {
    const raw = localStorage.getItem(CACHE_KEY)
    if (!raw) return {}
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
}

export const useIdentidadeStore = defineStore('identidade', {
  state: () => ({
    ...DEFAULTS,
    ...lerCache(),
    loaded: false,
  }),

  getters: {
    orgaoInstituicao: (state) => {
      const partes = [state.orgao_sigla, state.instituicao_sigla].filter(Boolean)
      return partes.length ? partes.join(' ') : (state.sistema_nome || 'Controle de Obras')
    },
    orgaoBarraInstituicao: (state) => {
      const partes = [state.orgao_sigla, state.instituicao_sigla].filter(Boolean)
      return partes.length ? partes.join('/') : (state.orgao_sigla || 'Administração')
    },
    siglaPontoOrgao: (state) => {
      const partes = [state.instituicao_sigla, state.orgao_sigla].filter(Boolean)
      return partes.length ? partes.join(' · ') : (state.sistema_nome || 'Controle de Obras')
    },
    siglaSistema: (state) => {
      return state.instituicao_sigla ? `DDO ${state.instituicao_sigla}` : 'DDO'
    },
    subtituloInstitucional: (state) => {
      const partes = [state.orgao_nome, state.instituicao_sigla].filter(Boolean)
      if (partes.length) return partes.join(' — ')
      return state.instituicao_nome || state.orgao_sigla || 'Gestão e Fiscalização de Obras'
    },
    subtituloPublico: (state) => {
      const partes = [state.instituicao_sigla, state.orgao_nome].filter(Boolean)
      if (partes.length) return partes.join(' — ')
      return state.instituicao_nome || state.orgao_sigla || 'Transparência de Obras'
    },
    rodapeInstitucional: (state) => {
      const partes = [state.instituicao_nome, state.orgao_sigla].filter(Boolean)
      if (partes.length) return partes.join(' — ')
      return state.sistema_nome || 'Controle de Obras'
    },
    tituloCompleto: (state) => {
      const sufixo = [state.orgao_sigla, state.instituicao_sigla].filter(Boolean).join(' ')
      return sufixo ? `${state.sistema_nome || 'Controle de Obras'} ${sufixo}` : (state.sistema_nome || 'Controle de Obras')
    },
  },

  actions: {
    aplicarTema() {
      const cor = /^#[0-9a-fA-F]{6}$/.test(this.cor_primaria || '') ? this.cor_primaria : '#21376b'
      setCssVar('primary', cor)
      if (typeof document !== 'undefined') {
        document.title = this.tituloCompleto
        const metaTheme = document.querySelector('meta[name="theme-color"]')
        if (metaTheme) {
          metaTheme.setAttribute('content', cor)
        }
      }
    },

    atualizarDados(payload) {
      if (!payload || typeof payload !== 'object') return
      const campos = [
        'instituicao_nome',
        'instituicao_sigla',
        'orgao_nome',
        'orgao_sigla',
        'setor_nome',
        'campus_padrao',
        'cor_primaria',
        'sistema_nome',
        'logo_url',
      ]
      for (const campo of campos) {
        if (payload[campo] !== undefined) {
          this[campo] = payload[campo]
        }
      }
      this.loaded = true
      this.aplicarTema()
      try {
        const snapshot = {}
        for (const campo of campos) {
          snapshot[campo] = this[campo]
        }
        localStorage.setItem(CACHE_KEY, JSON.stringify(snapshot))
      } catch {
        // ignora erro de armazenamento local
      }
    },

    async fetchIdentidade() {
      this.aplicarTema()
      try {
        const res = await apiService.getIdentidadePublica()
        this.atualizarDados(res.data)
      } catch {
        this.loaded = true
      }
    },
  },
})
