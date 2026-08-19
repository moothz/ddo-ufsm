const routes = [
  // Rotas Públicas (sem login)
  {
    path: '/',
    component: () => import('layouts/PublicLayout.vue'),
    children: [
      { path: '', redirect: '/obras' },
      { path: 'obras', component: () => import('pages/publico/ObrasPublicasPage.vue') },
      { path: 'obras/:id', component: () => import('pages/publico/ObraPublicaDetalhe.vue') },
    ]
  },

  // Rota de Autenticação
  {
    path: '/login',
    component: () => import('layouts/AuthLayout.vue'),
    children: [
      { path: '', component: () => import('pages/LoginPage.vue') }
    ]
  },

  // Rotas Autenticadas (PROINFRA, Engenheiro, Empresa)
  {
    path: '/app',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/app/dashboard' },
      { path: 'dashboard', component: () => import('pages/admin/DashboardGeral.vue') },
    ]
  },

  // Perfil do Usuário (Comum a todos autenticados)
  {
    path: '/perfil',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', component: () => import('pages/PerfilPage.vue') }
    ]
  },

  // Páginas do Administrador PROINFRA
  {
    path: '/admin',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true, role: 'proinfra' },
    children: [
      { path: 'dashboard', component: () => import('pages/admin/DashboardGeral.vue') },
      { path: 'obras', component: () => import('pages/admin/ObrasList.vue') },
    ]
  },

  // Páginas do Engenheiro
  {
    path: '/engenheiro',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true, role: 'engenheiro' },
    children: [
      { path: 'obras', component: () => import('pages/engenheiro/MinhasObras.vue') },
    ]
  },

  // Páginas da Empresa
  {
    path: '/empresa',
    component: () => import('layouts/MainLayout.vue'),
    meta: { requiresAuth: true, role: 'empresa' },
    children: [
      { path: 'obras', component: () => import('pages/empresa/MinhasObras.vue') },
      { path: 'diarios/publicar', component: () => import('pages/empresa/DiarioPublicar.vue') },
    ]
  },

  // 404 Not Found
  {
    path: '/:catchAll(.*)*',
    component: () => import('pages/ErrorNotFound.vue')
  }
]

export default routes
