# Troubleshooting & Optimization Guide — Local LLM

**Guia prático para resolver problemas comuns e otimizar performance.**

---

## 🔧 Troubleshooting Quick Reference

### Ollama

#### ❌ "ollama: command not found"

**Cause:** Instalador não adicionou ao PATH

**Solutions:**

```powershell
# Option 1: Reboot Windows (mais comum resolve)
shutdown /r /t 0

# Option 2: Adicionar ao PATH manualmente
$Path = [System.Environment]::GetEnvironmentVariable("Path","Machine")
$NewPath = $Path + ";$env:LOCALAPPDATA\Ollama"
[System.Environment]::SetEnvironmentVariable("Path",$NewPath,"Machine")
refreshenv

# Option 3: Usar path completo
& "$env:LOCALAPPDATA\Ollama\ollama.exe" --version
```

#### ❌ "Connection refused" (porta 11434)

**Cause:** Ollama não está rodando ou porta bloqueada

**Solutions:**

```powershell
# Step 1: Verificar se Ollama está rodando
Get-Process ollama -ErrorAction SilentlyContinue

# Se não está rodando:
# Option A: Iniciar manualmente
ollama serve

# Option B: Verificar se outra aplicação usa porta 11434
netstat -ano | findstr :11434
# Se houver, matar o processo:
taskkill /PID <PID> /F

# Option C: Usar porta diferente
# Editar config de Continue para "apiBase": "http://localhost:11435"
# E iniciar Ollama em porta diferente:
$env:OLLAMA_PORT=11435; ollama serve
```

#### ❌ Modelo não carrega ou demora muito

**Cause:** Download incompleto, modelo corrompido, ou espaço em disco insuficiente

**Solutions:**

```powershell
# Step 1: Verificar espaço em disco
Get-PSDrive C

# Precisa de ~25GB para 2 modelos

# Step 2: Limpar modelos corrompidos
ollama rm qwen2.5-coder:7b
ollama pull qwen2.5-coder:7b

# Step 3: Verificar integridade
ollama list

# Step 4: Se tudo falhar, remover cache
# Localização cache: $env:USERPROFILE\.ollama
Remove-Item -Path "$env:USERPROFILE\.ollama" -Recurse -Force
ollama pull qwen2.5-coder:7b  # Fazer download novamente
```

#### ❌ Ollama consome muita memória

**Cause:** Modelo muito grande ou múltiplas instâncias rodando

**Solutions:**

```powershell
# Step 1: Verificar memória
Get-Process ollama | Select-Object Name, WorkingSet

# Step 2: Listar modelos carregados
ollama ps

# Step 3: Fazer unload de modelos não usados
ollama unload

# Step 4: Usar modelo menor
# Switch para 1.5B no Continue config

# Step 5: Limitar contexto (reduz memória)
# No config.json:
"contextLength": 2048  # Default 4096

# Step 6: Limitar CPU threads
$env:OLLAMA_NUM_THREAD=4; ollama serve  # Default = todos os cores
```

---

### Continue.dev

#### ❌ Continue não conecta com Ollama

**Cause:** apiBase incorreta, Ollama não rodando, ou config.json errado

**Solutions:**

```json
// VERIFICAR config.json em ~/.continue/config.json

// ❌ ERRADO
{
  "apiBase": "http://localhost:11434/"  // Tem trailing slash
}

// ✅ CORRETO
{
  "apiBase": "http://localhost:11434"   // SEM trailing slash
}

// ✅ TAMBÉM CORRETO
{
  "apiBase": "http://127.0.0.1:11434"   // Localhost alternativo
}
```

**Manual troubleshooting:**

```powershell
# Step 1: Verificar se Ollama está respondendo
Invoke-RestMethod -Uri "http://localhost:11434/api/tags"
# Deve retornar lista de modelos

# Step 2: Testar com curl
curl http://localhost:11434/api/tags

# Step 3: Se não responder, reiniciar Ollama
Get-Process ollama | Stop-Process -Force
ollama serve
```

#### ❌ Respostas muito lentas

**Cause:** Modelo grande, CPU fraca, ou modelo carregado com outro (memória)

**Solutions:**

```
1. Usar modelo 1.5B para tarefas rápidas
   /error → usa 1.5B (mais rápido)

2. Reduzir context length
   "contextLength": 1024  // Default 4096

3. Reduce temperature
   "temperature": 0.2  // Mais rápido que 0.7

4. Desabilitar outras aplicações
   - Fechar navegadores
   - Fechar IDEs
   - Fechar processamentos em background

5. Otimizar com OpenVINO GenAI
   Ver: docs/reports/local_llm_intel_tools.md
```

#### ❌ Autocomplete não funciona

**Cause:** `tabAutocompleteModel` não configurado corretamente

**Solutions:**

```json
// config.json deve ter AMBAS:

{
  "models": [
    {
      "title": "Ollama 7B",
      "provider": "ollama",
      "model": "qwen2.5-coder:7b",
      "apiBase": "http://localhost:11434"
    }
  ],
  
  // ← PRECISA DISSO
  "tabAutocompleteModel": {
    "title": "Ollama 1.5B",
    "provider": "ollama",
    "model": "qwen2.5-coder:1.5b",
    "apiBase": "http://localhost:11434"
  }
}
```

#### ❌ Slash commands não aparecem

**Cause:** config.json não tem `slashCommands`

**Solutions:**

```json
{
  "models": [...],
  "slashCommands": [  // ← Adicionar isso
    {
      "name": "diff",
      "description": "Revisar mudanças",
      "prompt": "[prompt aqui]"
    }
  ]
}
```

---

## ⚡ Optimization Guide

### 1. Aumentar Velocidade com OpenVINO GenAI

**Ganho esperado:** 30-50% mais rápido

**Setup (30 min):**

```bash
# 1. Instalar OpenVINO
pip install openvino-genai

# 2. Converter modelo para formato otimizado
# (Documento no: docs/reports/local_llm_intel_tools.md)

# 3. Usar modelo convertido com Ollama
# (Requer Ollama 0.3+)
```

**Impacto:**
```
Antes: 5s para /error
Depois: 2-3s para /error ✅
```

### 2. Reduzir Latência (Autocomplete)

**Ganho esperado:** Autocomplete <100ms

**Setup:**

```json
{
  "tabAutocompleteModel": {
    "title": "Ollama Lite",
    "provider": "ollama",
    "model": "qwen2.5-coder:1.5b",  // Modelo PEQUENO
    "apiBase": "http://localhost:11434",
    "requestOptions": {
      "num_predict": 50,      // Sugestão curta
      "temperature": 0.2,     // Determinístico
      "top_k": 10             // Menos variação
    }
  }
}
```

**Resultado:**
```
Antes: 1-2s autocomplete
Depois: 100-300ms autocomplete ✅
```

### 3. Economizar Memória (Máquinas com <16GB RAM)

**Setup:**

```json
{
  "models": [
    {
      "title": "Ollama 1.5B Only",
      "provider": "ollama",
      "model": "qwen2.5-coder:1.5b",  // Só 1.5B
      "apiBase": "http://localhost:11434",
      "contextLength": 2048
    }
  ],
  "tabAutocompleteModel": {
    "model": "qwen2.5-coder:1.5b"  // Mesmo modelo
  }
}
```

**Impacto:**
```
Memória Ollama: 16GB → 3GB
Overhead VSCode: 1GB
Total: 4GB (ao invés de 20GB)
```

### 4. CPU Optimization

**Se máquina tem <4 cores:**

```powershell
# Limitar threads de Ollama
$env:OLLAMA_NUM_THREAD=2
ollama serve
```

**Se máquina tem 4-8 cores:**

```powershell
# Default é OK (usa todos cores)
ollama serve
```

**Se máquina tem 8+ cores:**

```powershell
# Usar Optimum Intel para quantização mais agressiva
# Ver: docs/reports/local_llm_intel_tools.md
```

### 5. GPU Acceleration (se tiver GPU NVIDIA)

**Ganho esperado:** 5-10x mais rápido

**Setup:**

```bash
# 1. Instalar NVIDIA Container Toolkit
# (Se usar Docker)

# 2. Ou usar Ollama com suporte CUDA
# (Ollama detection automática em Windows)

# 3. Verificar se GPU foi detectada
ollama -v
# Deve mostrar CUDA version se detectado

# 4. Performance will improve automatically
```

---

## 📊 Performance Benchmarking

### Baseline (CPU-only, sem otimização)

```
Teste: /error com log de 500 linhas

qwen2.5-coder:7b
├─ Tempo: 4-6 segundos
├─ Memória: 16GB
└─ CPU: 100% (todos cores)

qwen2.5-coder:1.5b
├─ Tempo: 1-2 segundos
├─ Memória: 4GB
└─ CPU: 80% (4 cores)
```

### Com OpenVINO GenAI (INT8)

```
Teste: /error com log de 500 linhas

qwen2.5-coder:7b
├─ Tempo: 2-3 segundos   ← 50% mais rápido
├─ Memória: 8GB          ← 50% menos
└─ CPU: 80% (menos picos)

Ganho total: 2-3x mais rápido
```

### Medir Seus Próprios Benchmarks

```powershell
# 1. Criar script de teste
$request = @{
    model = "qwen2.5-coder:7b"
    prompt = "Explain recursion"
    stream = $false
}

# 2. Medir tempo
$start = Get-Date
$response = Invoke-RestMethod -Uri "http://localhost:11434/api/generate" `
    -Method Post -Body ($request | ConvertTo-Json) -ContentType "application/json"
$end = Get-Date

$time = ($end - $start).TotalSeconds
Write-Host "Response time: ${time}s"

# 3. Comparar:
# Antes de otimização: X segundos
# Depois de otimização: Y segundos
# Melhoria: (X/Y)x
```

---

## 🎯 Recomendações por Configuração

### Máquina Fraca (2 cores, 8GB RAM)

```
Recomendação: Usar APENAS 1.5B

config.json:
{
  "models": [{"model": "qwen2.5-coder:1.5b"}],
  "tabAutocompleteModel": {"model": "qwen2.5-coder:1.5b"},
  "requestOptions": {"num_predict": 100, "temperature": 0.2}
}

Esperado:
- Autocomplete: 500ms
- Error explanation: 2-3s
- Memory: 4GB
```

### Máquina Média (4 cores, 16GB RAM)

```
Recomendação: 7B + 1.5B

config.json: [config completo padrão]

Esperado:
- Chat: 3-5s (7B)
- Autocomplete: 300ms (1.5B)
- Memory: 12-16GB
```

### Máquina Forte (8+ cores, 32GB RAM) + GPU

```
Recomendação: 7B + 1.5B + OpenVINO GenAI

Passos:
1. Instalar OpenVINO GenAI
2. Converter modelo para IR
3. Usar com Ollama

Esperado:
- Chat: 1-2s (7B)
- Autocomplete: 100ms (1.5B)
- Memory: 8-12GB (com quantização)
```

---

## 📋 Checklist de Troubleshooting

```
Problema: Lento
□ Usar modelo 1.5B para tarefas rápidas?
□ Context length reduzido (≤2048)?
□ Outras aplicações usando CPU?
□ Ollama rodando em background adequadamente?
□ Considerar OpenVINO GenAI?

Problema: Não conecta
□ Ollama está rodando? (ollama serve)
□ apiBase está http://localhost:11434 (SEM trailing slash)?
□ Firewall bloqueia porta 11434?
□ Modelo está instalado? (ollama list)

Problema: Muito lento para Autocomplete
□ Usando modelo 1.5B para tab?
□ Context length < 2048?
□ Temperature reduzido?
□ Máquina tem recursos suficientes?

Problema: Falta memória
□ Usando modelo 1.5B ao invés de 7B?
□ Context length reduzido?
□ Fechar outras aplicações?
□ Considerar quantização (OpenVINO)?
```

---

## 🚀 Próximos Passos

1. **Quick Fix:**
   - Usar checklist acima para seu problema
   - Reiniciar Ollama/VSCode
   - Testar novamente

2. **Performance Tuning:**
   - Implementar OpenVINO GenAI (docs/reports/local_llm_intel_tools.md)
   - Rodar benchmarks
   - Documentar melhorias

3. **Advanced:**
   - Considerar quantização com Optimum Intel
   - Testar IPEX-LLM (com GPU)
   - Criar monitoring dashboard

---

**Última atualização:** 2026-04-28  
**Versão:** 1.0  
**Contact:** AURION Development Team
