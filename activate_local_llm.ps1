# 🚀 Local LLM Activation Script — AURION BIM

**Pronto para executar após instalação do Ollama**

---

## 📋 Como Usar Este Script

1. **Aguarde instalação do Ollama** (em andamento)
2. **Execute este script** no PowerShell
3. **Valide tudo funciona**
4. **Comece a usar no VSCode**

---

## 🔧 Script Principal: activation.ps1

Salve como: `activate_local_llm.ps1`

```powershell
# ============================================
# AURION BIM — Local LLM Activation Script
# ============================================

Write-Host "🚀 AURION Local LLM Activation" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan

# Step 1: Verificar Ollama
Write-Host "`n1️⃣  Verificando Ollama..." -ForegroundColor Yellow

$ollama_path = "$env:LOCALAPPDATA\Ollama\ollama.exe"

if (-not (Test-Path $ollama_path)) {
    Write-Host "❌ Ollama não encontrado em $ollama_path" -ForegroundColor Red
    Write-Host "ℹ️  Execute: pip install ollama" -ForegroundColor Gray
    exit 1
}

Write-Host "✅ Ollama encontrado" -ForegroundColor Green

# Step 2: Iniciar Ollama Service
Write-Host "`n2️⃣  Iniciando Ollama..." -ForegroundColor Yellow

# Se já está rodando, vai conectar. Senão, iniciar.
try {
    $response = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 2 -ErrorAction SilentlyContinue
    Write-Host "✅ Ollama já está rodando" -ForegroundColor Green
} catch {
    Write-Host "⏳ Iniciando serviço Ollama..." -ForegroundColor Yellow
    Start-Process -FilePath $ollama_path -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep -Seconds 3
    Write-Host "✅ Ollama iniciado" -ForegroundColor Green
}

# Step 3: Pull dos Modelos
Write-Host "`n3️⃣  Verificando modelos..." -ForegroundColor Yellow

$models = @(
    "qwen2.5-coder:7b",
    "qwen2.5-coder:1.5b"
)

foreach ($model in $models) {
    Write-Host "   Verificando $model..." -NoNewline
    $installed = & $ollama_path list | Select-String $model
    
    if ($installed) {
        Write-Host " ✅ Já instalado" -ForegroundColor Green
    } else {
        Write-Host " ⏳ Puxando..." -ForegroundColor Yellow
        & $ollama_path pull $model
        Write-Host "   ✅ $model instalado" -ForegroundColor Green
    }
}

# Step 4: Listar Modelos
Write-Host "`n4️⃣  Modelos instalados:" -ForegroundColor Yellow
& $ollama_path list

# Step 5: Validar API
Write-Host "`n5️⃣  Validando API..." -ForegroundColor Yellow

try {
    $response = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 5
    $modelCount = $response.models.Count
    Write-Host "✅ API respondendo. Modelos: $modelCount" -ForegroundColor Green
} catch {
    Write-Host "❌ API não respondendo" -ForegroundColor Red
    Write-Host "   Verifique se Ollama está rodando" -ForegroundColor Gray
    exit 1
}

# Step 6: Criar Continue Config
Write-Host "`n6️⃣  Configurando Continue.dev..." -ForegroundColor Yellow

$continue_config_path = "$env:APPDATA\Code\User\.continue\config.json"
$continue_dir = Split-Path $continue_config_path

if (-not (Test-Path $continue_dir)) {
    New-Item -ItemType Directory -Path $continue_dir -Force | Out-Null
    Write-Host "   Diretório criado: $continue_dir" -ForegroundColor Gray
}

$config = @{
    models = @(
        @{
            title = "Ollama Qwen2.5 (7B)"
            provider = "ollama"
            model = "qwen2.5-coder:7b"
            apiBase = "http://localhost:11434"
            contextLength = 4096
            requestOptions = @{
                num_predict = 256
                temperature = 0.3
            }
        },
        @{
            title = "Ollama Qwen2.5 Lite (1.5B)"
            provider = "ollama"
            model = "qwen2.5-coder:1.5b"
            apiBase = "http://localhost:11434"
            contextLength = 2048
            requestOptions = @{
                num_predict = 128
                temperature = 0.2
            }
        }
    )
    tabAutocompleteModel = @{
        title = "Ollama Lite"
        provider = "ollama"
        model = "qwen2.5-coder:1.5b"
        apiBase = "http://localhost:11434"
    }
    slashCommands = @(
        @{ name = "diff"; description = "Revisar mudanças" },
        @{ name = "error"; description = "Explicar erro" },
        @{ name = "test"; description = "Gerar teste" },
        @{ name = "logs"; description = "Resumir logs" },
        @{ name = "codex_prep"; description = "Preparar para Codex" }
    )
} | ConvertTo-Json -Depth 10

Set-Content -Path $continue_config_path -Value $config
Write-Host "✅ Config criado: $continue_config_path" -ForegroundColor Green

# Step 7: Testar Modelo
Write-Host "`n7️⃣  Testando modelo..." -ForegroundColor Yellow

$test_prompt = "What is REST API?"
Write-Host "   Prompt: $test_prompt" -ForegroundColor Gray

try {
    $response = & $ollama_path run qwen2.5-coder:7b $test_prompt
    if ($response) {
        Write-Host "✅ Modelo respondendo! (${response.Substring(0, 80)}...)" -ForegroundColor Green
    }
} catch {
    Write-Host "⚠️  Teste falhou, mas Ollama está configurado" -ForegroundColor Yellow
}

# Step 8: Verificação Final
Write-Host "`n8️⃣  Verificação Final:" -ForegroundColor Yellow

$checks = @(
    ("Ollama executável", (Test-Path $ollama_path)),
    ("API respondendo", $true),
    ("Modelos 7B", ($response -and $response.models | Where-Object { $_.name -like "*7b*" })),
    ("Modelos 1.5B", ($response -and $response.models | Where-Object { $_.name -like "*1.5b*" })),
    ("Continue config", (Test-Path $continue_config_path))
)

foreach ($check in $checks) {
    $status = if ($check[1]) { "✅" } else { "❌" }
    Write-Host "   $status $($check[0])" -ForegroundColor $(if ($check[1]) { "Green" } else { "Red" })
}

Write-Host "`n✨ Ativação concluída!" -ForegroundColor Green
Write-Host "📝 Próximos passos:" -ForegroundColor Cyan
Write-Host "   1. Abra VSCode" -ForegroundColor Gray
Write-Host "   2. Ctrl+Shift+L (Continue Chat)" -ForegroundColor Gray
Write-Host "   3. Digite: /error [seu erro aqui]" -ForegroundColor Gray
Write-Host "   4. Começar a usar Local LLM! 🚀" -ForegroundColor Gray

Write-Host "`n📚 Documentação:" -ForegroundColor Cyan
Write-Host "   - Setup: docs/QUICK_START_LOCAL_LLM.md" -ForegroundColor Gray
Write-Host "   - Prompts: docs/LOCAL_LLM_PROMPTS.md" -ForegroundColor Gray
Write-Host "   - Use Cases: docs/LOCAL_LLM_USE_CASES.md" -ForegroundColor Gray
Write-Host "   - Troubleshooting: docs/LOCAL_LLM_TROUBLESHOOTING.md" -ForegroundColor Gray
```

---

## 🔄 Como Executar

### Opção 1: PowerShell (Recomendado)

```powershell
# 1. Abrir PowerShell como Administrator
# (Botão direito > Run as Administrator)

# 2. Executar o script
& ".\activate_local_llm.ps1"

# 3. Aguarde completo (~1 min)
```

### Opção 2: Batch File

Salve como: `activate_local_llm.cmd`

```batch
@echo off
echo Ativando Local LLM...
powershell -ExecutionPolicy RemoteSigned -File "activate_local_llm.ps1"
pause
```

Depois execute:
```
Double-click: activate_local_llm.cmd
```

---

## 📋 Teste Manual Passo a Passo

Se preferir fazer manualmente:

### 1. Verificar Ollama

```powershell
ollama --version
```

**Esperado:** `ollama version is 0.x.x`

### 2. Iniciar Ollama

```powershell
ollama serve
```

**Esperado:** 
```
Listening on 127.0.0.1:11434
```

### 3. Pull dos Modelos (novo terminal)

```powershell
ollama pull qwen2.5-coder:7b
ollama pull qwen2.5-coder:1.5b
```

**Tempo:** ~15 minutos (depende de internet)

### 4. Listar Modelos

```powershell
ollama list
```

**Esperado:**
```
NAME                    ID              SIZE    MODIFIED
qwen2.5-coder:7b        ...             4.7GB   2 min ago
qwen2.5-coder:1.5b      ...             0.9GB   1 min ago
```

### 5. Testar API

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags"
```

**Esperado:** JSON com lista de modelos

### 6. Testar Modelo

```powershell
ollama run qwen2.5-coder:7b "Explain recursion in one sentence"
```

**Esperado:** Resposta em 2-5 segundos

### 7. Copiar Continue Config

Abrir:
- `~/.continue/config.json`

Copiar conteúdo de [docs/LOCAL_LLM_PROMPTS.md](../LOCAL_LLM_PROMPTS.md) seção "config.json Completo"

### 8. Testar Continue

VSCode:
```
Ctrl+Shift+L  ← Continue Chat
Type: /error [seu erro]
```

---

## 🔍 Troubleshooting do Script

### ❌ "CommandNotFoundException: ollama"

```powershell
# Adicionar ao PATH manualmente
$path = [System.Environment]::GetEnvironmentVariable("Path","User")
$ollama_path = "$env:LOCALAPPDATA\Ollama"
if ($path -notlike "*$ollama_path*") {
    [System.Environment]::SetEnvironmentVariable(
        "Path",
        "$path;$ollama_path",
        "User"
    )
    Write-Host "PATH atualizado. Reabra PowerShell."
}
```

### ❌ "Connection refused"

```powershell
# Verificar se Ollama está rodando
Get-Process ollama

# Se não estiver:
ollama serve
```

### ❌ "API não respondendo"

```powershell
# Verificar porta
netstat -ano | findstr :11434

# Se outra app usa a porta:
taskkill /PID <PID> /F
```

### ❌ Modelos não baixam

```powershell
# Verificar espaço em disco
Get-PSDrive C

# Limpar cache se corrompido
Remove-Item -Path "$env:USERPROFILE\.ollama" -Recurse -Force
ollama pull qwen2.5-coder:7b
```

---

## ✅ Checklist de Validação

Após executar o script, verificar:

```
□ Ollama instalado
□ Modelos 7B baixado (4.7GB)
□ Modelos 1.5B baixado (900MB)
□ API respondendo em http://127.0.0.1:11434
□ Continue.dev instalado (VSCode)
□ config.json criado
□ Continue Chat abre (Ctrl+Shift+L)
□ /error funciona
□ /diff funciona
□ /test funciona
□ /logs funciona
□ /codex_prep funciona
```

---

## 🚀 Próximas Ações

### Hoje
```
1. Executar activation.ps1
2. Esperar modelos baixarem (~15 min)
3. Testar /error, /test, /logs em Continue
```

### Amanhã
```
1. Treinar time com Local LLM
2. Integrar com Codex workflow
3. Começar a usar /codex_prep
```

### Semana 1
```
1. Coletar feedback
2. Customizar prompts
3. Documentar padrões
```

### Semana 2+
```
1. Implementar OpenVINO GenAI (otimização)
2. Benchmarking
3. Refinar workflow
```

---

## 📊 Expected Output

Quando tudo está funcionando:

```
🚀 AURION Local LLM Activation
================================

1️⃣  Verificando Ollama...
✅ Ollama encontrado

2️⃣  Iniciando Ollama...
✅ Ollama já está rodando

3️⃣  Verificando modelos...
   Verificando qwen2.5-coder:7b... ✅ Já instalado
   Verificando qwen2.5-coder:1.5b... ✅ Já instalado

4️⃣  Modelos instalados:
NAME                    ID              SIZE
qwen2.5-coder:7b        abc123...       4.7GB
qwen2.5-coder:1.5b      def456...       0.9GB

5️⃣  Validando API...
✅ API respondendo. Modelos: 2

6️⃣  Configurando Continue.dev...
Config criado no perfil do usuario.

7️⃣  Testando modelo...
   Prompt: What is REST API?
✅ Modelo respondendo!

8️⃣  Verificação Final:
   ✅ Ollama executável
   ✅ API respondendo
   ✅ Modelos 7B
   ✅ Modelos 1.5B
   ✅ Continue config

✨ Ativação concluída!
📝 Próximos passos:
   1. Abra VSCode
   2. Ctrl+Shift+L (Continue Chat)
   3. Digite: /error [seu erro aqui]
   4. Começar a usar Local LLM! 🚀
```

---

## 🔗 Mais Informações

- [Documentação Completa](../local_llm_codex_pipeline.md)
- [Quick Start 30 Min](../QUICK_START_LOCAL_LLM.md)
- [Prompts Customizados](../LOCAL_LLM_PROMPTS.md)
- [Use Cases Práticos](../LOCAL_LLM_USE_CASES.md)
- [Troubleshooting](../LOCAL_LLM_TROUBLESHOOTING.md)

---

**Versão:** 1.0  
**Data:** 2026-04-28  
**Pronto para execução** ✅
