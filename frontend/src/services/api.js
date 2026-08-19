import { api } from 'boot/axios'

export default {
  // Auth endpoints
  login(credentials) {
    return api.post('/api/auth/login/', credentials)
  },
  refreshToken(token) {
    return api.post('/api/auth/token/refresh/', { refresh: token })
  },
  logout(refreshToken) {
    return api.post('/api/auth/logout/', { refresh: refreshToken })
  },
  getMe() {
    return api.get('/api/auth/me/')
  },
  updateMe(data) {
    return api.patch('/api/auth/me/', data)
  },

  // Usuários (PROINFRA)
  getEngenheiros(params) {
    return api.get('/api/v1/engenheiros/', { params })
  },
  createEngenheiro(data) {
    return api.post('/api/v1/engenheiros/', data)
  },
  updateEngenheiro(id, data) {
    return api.patch(`/api/v1/engenheiros/${id}/`, data)
  },
  toggleAtivoEngenheiro(id) {
    return api.post(`/api/v1/engenheiros/${id}/toggle-ativo/`)
  },
  getEmpresas(params) {
    return api.get('/api/v1/empresas/', { params })
  },
  createEmpresa(data) {
    return api.post('/api/v1/empresas/', data)
  },
  updateEmpresa(id, data) {
    return api.patch(`/api/v1/empresas/${id}/`, data)
  },
  toggleAtivoEmpresa(id) {
    return api.post(`/api/v1/empresas/${id}/toggle-ativo/`)
  },

  // Obras endpoints
  getObras(params) {
    return api.get('/api/v1/obras/', { params })
  },
  getObra(id) {
    return api.get(`/api/v1/obras/${id}/`)
  },

  // Notificações
  getNotificacoesContador() {
    return api.get('/api/v1/notificacoes/contador/')
  },
  getNotificacoes(params) {
    return api.get('/api/v1/notificacoes/', { params })
  },
  marcarNotificacaoLida(id) {
    return api.post(`/api/v1/notificacoes/${id}/marcar-lida/`)
  },
  marcarTodasNotificacoesLidas() {
    return api.post('/api/v1/notificacoes/marcar-todas-lidas/')
  },

  // Painel Público
  getObrasPublicas(params) {
    return api.get('/api/v1/publico/obras/', { params })
  },
  getObraPublicaDetalhe(id) {
    return api.get(`/api/v1/publico/obras/${id}/`)
  },
}
