# Use Cases — Local LLM na Prática (AURION BIM)

**Exemplos reais de como usar Continue.dev com Ollama no dia a dia.**

---

## 📝 Use Case 1: Debug de Erro no Teste

### Cenário
Teste de módulo SINAPI falha com erro estranho:

```
AssertionError: assert None == {"code": "01234", "price": 150.00}
  at test_calculate_price (test_sinapi.py:45)
```

### Workflow

#### Step 1: Abrir Continue Chat (Ctrl+Shift+L)

```
Ctrl+Shift+L
```

#### Step 2: Usar /error

Selecionar o teste e colar o erro:

```
/error
```

Continue pergunta:

```
Qual é o erro?
```

Cole:

```
AssertionError: assert None == {"code": "01234", "price": 150.00}
at test_sinapi.py:45 in test_calculate_price
```

#### Step 3: Resposta Local LLM

```
What happened: calculate_price() retornou None ao invés do dicionário.

Why: Função provavelmente não tem return statement após processar dados.

Fix:
Verificar se há `return result` no final de calculate_price().
Se tiver múltiplos caminhos (if/else), garantir que TODO path retorna algo.

Exemplo:
def calculate_price(code: str) -> dict:
    result = {"code": code, "price": 0}
    if code in SINAPI_DB:
        result["price"] = SINAPI_DB[code]
    return result  # Adicionar aqui se falta
```

#### Step 4: Aplicar Sugestão

Clicar no arquivo test_sinapi.py, ir linha 45, ver a função calculate_price, adicionar `return`.

#### Step 5: Resultado

```
pytest test_sinapi.py::test_calculate_price -v
PASSED ✅
```

---

## 🔍 Use Case 2: Code Review de Feature

### Cenário

Dev fez PR para adicionar novo provider de cálculo. Quer feedback rápido antes de enviar para Codex.

```python
# src/modules/costing/providers/new_calculator.py

class NewCalculator(BaseProvider):
    def calculate(self, items: list[Item]) -> float:
        total = 0
        for item in items:
            total += item.price * item.quantity
            if item.discount:
                total -= item.discount
        return total
    
    def validate(self):
        if not self.items:
            raise ValueError("No items")
```

### Workflow

#### Step 1: Selecionar código no editor

```python
[Selecione a classe NewCalculator inteira]
```

#### Step 2: /diff ou /arch_check

```
/arch_check
```

#### Step 3: Resposta Local LLM

```
✅ Compliant patterns:
- Class inheritance de BaseProvider (bom)
- Type hints (bom)
- Exception handling (bom)

⚠️ Non-compliant:
- Falta docstring
- validate() não seguindo AURION pattern (deveria ser property ou method chamado automaticamente?)
- Tratamento de discount deveria validar se é número positivo

🎯 Refactoring suggestion:
1. Adicionar docstring
2. Mover validate() para __init__ ou usar @property
3. Adicionar validação de discount < 0
```

#### Step 4: Se OK, preparar para Codex

```
/codex_prep
```

Digite:

```
Implemente provider de cálculo com desconto cascata (aplicar desconto % DEPOIS do desconto fixo)
```

Continue gera:

```
// Context: AURION Costing Module
// Arquitecture: Engine > Module > Provider pattern
// Reference: Calculate with volume discount, then fixed discount
// Pattern: BaseProvider with calculate(items) -> float
// Constraint: Must validate discount range (-100 to 0%)
// Edge cases: 
//   - Zero items
//   - Negative discount
//   - Discount > 100%
// Task: Implement cascading discount calculation
```

#### Step 5: Enviar para Codex

Copie o prompt melhorado para Copilot e deixe ele implementar.

---

## 📊 Use Case 3: Análise de Logs

### Cenário

Sistema de processamento em lote gerou log grande:

```
[2026-04-28 10:15:23] INFO: Processing 1000 items
[2026-04-28 10:15:25] INFO: Progress: 10% (100 items)
[2026-04-28 10:15:27] ERROR: Timeout on item #57 (SKU: ABC123)
[2026-04-28 10:15:27] INFO: Retrying item #57...
[2026-04-28 10:15:30] ERROR: Timeout on item #57 again
[2026-04-28 10:15:31] INFO: Progress: 20% (200 items)
...
[2026-04-28 10:18:45] ERROR: Timeout on item #642 (SKU: XYZ789)
[2026-04-28 10:19:15] WARN: Memory usage at 87%
[2026-04-28 10:20:00] INFO: Completed. 978/1000 items processed
```

### Workflow

#### Step 1: Abrir arquivo de log

```
docs/logs/batch_processing_2026-04-28.log
```

#### Step 2: Usar /logs

```
Ctrl+A (select all)
/logs
```

#### Step 3: Resposta Local LLM

```
📊 Log Analysis:

- ⏱️ Performance: 20 min para 1000 items = 3s/item (aceitável)
- 🔴 Error pattern: 22 timeouts (SKU:ABC123, XYZ789, etc)
- ⚠️ Memory: Atingiu 87% — posível memory leak
- 📊 Success rate: 97.8% (978/1000 itens)

🎯 Action items:
1. Investigar timeout em SKU ABC123 (timeout 2x)
2. Verificar memory leak na seção de processamento
3. Aumentar timeout ou adicionar fallback para itens lentos
```

#### Step 4: Investigar erro específico

```
/error

Qual é o erro específico?
```

Copie erro de ABC123:

```
Timeout on item #57 (SKU: ABC123)
```

Continue analisa e sugere:

```
Issue: SKU ABC123 provavelmente tem dados muito grandes ou supplier lento

Sugestão: Adicionar skip com warning ao invés de ficar em retry infinito
```

#### Step 5: Implementar com Codex

Se for crítico, prepare melhor e envie para Codex implementar.

---

## 🧪 Use Case 4: Gerar Testes para Módulo Novo

### Cenário

Criou novo módulo de validação de ABNT:

```python
# src/modules/structure/validators/abnt_validator.py

def validate_structural_load(category: str, value: float) -> bool:
    """Validar carga estrutural contra norma ABNT NBR 6120"""
    LIMITS = {
        "residential": 150,      # kg/m²
        "commercial": 250,
        "warehouse": 500,
        "industrial": 750
    }
    
    if category not in LIMITS:
        return False
    
    return 0 < value <= LIMITS[category]
```

### Workflow

#### Step 1: Selecionar função

```python
[Selecione validate_structural_load]
```

#### Step 2: /test

```
/test
```

#### Step 3: Resposta Local LLM

```python
def test_validate_structural_load_valid():
    assert validate_structural_load("residential", 100) is True
    assert validate_structural_load("warehouse", 500) is True

def test_validate_structural_load_edge_cases():
    assert validate_structural_load("residential", 0) is False  # Zero
    assert validate_structural_load("residential", 150) is True  # Max limit
    assert validate_structural_load("residential", 151) is False  # Above limit

def test_validate_structural_load_invalid():
    assert validate_structural_load("invalid_category", 100) is False
    assert validate_structural_load("residential", -50) is False
```

#### Step 4: Adicionar testes ao arquivo

Copiar para `test_abnt_validator.py`

#### Step 5: Rodar testes

```bash
pytest test_abnt_validator.py -v
```

---

## 🎯 Use Case 5: Preparar Prompt para Feature Complexa

### Cenário

Quer que Codex implemente cálculo de cronograma com restrições (AURION Chronos module).

**Requisito:** "Calcular cronograma BIM com restrições de precedência e recursos"

### Workflow

#### Step 1: Digitar prompt simples no Continue

```
/codex_prep

Calcular cronograma BIM com restrições de precedência e recursos
```

#### Step 2: Continue melhora o prompt

```
// Context: AURION Chronos Module
// Architecture: Constraint Solver using OR-Tools integration
// Reference:
//   - Precedence constraints: task B cannot start until A finishes
//   - Resource constraints: max 5 workers at same time
// Pattern: Engine > ConstraintSolver > Provider architecture
// 
// Task: Implement task scheduling with:
//   1. Input: list of tasks with duration, precedence, resource_count
//   2. Output: Schedule{task_id, start_time, end_time, assigned_workers}
//   3. Constraints:
//      - Respect precedence (B starts after A)
//      - Respect resource limits (max 5 concurrent workers)
//      - Minimize total duration
//   4. Edge cases:
//      - Circular dependencies (detect and raise error)
//      - Over-constrained (no feasible solution)
//      - Zero-duration tasks
// Example:
//   tasks = [
//     Task(id=1, duration=5, precedence=[], workers=2),
//     Task(id=2, duration=3, precedence=[1], workers=1)
//   ]
//   result = solver.schedule(tasks, max_workers=5)
//   // result[0].start_time should be 0
//   // result[1].start_time should be 5 (after task 1)
```

#### Step 3: Copiar para Codex

Paste no GitHub Copilot chat:

```
Implemente scheduler com este contexto:

[Cola prompt melhorado acima]
```

#### Step 4: Codex implementa

Gera código usando OR-Tools (como AURION faz).

#### Step 5: Testar e validar

Rodar testes locais com `/test` depois.

---

## ⚡ Use Case 6: Performance Profiling

### Cenário

Endpoint de cálculo está lento (500ms). Quer investigar.

```python
# Código atual (lento)
def calculate_costs(project_id: str) -> dict:
    project = db.get_project(project_id)  # 200ms
    
    costs = {}
    for element in project.elements:  # 1000+ elementos
        cost = calculate_element_cost(element)  # 10-50ms por elemento
        costs[element.id] = cost
    
    return costs
```

### Workflow

#### Step 1: Selecionar função lenta

```python
[Selecione calculate_costs]
```

#### Step 2: /perf_hint

```
/perf_hint
```

#### Step 3: Resposta Local LLM

```
Issue: Loop sequencial sobre 1000+ elementos (N+1 problem)

Impact: 10-50ms × 1000 = 10-50s total

Fix: Usar batch processing ou cache

Otimizado:
def calculate_costs(project_id: str) -> dict:
    project = db.get_project(project_id)  # 200ms (aceitável)
    
    element_ids = [e.id for e in project.elements]
    costs = batch_calculate_element_costs(element_ids)  # 50-100ms (em batch)
    
    return costs

Impact: 250-300ms (10x mais rápido)
```

#### Step 4: Implementar

Refatorar para usar batch_calculate_element_costs().

#### Step 5: Validar

```bash
time python -c "calculate_costs('proj1')"
# Antes: 10-50s
# Depois: 250-300ms ✅
```

---

## 📋 Cheat Sheet — Fluxo Rápido

| Tarefa | Comando | Tempo |
|--------|---------|-------|
| Entender erro | `/error` | 30s |
| Revisar código | `/arch_check` | 1m |
| Gerar teste | `/test` | 1m |
| Preparar para Codex | `/codex_prep` | 2m |
| Resumir logs | `/logs` | 1m |
| Sugerir otimização | `/perf_hint` | 1m |

---

## 🚀 Workflow Diário Recomendado

```
1. Morning Standup
   → /logs [yesterday_logs.txt]
   → Identificar problemas
   → Escalate críticos para Codex

2. Code Review
   → /diff [pull_request.patch]
   → /arch_check
   → Approve ou sugerir mudanças

3. Bug Investigation
   → /error [error_log.txt]
   → /perf_hint [slow_function.py]
   → Entender causa raiz
   → Preparar fix para Codex se crítico

4. Feature Implementation
   → /codex_prep [seu_requisito]
   → Enviar para Codex
   → Depois: /test, /explain, /doc

5. Testing
   → /test [nova_função.py]
   → Rodar pytest
   → Validar cobertura
```

---

## 🎓 Próximos Passos

1. **Setup Básico:**
   - Seguir [QUICK_START_LOCAL_LLM.md](QUICK_START_LOCAL_LLM.md)
   - Testar cada comando acima

2. **Customização:**
   - Adaptar prompts para seu workflow
   - Adicionar slash commands novos
   - Documentar seus prompts

3. **Otimização:**
   - Implementar OpenVINO GenAI (2-3x mais rápido)
   - Ver [docs/reports/local_llm_intel_tools.md](reports/local_llm_intel_tools.md)

4. **Integração:**
   - Integrar Local LLM + Codex workflow
   - Criar runbooks para tarefas comuns

---

**Última atualização:** 2026-04-28  
**Versão:** 1.0  
**Status:** ✅ Ready for Production Use
