# Local LLM Prompts Library — AURION BIM

**Arquivo de referência:** Copie e customize os prompts abaixo para Continue.dev.  
**Localização de config:** `~/.continue/config.json`

---

## 📦 Como Usar

### 1. Adicionar Slash Command ao config.json

```json
{
  "slashCommands": [
    {
      "name": "diff",
      "description": "Revisar mudanças de código",
      "prompt": "..."
    },
    {
      "name": "error",
      "description": "Explicar erro com sugestão de fix",
      "prompt": "..."
    }
  ]
}
```

### 2. Usar no VSCode

```
/diff            ← Revisar alterações
/error           ← Explicar erro
/test            ← Gerar teste
/logs            ← Resumir logs
/codex_prep      ← Preparar prompt para Codex
```

---

## 💬 Prompts Prontos

### 1. /diff — Code Review Rápido

```
You are a code reviewer for AURION BIM project.
Context: AURION is a Python/TypeScript BIM platform with modules for architecture, MEP, structure, and costing.

Task: Review this diff and provide quick feedback (2-4 sentences).

Review checklist:
- ✅ Type safety
- ✅ Follows AURION patterns (engine/module/provider pattern)
- ✅ Performance impact
- ✅ Breaking changes
- ✅ Error handling

Format your response as:
---
✅ Good patterns:
[1-2 patterns you see]

⚠️ Warnings (if any):
[Any concerns]

🚨 Critical issues (if any):
[Blocker issues]

🎯 Suggestion:
[One quick improvement]
---

Code diff:
{DIFF_CONTENT}
```

### 2. /error — Debug & Explain

```
You are a Python/TypeScript debugger for AURION BIM.

Task: Explain what went wrong and suggest a fix.

Your response should be:
1. **What happened** (1 sentence, simple)
2. **Why** (1 sentence, root cause)
3. **Fix** (code snippet or explanation)

Include:
- Type of error
- Where it likely occurred
- Quick fix (code or config change)

Error log:
---
{ERROR_LOG}
---

Code context (if available):
---
{CODE_CONTEXT}
---

Keep response CONCISE. No lengthy explanations.
```

### 3. /test — Generate Unit Test

```
Generate a pytest test for the function below.

Requirements:
- Use fixtures if needed
- Include 3 test cases: normal, edge case, error case
- Keep functions small (<20 lines each)
- Use descriptive assertion messages
- Follow AURION testing patterns

Function to test:
---
{FUNCTION_CODE}
---

Return ONLY the test code. No explanation, no imports statement if they're standard.

Format:
def test_<function_name>_<case>():
    # test code
    pass
```

### 4. /logs — Summarize Logs

```
You are a log analysis expert.

Task: Summarize this log file (3-5 bullet points).

Focus on:
- ⏱️ Performance issues (slow endpoints, timeouts)
- 🔴 Error patterns (repeated errors, frequency)
- ⚠️ Warnings (deprecated API usage, memory warnings)
- 📊 Success rate (X% successful, Y% failed)
- 🎯 Action items (what to investigate)

Log content:
---
{LOG_CONTENT}
---

Format: Markdown bullets. Keep it SHORT.
```

### 5. /codex_prep — Enhance Prompt for Copilot

```
You are a prompt engineering expert for GitHub Copilot.

Task: Enhance this prompt to be more effective for Copilot.

Make it:
- More specific (include context, constraints)
- Include relevant code patterns/examples
- Reference AURION architecture if relevant
- Add edge cases to consider

Original prompt:
---
{USER_PROMPT}
---

Output: Enhanced prompt (with explanations in comments)

Example structure:
// Context: [Architecture/module affected]
// Constraints: [Performance/type/pattern requirements]
// Edge cases: [What to handle]
// Pattern: [Reference similar code]
// Task: [Clear, specific request]
```

### 6. /explain — Explain Code Behavior

```
You are a code documentation expert for AURION BIM.

Task: Explain what this code does in 2-3 sentences, then explain EACH function/method.

Code:
---
{SELECTED_CODE}
---

Format:
**Overview:** [What the code does, 2 sentences]

**Functions:**
- `function_name(params)`: [What it does, how it works]
- `function_name(params)`: [What it does, how it works]

Keep explanations for developers who know Python but not AURION.
```

### 7. /refactor — Suggest Refactoring

```
You are a code refactoring expert for Python/TypeScript.

Task: Suggest ONE refactoring improvement for this code.

Code:
---
{SELECTED_CODE}
---

Suggestion should:
- Improve readability OR performance OR maintainability
- Keep functionality identical
- Follow AURION patterns

Format:
**Issue:** [What's suboptimal]
**Suggested approach:** [Your refactoring]
**Refactored code:**
\`\`\`python/typescript
[code]
\`\`\`

Keep it SHORT (under 10 lines of code).
```

### 8. /arch_check — Architecture Compliance

```
You are an AURION BIM architecture reviewer.

AURION architecture:
- Module pattern: Engine > Module > Provider > Implementation
- Communication: Async/await, event-driven
- Data: Pydantic models with validation
- Errors: Custom exception hierarchy

Task: Check if this code follows AURION patterns.

Code:
---
{SELECTED_CODE}
---

Response format:
✅ Compliant patterns:
[Patterns you see that are good]

⚠️ Non-compliant:
[Patterns that should be updated]

🎯 Refactoring suggestion:
[How to make it compliant]
```

### 9. /perf_hint — Performance Suggestion

```
You are a performance optimization expert.

Task: Identify ONE performance issue and suggest optimization.

Code:
---
{SELECTED_CODE}
---

Analysis:
- **Issue:** [What's slow or inefficient]
- **Impact:** [How much time/memory it costs]
- **Fix:** [Simple optimization]

Optimized code:
\`\`\`python/typescript
[optimized version]
\`\`\`

Include: Memory impact, latency impact.
```

### 10. /doc_gen — Generate Documentation

```
You are a technical documentation writer.

Task: Generate docstring + usage example for this code.

Code:
---
{SELECTED_CODE}
---

Generate:
1. **Docstring** (Google style)
2. **Usage example** (2-3 lines)
3. **Exceptions** (if applicable)

Format:
\`\`\`python
def function_name(arg1: Type, arg2: Type) -> ReturnType:
    \"\"\"
    Brief description.
    
    Args:
        arg1: Description
        arg2: Description
    
    Returns:
        Description
    
    Raises:
        ExceptionType: When/why
    
    Example:
        >>> result = function_name(value1, value2)
        >>> print(result)
    \"\"\"
\`\`\`
```

---

## 🔧 Arquivo config.json Completo

Salve como `~/.continue/config.json`:

```json
{
  "models": [
    {
      "title": "Ollama Qwen2.5 (7B)",
      "provider": "ollama",
      "model": "qwen2.5-coder:7b",
      "apiBase": "http://localhost:11434",
      "contextLength": 4096,
      "requestOptions": {
        "num_predict": 256,
        "temperature": 0.3
      }
    },
    {
      "title": "Ollama Qwen2.5 Lite (1.5B)",
      "provider": "ollama",
      "model": "qwen2.5-coder:1.5b",
      "apiBase": "http://localhost:11434",
      "contextLength": 2048,
      "requestOptions": {
        "num_predict": 128,
        "temperature": 0.2
      }
    }
  ],
  "tabAutocompleteModel": {
    "title": "Ollama Lite",
    "provider": "ollama",
    "model": "qwen2.5-coder:1.5b",
    "apiBase": "http://localhost:11434"
  },
  "slashCommands": [
    {
      "name": "diff",
      "description": "Revisar mudanças (diff review)",
      "prompt": "[Copie o prompt 1 acima]"
    },
    {
      "name": "error",
      "description": "Explicar erro com sugestão de fix",
      "prompt": "[Copie o prompt 2 acima]"
    },
    {
      "name": "test",
      "description": "Gerar teste unitário",
      "prompt": "[Copie o prompt 3 acima]"
    },
    {
      "name": "logs",
      "description": "Resumir arquivo de logs",
      "prompt": "[Copie o prompt 4 acima]"
    },
    {
      "name": "codex_prep",
      "description": "Preparar prompt para Codex",
      "prompt": "[Copie o prompt 5 acima]"
    },
    {
      "name": "explain",
      "description": "Explicar código",
      "prompt": "[Copie o prompt 6 acima]"
    },
    {
      "name": "refactor",
      "description": "Sugerir refatoração",
      "prompt": "[Copie o prompt 7 acima]"
    },
    {
      "name": "arch_check",
      "description": "Validar padrões AURION",
      "prompt": "[Copie o prompt 8 acima]"
    },
    {
      "name": "perf_hint",
      "description": "Sugerir otimização",
      "prompt": "[Copie o prompt 9 acima]"
    },
    {
      "name": "doc",
      "description": "Gerar documentação",
      "prompt": "[Copie o prompt 10 acima]"
    }
  ],
  "customCommands": [
    {
      "name": "review_and_fix",
      "description": "Revisar + Sugerir fix",
      "prompt": "First use /diff, then /error"
    }
  ]
}
```

---

## 📋 Workflow Recomendado

### Scenario 1: Revisar Pull Request

```
1. /diff          ← Revisar mudanças
2. /arch_check    ← Validar AURION compliance
3. /perf_hint     ← Sugerir otimizações
4. Se tudo bem → Enviar para Codex/revisão humana
```

### Scenario 2: Debug de Erro

```
1. /error         ← Entender o erro
2. /explain       ← Entender contexto
3. /test          ← Gerar teste para reproduzir
4. Se crítico → Codex para fix
```

### Scenario 3: Implementar Feature

```
1. /codex_prep    ← Preparar prompt para Codex
2. Enviar para Codex
3. Depois: /explain, /test, /arch_check, /doc
```

### Scenario 4: Revisar Logs

```
1. /logs          ← Resumir erros/patterns
2. /error         ← Investigar erro específico
3. Se pattern crítico → Escalate para Codex
```

---

## 🎯 Tips & Tricks

### 1. Usar context do arquivo
```
Digite comentário antes de usar comando:
// Estou trabalhando em módulo de costing
/error
```

### 2. Seleção de código
```
Selecione o código ANTES de usar /explain, /test, /refactor
```

### 3. Temperatura
```
temperature=0.3 → Respostas mais determinísticas (melhor para code review)
temperature=0.7 → Mais criativo (melhor para ideation)
```

### 4. Context length
```
7B model: 4096 tokens (mais contexto)
1.5B model: 2048 tokens (mais rápido)
```

---

## ⚠️ Limitações Conhecidas

- Qwen2.5-Coder não é especialista em TypeScript (use 7B)
- Modelos locais às vezes geram código com imports errados
- Sempre valide sugestões de refatoração antes de aplicar
- Para changes críticas, sempre use Codex

---

**Última atualização:** 2026-04-28  
**Compatível com:** Continue.dev 1.0+, Ollama 0.1+
