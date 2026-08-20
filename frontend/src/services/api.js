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
  getEngenheiro(id) {
    return api.get(`/api/v1/engenheiros/${id}/`)
  },
  createEngenheiro(data) {
    return api.post('/api/v1/engenheiros/', data)
  },
  updateEngenheiro(id, data) {
    return api.patch(`/api/v1/engenheiros/${id}/`, data)
  },
  deleteEngenheiro(id) {
    return api.delete(`/api/v1/engenheiros/${id}/`)
  },
  toggleAtivoEngenheiro(id) {
    return api.post(`/api/v1/engenheiros/${id}/toggle-ativo/`)
  },
  getEmpresas(params) {
    return api.get('/api/v1/empresas/', { params })
  },
  getEmpresa(id) {
    return api.get(`/api/v1/empresas/${id}/`)
  },
  createEmpresa(data) {
    return api.post('/api/v1/empresas/', data)
  },
  updateEmpresa(id, data) {
    return api.patch(`/api/v1/empresas/${id}/`, data)
  },
  deleteEmpresa(id) {
    return api.delete(`/api/v1/empresas/${id}/`)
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
  createObra(data) {
    return api.post('/api/v1/obras/', data)
  },
  updateObra(id, data) {
    return api.patch(`/api/v1/obras/${id}/`, data)
  },
  deleteObra(id) {
    return api.delete(`/api/v1/obras/${id}/`)
  },
  vincularEngenheiro(obraId, engenheiroId) {
    return api.post(`/api/v1/obras/${obraId}/vincular-engenheiro/`, { engenheiro_id: engenheiroId })
  },
  desvincularEngenheiro(obraId, engenheiroId) {
    return api.post(`/api/v1/obras/${obraId}/desvincular-engenheiro/`, { engenheiro_id: engenheiroId })
  },
  getObraDashboard(id) {
    return api.get(`/api/v1/obras/${id}/dashboard/`)
  },
  getDashboardGeral() {
    return api.get('/api/v1/obras/dashboard-geral/')
  },

  // Orçamentos
  getOrcamento(obraId) {
    return api.get(`/api/v1/obras/${obraId}/orcamento/`)
  },
  importarOrcamento(obraId, formData, params) {
    return api.post(`/api/v1/obras/${obraId}/orcamento/importar/`, formData, {
      params,
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  configurarReajusteOrcamento(obraId, data) {
    return api.patch(`/api/v1/obras/${obraId}/orcamento/reajuste/`, data)
  },
  getOrcamentoResumo(obraId) {
    return api.get(`/api/v1/obras/${obraId}/orcamento/resumo/`)
  },
  updateItemOrcamento(itemId, data) {
    return api.patch(`/api/v1/orcamentos/itens/${itemId}/`, data)
  },
  deleteItemOrcamento(itemId) {
    return api.delete(`/api/v1/orcamentos/itens/${itemId}/`)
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
