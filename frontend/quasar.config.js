/* eslint-env node */

const { configure } = require('quasar/wrappers')

module.exports = configure(function (ctx) {
  return {
    boot: [
      'axios',
      'pinia',
      'identidade'
    ],

    css: [
      'app.scss'
    ],

    extras: [
      'roboto-font',
      'material-icons',
      'material-icons-outlined'
    ],

    build: {
      target: {
        browser: ['es2019', 'edge88', 'firefox78', 'chrome87', 'safari13.1'],
        node: 'node20'
      },
      vueRouterMode: 'history',
      env: {
        VITE_API_URL: process.env.VITE_API_URL !== undefined
          ? process.env.VITE_API_URL
          : (ctx.dev ? 'http://localhost:8000' : '')
      }
    },

    devServer: {
      open: false,
      port: 8080
    },

    framework: {
      config: {
        brand: {
          primary: '#21376b',
          secondary: '#007abb',
          accent: '#198754',
          dark: '#1c1c1c',
          positive: '#198754',
          negative: '#dc3545',
          info: '#007abb',
          warning: '#ffc107'
        },
        notify: {
          position: 'top-right',
          timeout: 3000
        }
      },

      plugins: [
        'Notify',
        'Dialog',
        'Loading'
      ]
    },

    animations: [],

    pwa: {
      workboxMode: 'generateSW',
      injectPwaMetaTags: true,
      swFilename: 'sw.js',
      manifestFilename: 'manifest.json',
      useCredentialsForManifestTag: false,
      workboxOptions: {
        // Cache estáticos com estratégia cache-first
        runtimeCaching: [
          {
            urlPattern: /^https?:\/\/.*\/api\//,
            handler: 'NetworkFirst',
            options: {
              cacheName: 'api-cache',
              networkTimeoutSeconds: 10,
              expiration: {
                maxEntries: 50,
                maxAgeSeconds: 5 * 60, // 5 minutos
              },
            },
          },
          {
            urlPattern: /\.(png|jpg|jpeg|svg|gif|webp|ico)$/,
            handler: 'CacheFirst',
            options: {
              cacheName: 'images-cache',
              expiration: {
                maxEntries: 100,
                maxAgeSeconds: 7 * 24 * 60 * 60, // 7 dias
              },
            },
          },
        ],
        skipWaiting: true,
        clientsClaim: true,
      },
      manifest: {
        name: 'Controle de Obras',
        short_name: 'DDO',
        description: 'Sistema web para fiscalização e registro de obras públicas',
        display: 'standalone',
        orientation: 'portrait',
        background_color: '#21376b',
        theme_color: '#21376b',
        lang: 'pt-BR',
        start_url: '/',
        scope: '/',
        icons: [
          {
            src: 'icons/icon-128x128.png',
            sizes: '128x128',
            type: 'image/png'
          },
          {
            src: 'icons/icon-192x192.png',
            sizes: '192x192',
            type: 'image/png',
            purpose: 'any maskable'
          },
          {
            src: 'icons/icon-256x256.png',
            sizes: '256x256',
            type: 'image/png'
          },
          {
            src: 'icons/icon-384x384.png',
            sizes: '384x384',
            type: 'image/png'
          },
          {
            src: 'icons/icon-512x512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'any maskable'
          }
        ]
      }
    }
  }
})
