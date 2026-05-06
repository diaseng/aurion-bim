# Quick Start — Local LLM no Windows (AURION BIM)

**Tempo total:** ~30 minutos  
**Dificuldade:** Fácil  
**Resultado:** Continue.dev + Ollama rodando localmente  

---

## ⚡ 5 Passos

### 1️⃣ Baixar Ollama (5 min)

```
Ir para: https://ollama.ai/download/windows
Clicar em "Download"
Executar instalador
Seguir steps padrão (Next > Install)
```

**Verificar instalação:**
```powershell
ollama --version
```

Deve mostrar algo como:
```
ollama version is 0.x.x
```

---

### 2️⃣ Baixar Modelos (15 min)

Abrir PowerShell:

```powershell
# Modelo principal (4.7GB)
ollama pull qwen2.5-coder:7b

# Modelo rápido (900MB)
ollama pull qwen2.5-coder:1.5b

# Listar modelos
ollama list
```

**Output esperado:**
```
NAME                        ID              SIZE      MODIFIED
qwen2.5-coder:7b            abc123...       4.7GB     1 minute ago
qwen2.5-coder:1.5b          def456...       0.9GB     1 minute ago
```

---

### 3️⃣ Testar Ollama (5 min)

```powershell
# Iniciar servidor
ollama serve

# Em outra janela PowerShell (Ctrl+T no VSCode):
ollama run qwen2.5-coder:7b "Explain what is a REST API in one sentence"

# Deve responder em 2-5 segundos
```

---

### 4️⃣ Instalar Continue.dev (3 min)

No VSCode:

```
1. Ctrl+Shift+X (Extensions)
2. Buscar: "Continue"
3. Clicar: "Continue - Codepilot"
4. Instalar (Latest)
5. Reload VSCode
```

---

### 5️⃣ Configurar Continue (2 min)

Copiar arquivo de configuração:

**Localizacao:** `%APPDATA%\Code\User\settings.json`

Ou abrir Continue settings:
- VSCode > Shift+Ctrl+K Ctrl+P > "Continue: Open Config"

**Cole esse JSON:**

```json
{
  "models": [
    {
      "title": "Ollama Qwen2.5 (7B)",
      "provider": "ollama",
      "model": "qwen2.5-coder:7b",
      "apiBase": "http://localhost:11434",
      "contextLength": 4096
    },
    {
      "title": "Ollama Qwen2.5 Lite (1.5B)",
      "provider": "ollama",
      "model": "qwen2.5-coder:1.5b",
      "apiBase": "http://localhost:11434",
      "contextLength": 2048
    }
  ],
  "tabAutocompleteModel": {
    "title": "Ollama Lite",
    "provider": "ollama",
    "model": "qwen2.5-coder:1.5b",
    "apiBase": "http://localhost:11434"
  }
}
```

---

## ✅ Verificação Final

```
1. Ollama rodando?
   $ ollama list
   ✅ Deve listar modelos

2. Continue configurado?
   VSCode > Continue icon > Chat open
   ✅ Deve conectar

3. Enviar mensagem de teste:
   "hello"
   ✅ Deve responder em 1-2 segundos
```

---

## 🎯 Próximos Passos

### Adicionar Slash Commands

Editar `~/.continue/config.json` (mesmo arquivo acima) e adicionar:

```json
{
  "models": [...],
  "slashCommands": [
    {
      "name": "diff",
      "description": "Revisar mudanças"
    },
    {
      "name": "error",
      "description": "Explicar erro"
    },
    {
      "name": "test",
      "description": "Gerar teste"
    }
  ]
}
```

Copiar prompts completos de: [docs/LOCAL_LLM_PROMPTS.md](LOCAL_LLM_PROMPTS.md)

---

## 🔧 Troubleshooting Rápido

### ❌ "ollama: command not found"
```
Reboot Windows (instalador pode não ter adicionado ao PATH)
ou
Adicionar ao PATH: `%LOCALAPPDATA%\Ollama`
```

### ❌ "Connection refused on 11434"
```powershell
# Verificar se Ollama está rodando
Get-Process ollama

# Se não estiver:
ollama serve
```

### ❌ "Continue não conecta"
```
1. Verificar apiBase: http://localhost:11434 (SEM trailing slash)
2. Reboot VSCode (Ctrl+Shift+P > Reload Window)
3. Verificar firewall Windows (permitir ollama.exe)
```

### ❌ Modelo muito lento
```
Usar 1.5B ao invés de 7B para tarefas rápidas:
- Autocomplete
- Resumo de logs
- Explicação rápida
```

---

## 📊 Performance Esperada

| Tarefa | Tempo | Modelo |
|--------|-------|--------|
| Autocomplete | <1s | 1.5B |
| Explicar erro | 2-5s | 7B |
| Revisar código | 3-8s | 7B |
| Resumir logs | 2-3s | 1.5B |

---

## 💡 Dicas Rápidas

### Continue Shortcuts
```
Ctrl+K       → Abrir chat
Ctrl+L       → Clear chat
@-symbol    → Mention files/context
/command    → Slash commands
```

### Usar modelos diferentes
```
Continue chat sempre usa 7B (melhor qualidade)
Tab autocomplete usa 1.5B (mais rápido)

Pode mudar em config.json
```

---

## 📚 Documentação Completa

Para mais detalhes:
- [docs/local_llm_codex_pipeline.md](local_llm_codex_pipeline.md) ← Setup completo
- [docs/reports/local_llm_intel_tools.md](reports/local_llm_intel_tools.md) ← Otimizações
- [docs/LOCAL_LLM_PROMPTS.md](LOCAL_LLM_PROMPTS.md) ← Prompts customizados

---

**✅ Pronto!** Seu LLM local está rodando. Comece com `/diff` ou `/error` no Continue Chat.

**Próximo:** Integrar com workflow Codex em `docs/local_llm_codex_pipeline.md` (Seção "Integration with Codex Workflow")
