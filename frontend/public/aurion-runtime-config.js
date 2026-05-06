(function bootstrapAurionRuntimeConfig() {
  var current = window.__AURION_RUNTIME_CONFIG__ || {}
  var host = window.location.hostname || '127.0.0.1'
  var isLocalRuntime = host === '127.0.0.1' || host === 'localhost'
  var params = new URLSearchParams(window.location.search || '')
  var isDemoRuntime = current.appMode === 'demo' || current.runtimeMode === 'public_demo' || params.get('demo') === 'public' || params.get('appMode') === 'demo' || host.endsWith('.hf.space')
  var defaultApiBaseUrl = isDemoRuntime ? '' : isLocalRuntime ? 'http://' + host + ':8000' : ''
  var next = {
    apiBaseUrl: current.apiBaseUrl || defaultApiBaseUrl,
    runtimeMode: current.runtimeMode || (isDemoRuntime ? 'public_demo' : isLocalRuntime ? 'static' : 'browser'),
    desktopMode: Boolean(current.desktopMode || false),
    disablePrivateApis: Boolean(current.disablePrivateApis || isDemoRuntime),
    mockBackend: Boolean(current.mockBackend || isDemoRuntime),
    browserMockBackend: Boolean(current.browserMockBackend || (isDemoRuntime && isLocalRuntime)),
  }

  if (current.appMode || isDemoRuntime) {
    next.appMode = current.appMode || 'demo'
  }

  window.__AURION_RUNTIME_CONFIG__ = Object.assign({}, current, next)
})()
