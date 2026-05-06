# Aurion BIM — Guia completo para usar o CODEX no VS Code (IDE)

Gerado em 2026-03-02T12:53:50Z.


Este documento define um **fluxo operacional** para desenvolver o Aurion BIM no **Visual Studio Code** usando o **Codex (OpenAI)** como agente/assistente, tendo o **CODEX do projeto** como “fonte de verdade” dentro do workspace.

> Importante: aqui **não rediscutimos arquitetura**. O fluxo abaixo serve para **codar exatamente o que o CODEX descreve** e manter rastreabilidade (Issues/PRs) e contratos mínimos.

---

## 0) Pré-requisitos

### 0.1 Ferramentas
- VS Code (Windows).
- Git (Windows).
- Python (para Saturno/Minerva e scripts do projeto).
- Node.js (se você usar Codex CLI e/ou frontend).
- Docker Desktop (recomendado para padronizar ambiente).

### 0.2 Conta / acesso ao Codex (OpenAI)
- O **Codex VS Code extension** permite usar o Codex no editor e delegar tarefas.
- Em Windows, o **Codex CLI** tem suporte “experimental”; se você optar por CLI, o caminho mais estável é **WSL workspace**.

---

## 1) Organização do workspace (regra de ouro)
O VS Code precisa “enxergar” o CODEX como especificação oficial e você precisa conseguir **citar trechos** dele em prompts e PRs.

### 1.1 Estrutura recomendada no repo
Crie (se ainda não existir):

```
/docs
  /codex
    AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md
    AURION_MODULOS_E_FUNCOES.md
    AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.md
  /adr (opcional)
/out
  (logs, report.json, exports)
```

> Dica prática: mantenha o CODEX em `docs/codex/` e **não espalhe** por pastas aleatórias.

### 1.2 “Pin” do CODEX dentro do VS Code
No VS Code:
1. Abra `docs/codex/AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md`
2. Abra o **Preview** (Ctrl+Shift+V) e deixe em um split.
3. Fixe no Explorer com “Open to the Side” para ficar sempre visível.

### 1.3 Busca e navegação
- `Ctrl+Shift+F` → busque por: `Saturno`, `Minerva`, `capabilities`, `health`, `run`, `SINAPI`, `RAG`.
- Use o Outline do Markdown para pular seções.

---

## 2) Instalação e configuração do Codex no VS Code

### 2.1 Instalar extensão Codex (OpenAI)
1. VS Code → Extensions
2. Pesquise por **Codex (OpenAI)** / **Codex IDE extension**
3. Instale e reinicie o VS Code.

### 2.2 Login / autenticação
- Faça login conforme a própria extensão solicitar.
- Confirme qual modelo está ativo e ajuste se necessário.

### 2.3 Regras de contexto (para o Codex “ler o CODEX”)
Sempre que pedir algo ao Codex:
- Inclua explicitamente o arquivo do CODEX como contexto (quando a extensão suportar “@file”/context selection):  
  Ex.: `@docs/codex/AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md`
- Inclua também a pasta/módulo onde o código será alterado:  
  Ex.: `@backend-orquestrador/` ou `@engines/saturno/`

> Objetivo: o Codex deve gerar código **ancorado no CODEX**, não “inventado”.

---

## 3) “Contrato mínimo” obrigatório (padrão para TODOS os módulos)
Antes de qualquer feature grande, todo módulo precisa existir com o padrão:

- `GET /health`
- `GET /capabilities`
- `POST /run` **ou** `POST /jobs/submit` (payload JSON-safe)
- Logs e relatório em `/out` quando for execução importante

### 3.1 Prompt padrão — implementar contratos
Copie/cole (ajuste o módulo/pasta):

```
Você é o Codex e deve seguir o CODEX do projeto (docs/codex/AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md).
Tarefa: implementar os contratos mínimos no módulo <NOME_DO_MODULO>.

Regras:
- Não colocar lógica pesada no backend orquestrador.
- JSON sempre JSON-safe (datetime/Decimal serializáveis).
- Criar /health, /capabilities, e /run (ou /jobs/submit).
- Gerar logs e um report.json em /out em execuções importantes.

Contexto:
- @docs/codex/AURION_CODEX_FONTE_DE_VERDADE_UNIFICADA.md
- @<PASTA_DO_MODULO>/

Saída:
- Liste os arquivos alterados
- Mostre como testar via curl ou httpie
- Garanta que roda no Windows
```

---

## 4) Fluxo por módulo (instruções práticas)

### 4.1 Backend Orquestrador
**Responsabilidade:** gateway + coordenação + registro de engines + proxy. Sem lógica pesada.

**Sequência recomendada**
1. Abra `backend-orquestrador/`
2. Peça ao Codex para:
   - criar `/health` e `/capabilities`
   - implementar o **registry** de engines (stubs)
   - implementar `/run` que roteia para engines registradas
3. Adicione logging por `job_id` e `request_id`

**Prompt — roteamento**
```
Implemente no backend-orquestrador um /run que recebe:
{ "engine": "saturno", "action": "sinapi.import", "payload": {...} }

O backend deve:
- validar campos
- chamar a engine via HTTP
- retornar status e resultado
- nunca executar lógica pesada de domínio
Ancorar no CODEX.
```

### 4.2 Saturno (SINAPI / custos / regras)
**Meta P0:** rodar v09b completo (`--force --rebuild-index --run-e2e --export-json`) e validar DB/contagens/endpoints.

**Sequência**
1. Abra `engines/saturno/`
2. Contratos mínimos.
3. Scripts/CLI para:
   - rebuild index
   - e2e run
   - export JSON
4. Validações: SQLite OK, contagens esperadas, endpoints respondendo.

**Prompt — pipeline Saturno**
```
No módulo engines/saturno, implemente um POST /run que aceite ações:
- sinapi.import (com flags --force)
- sinapi.rebuild_index
- sinapi.run_e2e
- sinapi.export_json

Garanta geração de /out/logs e /out/report.json.
Forneça comandos de teste.
Siga o CODEX.
```

### 4.3 Minerva (IA técnica, não chatbot)
**Meta P1:** RAG técnico modular (SINAPI/normas/boas práticas) + consulta. Sem alterar BIM ainda.

**Sequência**
1. Abra `engines/minerva/`
2. Contratos mínimos.
3. Implementar:
   - ingestão de documentos (JSONL/pastas)
   - index (FAISS/embeddings)
   - query endpoint
4. Respostas com evidências (chunk_id + arquivo + trecho).

**Prompt — RAG mínimo**
```
Implemente em engines/minerva:
- /capabilities informando coleções disponíveis
- /run com action "rag.query" e "rag.index"
- index com FAISS e embeddings leves
- retorno com top-k e evidências (source_file, chunk_id)
Siga o CODEX.
```

### 4.4 Vesta (BIM paramétrico)
**Meta P2:** stubs + integração futura.

**Prompt**
```
Criar stubs em engines/vesta com /run para ações:
- bim.import_ifc
- bim.export_ifc
- bim.validate_minimum (checagens leves)
Sem lógica pesada ainda; apenas pipeline e validação básica.
Siga o CODEX.
```

### 4.5 Vulcano (estruturas)
**Meta P2:** stubs + quantitativos/checagens iniciais (alertas).

**Prompt**
```
Criar stubs em engines/vulcano com /run para:
- struct.takeoff_quantities
- struct.precheck_alerts
Integração com Saturno via payload (quantitativos -> custos).
Siga o CODEX.
```

### 4.6 Frontend (UI)
**Regra:** UI nunca chama engines direto; sempre backend.

**Prompt**
```
No frontend, crie uma tela "Pipelines" que:
- lista engines e capabilities (chamando backend /capabilities)
- permite executar actions via backend /run
- mostra status e logs do job
Siga o CODEX e não chame engines diretamente.
```

---

## 5) Como “usar o CODEX” no dia a dia (regras de operação)

### 5.1 Regra 1 — TODO nasce do CODEX
Antes de codar:
- copie o trecho relevante do CODEX e cole na descrição da Issue/PR.
- mantenha 1 Issue por alteração bem definida.

### 5.2 Regra 2 — Sempre pedir “Plano + Diff”
Sempre comece o pedido ao Codex com:
- Plano
- Arquivos a alterar
- Diff proposto
- Como testar

Exemplo:
```
Antes de editar, faça um plano em bullet points e liste arquivos.
Depois aplique mudanças e mostre diff.
Finalize com comandos de teste.
Use o CODEX como fonte de verdade.
```

### 5.3 Regra 3 — Não deixar o Codex “inventar”
Quando algo não estiver claro, o Codex deve:
- criar stubs + TODOs
- marcar claramente pontos a confirmar no CODEX
- nunca assumir arquitetura diferente da definida.

---

## 6) Integração com GitLab (backlog/Issues)
Fluxo sugerido:
1. Importe o CSV de backlog no GitLab (ou converta via script).
2. Cada PR referencia 1 Issue.
3. Labels por módulo e prioridade.

---

## 7) Setup recomendado no VS Code (extensões úteis)
- Python (Microsoft)
- Ruff / Black
- Docker
- GitLab Workflow
- REST Client (testar endpoints)
- Markdown All in One

Opcional (para complementar o Codex):
- Claude Code extension
- Continue.dev (context selection)

---

## 8) Templates prontos (cole no repo)

### 8.1 .vscode/settings.json (mínimo)
```json
{
  "files.eol": "\n",
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true
  },
  "markdown.preview.breaks": true
}
```

### 8.2 .vscode/tasks.json (exemplo — Saturno)
Ajuste conforme seus scripts reais:

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "Saturno: run e2e",
      "type": "shell",
      "command": "python",
      "args": ["-m", "saturno", "--run-e2e"],
      "options": { "cwd": "${workspaceFolder}/engines/saturno" },
      "problemMatcher": []
    }
  ]
}
```

---

## 9) Checklist de aceite (para TODO PR)
- [ ] Implementa/ajusta contratos (`/health`, `/capabilities`, `/run`)
- [ ] Não colocou domínio pesado no backend
- [ ] JSON-safe
- [ ] Logs e `report.json` em `/out` quando aplicável
- [ ] Teste local documentado (comando + exemplo de request)
- [ ] Issue GitLab referenciada
- [ ] Mudança pequena e rastreável
