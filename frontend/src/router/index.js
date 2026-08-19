import { route } from 'quasar/wrappers'
import { createRouter, createMemoryHistory, createWebHistory, createWebHashHistory } from 'vue-router'
import routes from './routes'

export default route(function (/* { store, ssrContext } */) {
  const createHistory = process.env.SERVER
    ? createMemoryHistory
    : (process.env.VUE_ROUTER_MODE === 'history' ? createWebHistory : createWebHashHistory)

  const Router = createRouter({
    scrollBehavior: () => ({ left: 0, top: 0 }),
    routes,
    history: createHistory(process.env.VUE_ROUTER_BASE)
  })

  Router.beforeEach((to, from, next) => {
    const token = localStorage.getItem('access_token')
    const userStr = localStorage.getItem('user')
    const user = userStr ? JSON.parse(userStr) : null

    if (to.meta.requiresAuth && !token) {
      next({ path: '/login', query: { redirect: to.fullPath } })
    } else if (to.path === '/login' && token) {
      // Redireciona para o painel correspondente ao tipo de usuário
      if (user?.tipo === 'proinfra') next('/admin/dashboard')
      else if (user?.tipo === 'engenheiro') next('/engenheiro/obras')
      else if (user?.tipo === 'empresa') next('/empresa/obras')
      else next('/obras')
    } else if (to.meta.role && user && user.tipo !== to.meta.role && user.tipo !== 'proinfra') {
      // Impede que Empresa acesse rotas de Engenheiro e vice-versa
      if (user.tipo === 'engenheiro') next('/engenheiro/obras')
      else if (user.tipo === 'empresa') next('/empresa/obras')
      else next('/obras')
    } else {
      next()
    }
  })

  return Router
})
