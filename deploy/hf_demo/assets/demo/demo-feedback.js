(function aurionPublicDemoFeedback() {
  if (window.__AURION_FEEDBACK_WIDGET__) return
  window.__AURION_FEEDBACK_WIDGET__ = true

  var style = document.createElement('style')
  style.textContent = [
    '#aurion-feedback-button{position:fixed;right:18px;bottom:18px;z-index:2147483000;border:0;border-radius:8px;background:#0f172a;color:#fff;padding:11px 14px;font:600 14px system-ui,-apple-system,Segoe UI,sans-serif;box-shadow:0 12px 32px rgba(15,23,42,.24);cursor:pointer}',
    '#aurion-feedback-dialog{position:fixed;right:18px;bottom:70px;z-index:2147483000;width:min(380px,calc(100vw - 36px));background:#fff;color:#111827;border:1px solid #d1d5db;border-radius:8px;box-shadow:0 24px 60px rgba(15,23,42,.28);font:14px system-ui,-apple-system,Segoe UI,sans-serif;display:none}',
    '#aurion-feedback-dialog header{display:flex;align-items:center;justify-content:space-between;padding:12px 14px;border-bottom:1px solid #e5e7eb;font-weight:700}',
    '#aurion-feedback-dialog form{display:grid;gap:10px;padding:12px 14px}',
    '#aurion-feedback-dialog label{display:grid;gap:4px;font-size:12px;color:#374151}',
    '#aurion-feedback-dialog textarea,#aurion-feedback-dialog select{width:100%;box-sizing:border-box;border:1px solid #cbd5e1;border-radius:6px;padding:8px;font:13px system-ui,-apple-system,Segoe UI,sans-serif;color:#111827;background:#fff}',
    '#aurion-feedback-dialog textarea{min-height:58px;resize:vertical}',
    '#aurion-feedback-dialog .actions{display:flex;justify-content:flex-end;gap:8px}',
    '#aurion-feedback-dialog button{border:1px solid #cbd5e1;border-radius:6px;background:#fff;color:#111827;padding:8px 10px;font-weight:600;cursor:pointer}',
    '#aurion-feedback-dialog button[type=submit]{background:#0f766e;color:#fff;border-color:#0f766e}',
    '#aurion-feedback-status{min-height:18px;color:#0f766e;font-size:12px}'
  ].join('')
  document.head.appendChild(style)

  var button = document.createElement('button')
  button.id = 'aurion-feedback-button'
  button.type = 'button'
  button.textContent = 'Enviar feedback'

  var dialog = document.createElement('section')
  dialog.id = 'aurion-feedback-dialog'
  dialog.setAttribute('aria-label', 'Feedback Aurion BIM')
  dialog.innerHTML = [
    '<header><span>Feedback da demo</span><button type="button" data-close aria-label="Fechar">x</button></header>',
    '<form>',
    '<label>Voce entendeu o que fazer em menos de 5 segundos?<select name="understood_fast"><option>Sim</option><option>Parcialmente</option><option>Nao</option></select></label>',
    '<label>Em que momento travou?<textarea name="stuck_point"></textarea></label>',
    '<label>Qual modulo pareceu mais util?<select name="most_useful_module"><option>Vesta</option><option>Lares</option><option>Naiade</option><option>Nao sei</option></select></label>',
    '<label>Voce usaria em um projeto real?<select name="real_project_use"><option>Sim</option><option>Talvez</option><option>Nao</option></select></label>',
    '<label>O que faltou para confiar no produto?<textarea name="trust_gap"></textarea></label>',
    '<div id="aurion-feedback-status"></div>',
    '<div class="actions"><button type="button" data-close>Cancelar</button><button type="submit">Enviar</button></div>',
    '</form>'
  ].join('')

  document.body.appendChild(button)
  document.body.appendChild(dialog)

  function setOpen(open) {
    dialog.style.display = open ? 'block' : 'none'
  }

  button.addEventListener('click', function () {
    setOpen(dialog.style.display !== 'block')
  })

  dialog.querySelectorAll('[data-close]').forEach(function (node) {
    node.addEventListener('click', function () {
      setOpen(false)
    })
  })

  dialog.querySelector('form').addEventListener('submit', function (event) {
    event.preventDefault()
    var form = event.currentTarget
    var payload = Object.fromEntries(new FormData(form).entries())
    payload.page = window.location.href
    payload.submitted_at = new Date().toISOString()

    fetch('/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
      .then(function () {
        document.getElementById('aurion-feedback-status').textContent = 'Feedback recebido. Obrigado.'
        form.reset()
      })
      .catch(function () {
        document.getElementById('aurion-feedback-status').textContent = 'Nao foi possivel enviar agora.'
      })
  })
})()
