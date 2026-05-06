import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'node:path'
import { loadEnv } from 'vite'

function buildOptionalProxy(target?: string) {
  if (!target) {
    return undefined
  }

  const proxies = {
    '/__api': {
      target,
      changeOrigin: true,
      secure: false,
      rewrite: (path: string) => path.replace(/^\/__api/, ''),
    },
  } as Record<string, { target: string; changeOrigin: boolean; secure: boolean; rewrite?: (path: string) => string }>

  const prefixes = [
    '/health',
    '/catalog',
    '/templates',
    '/core',
    '/abnt',
    '/docs',
    '/projects',
    '/tools',
    '/system',
    '/registry',
    '/engines',
    '/engine',
    '/jobs',
    '/events',
    '/licensing',
    '/billing',
    '/editor',
    '/flora',
    '/naiade',
    '/stadium',
    '/topos',
    '/vesta',
    '/saturno',
    '/mercurio',
    '/atlas',
    '/chronos',
    '/hermes',
    '/gaia',
    '/hephaestus',
    '/structural',
    '/electrical',
    '/hydraulic',
    '/interior',
    '/apolo',
    '/solar-systems',
    '/athena',
    '/minerva',
    '/urban',
    '/plugins',
    '/admin',
  ]

  prefixes.forEach((prefix) => {
    proxies[prefix] = {
      target,
      changeOrigin: true,
      secure: false,
    }
  })

  return proxies
}

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const appMode = String(env.VITE_AURION_APP_MODE || (env.VITE_AURION_PUBLIC_DEMO === 'true' ? 'demo' : 'full')).toLowerCase()
  const demoBuild = appMode === 'demo' || appMode === 'public_demo'

  return {
  plugins: [
    {
      name: 'aurion-runtime-config-bootstrap',
      transformIndexHtml(html) {
        return {
          html,
          tags: [
            {
              tag: 'script',
              attrs: {
                src: '/aurion-runtime-config.js',
              },
              injectTo: 'head-prepend',
            },
          ],
        }
      },
    },
    react(),
  ],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 3000,
    host: true,
    proxy: buildOptionalProxy(process.env.AURION_DEV_PROXY_TARGET),
  },
  build: {
    outDir: 'dist',
    sourcemap: !demoBuild,
    rollupOptions: {
      output: {
        manualChunks: {
          react: ['react', 'react-dom'],
          query: ['@tanstack/react-query'],
          three: [
            'three',
            'three/addons/controls/OrbitControls.js',
            'three/addons/loaders/GLTFLoader.js',
            'three/addons/utils/SkeletonUtils.js',
          ],
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
    exclude: ['node_modules', 'dist', 'tests/e2e/**'],
  },
  }
})
