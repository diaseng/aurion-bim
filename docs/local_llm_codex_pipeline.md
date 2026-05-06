# AURION BIM - Local LLM Codex Pipeline

Status em 2026-04-28: Ollama instalado e API local ativa em `http://127.0.0.1:11434`. Os modelos `qwen2.5-coder:1.5b` e `qwen2.5-coder:7b` foram baixados. O `1.5b` gerou resposta com sucesso; o `7b` foi baixado, mas nao gerou resposta nesta sessao por falta de memoria disponivel.

Este documento define o modo seguro para ativar uma LLM local com Ollama, validar a API local, integrar com Continue.dev no VSCode e usar a LLM como apoio ao Codex no pipeline AURION BIM.

## Objetivo

Garantir que:

- o servico Ollama esteja rodando;
- a API local responda em `127.0.0.1:11434`;
- os modelos locais estejam baixados e listados;
- o modelo gere resposta via CLI e API;
- o Continue.dev use o modelo local;
- o time saiba quando usar LLM local e quando usar Codex.

## Regra de Seguranca

Se a API nao responde, o sistema nao esta ativo.

Se o modelo nao gera resposta, a LLM nao esta operacional.

Em modo seguro, nao mate processos nem altere firewall sem verificar primeiro qual processo esta usando a porta.

## 1. Instalar ou Validar Ollama

Verifique se o Ollama ja esta instalado:

```powershell
ollama --version
```

Se o comando nao for reconhecido, instale pelo site oficial:

```text
https://ollama.com/download
```

Depois de instalar, feche e reabra o PowerShell para atualizar o PATH.

## 2. Iniciar o Servico

Em um terminal separado, execute:

```powershell
ollama serve
```

Resultado esperado:

- o comando nao retorna erro;
- o terminal permanece aberto;
- o servico fica ouvindo em `127.0.0.1:11434`.

Para verificar a porta:

```powershell
Get-NetTCPConnection -LocalPort 11434 -ErrorAction SilentlyContinue |
  Select-Object LocalAddress,LocalPort,State,OwningProcess
```

Se houver conflito, identifique o processo antes de encerrar qualquer coisa:

```powershell
Get-Process -Id <PID>
```

## 3. Validar API Local

Via navegador:

```text
http://127.0.0.1:11434
```

Via PowerShell/curl:

```powershell
curl.exe http://127.0.0.1:11434/api/tags
```

Resultado esperado:

```json
{
  "models": []
}
```

A lista pode estar vazia antes do download dos modelos. O ponto importante e receber JSON.

## 4. Baixar Modelos

Modelo principal para analise e codigo:

```powershell
ollama pull qwen2.5-coder:7b
```

Modelo leve para tarefas rapidas:

```powershell
ollama pull qwen2.5-coder:1.5b
```

Validar modelos locais:

```powershell
ollama list
```

Resultado esperado:

```text
NAME                    ID              SIZE      MODIFIED
qwen2.5-coder:7b        ...             ...       ...
qwen2.5-coder:1.5b      ...             ...       ...
```

## 5. Teste de Execucao via CLI

Execute:

```powershell
ollama run qwen2.5-coder:7b
```

Prompt de teste:

```text
Explique este erro: pointer-events bloqueando clique no catalogo
```

Resultado esperado: o modelo explica que uma camada ou elemento com `pointer-events` pode estar capturando ou bloqueando interacoes de clique, e sugere revisar CSS, z-index e o elemento sobreposto.

## 6. Teste de API

No PowerShell, prefira montar o JSON em uma variavel para evitar problemas com aspas:

```powershell
$body = @{
  model = "qwen2.5-coder:7b"
  prompt = "Escreva uma funcao em JavaScript que soma dois numeros"
  stream = $false
} | ConvertTo-Json

curl.exe http://127.0.0.1:11434/api/generate `
  -H "Content-Type: application/json" `
  -d $body
```

Resultado esperado: JSON com um campo `response` contendo texto gerado pelo modelo.

Exemplo de validacao rapida apenas do campo de resposta:

```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/generate `
  -Method Post `
  -ContentType "application/json" `
  -Body $body |
  Select-Object -ExpandProperty response
```

## 7. Integracao com VSCode e Continue.dev

1. Instale a extensao Continue no VSCode.
2. Abra o arquivo de configuracao do Continue.
3. Adicione os modelos Ollama.
4. Reinicie o VSCode.
5. Valide uma pergunta simples no chat do Continue.

Configuracao minima:

```json
{
  "models": [
    {
      "title": "Qwen Local",
      "provider": "ollama",
      "model": "qwen2.5-coder:7b",
      "apiBase": "http://127.0.0.1:11434"
    }
  ]
}
```

Configuracao recomendada com modelo leve para autocomplete:

```json
{
  "models": [
    {
      "title": "Qwen Local 7B",
      "provider": "ollama",
      "model": "qwen2.5-coder:7b",
      "apiBase": "http://127.0.0.1:11434"
    },
    {
      "title": "Qwen Local 1.5B",
      "provider": "ollama",
      "model": "qwen2.5-coder:1.5b",
      "apiBase": "http://127.0.0.1:11434"
    }
  ],
  "tabAutocompleteModel": {
    "title": "Qwen Local 1.5B",
    "provider": "ollama",
    "model": "qwen2.5-coder:1.5b",
    "apiBase": "http://127.0.0.1:11434"
  }
}
```

## 8. Quando Usar LLM Local vs Codex

Use LLM local para:

- resumir logs extensos;
- explicar erros rapidamente;
- revisar pequenos trechos ou diffs;
- preparar prompts melhores para o Codex;
- investigar comportamento sem alterar arquivos;
- tarefas privadas ou de baixo risco.

Nesta maquina, enquanto houver pouca memoria livre, use `qwen2.5-coder:1.5b` como modelo operacional padrao no Continue.dev. Use `qwen2.5-coder:7b` apenas depois de liberar memoria suficiente ou reiniciar a maquina.

Use Codex para:

- editar arquivos do projeto;
- implementar features;
- corrigir bugs com validacao;
- rodar testes e ajustar regressao;
- refatoracoes;
- mudancas que afetam arquitetura, dados, build ou CI.

Regra pratica:

```text
Pergunta, resumo ou explicacao -> LLM local
Mudanca real no repositorio -> Codex
```

## 9. Prompts AURION

### Resumir logs

```text
Voce e um assistente tecnico do AURION BIM.
Resuma este log em ate 5 pontos.
Identifique erros, avisos recorrentes, possivel causa raiz e proximo passo seguro.

LOG:
{cole_o_log_aqui}
```

### Revisar diff

```text
Voce e um revisor cuidadoso do AURION BIM.
Revise este diff procurando bugs, regressao, risco de tipo, risco de performance e falta de teste.
Responda com: Criticos, Atencao, Sugestoes.

DIFF:
{cole_o_diff_aqui}
```

### Explicar erro

```text
Explique este erro em portugues claro.
Formato:
1. O que aconteceu
2. Por que provavelmente aconteceu
3. Como validar
4. Correcao sugerida

ERRO:
{cole_o_erro_aqui}
```

### Preparar prompt para Codex

```text
Transforme o pedido abaixo em um prompt objetivo para Codex.
Inclua contexto, arquivos provaveis, restricoes, criterio de sucesso e testes esperados.
Nao invente requisitos.

PEDIDO:
{cole_o_pedido_aqui}
```

## 10. Troubleshooting

### `ollama` nao e reconhecido

- Instale o Ollama por `https://ollama.com/download`.
- Reabra o PowerShell.
- Verifique se o executavel entrou no PATH.

### `ollama serve` falha

Verifique a porta:

```powershell
Get-NetTCPConnection -LocalPort 11434 -ErrorAction SilentlyContinue
```

Identifique o PID:

```powershell
Get-Process -Id <PID>
```

So encerre o processo se tiver certeza de que ele e antigo ou conflitante.

### API nao responde

- Confirme se `ollama serve` esta rodando.
- Teste `curl.exe http://127.0.0.1:11434/api/tags`.
- Verifique firewall local.
- Reinicie o terminal ou a maquina se o servico ficou preso.

### Modelo nao baixa ou nao carrega

- Verifique conexao com internet.
- Verifique espaco em disco.
- Rode `ollama list` para confirmar downloads parciais.
- Repita `ollama pull <modelo>` se o download foi interrompido.

### Continue.dev nao usa modelo local

- Confirme que a API responde.
- Confirme que o nome do modelo em `config.json` bate com `ollama list`.
- Use `apiBase` como `http://127.0.0.1:11434`.
- Reinicie o VSCode apos editar a configuracao.

## 11. Checklist de Sucesso

- [x] `ollama --version` responde.
- [x] `ollama serve` roda sem erro.
- [x] `curl.exe http://127.0.0.1:11434/api/tags` retorna JSON.
- [x] `ollama pull qwen2.5-coder:7b` conclui.
- [x] `ollama pull qwen2.5-coder:1.5b` conclui.
- [x] `ollama list` mostra os dois modelos.
- [ ] `ollama run qwen2.5-coder:7b` gera resposta.
- [x] `/api/generate` retorna JSON com `response` usando `qwen2.5-coder:1.5b`.
- [ ] Continue.dev responde usando `Qwen Local`.

## Estado Local Validado Nesta Sessao

Comandos executados em 2026-04-28:

```powershell
ollama --version
```

Resultado inicial: comando nao reconhecido.

Acao: instalado via script oficial do Ollama para Windows:

```powershell
irm https://ollama.com/install.ps1 | iex
```

Resultado apos instalacao: `ollama` instalado em:

```text
%LOCALAPPDATA%\Programs\Ollama\ollama.exe
```

Versao validada:

```text
0.21.2
```

```powershell
curl.exe -s -S --max-time 3 http://127.0.0.1:11434/api/tags
```

Resultado inicial: falha de conexao na porta `11434`.

```powershell
Get-NetTCPConnection -LocalPort 11434 -ErrorAction SilentlyContinue
```

Resultado inicial: nenhuma conexao local encontrada.

Servico iniciado:

```powershell
Start-Process -FilePath "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" -ArgumentList "serve" -WindowStyle Hidden
```

API validada:

```powershell
curl.exe http://127.0.0.1:11434/api/tags
```

Resultado: JSON retornado com os modelos `qwen2.5-coder:7b` e `qwen2.5-coder:1.5b`.

Modelos baixados:

```powershell
ollama pull qwen2.5-coder:1.5b
ollama pull qwen2.5-coder:7b
```

Listagem validada:

```text
qwen2.5-coder:7b      dae161e27b0e    4.7 GB
qwen2.5-coder:1.5b    d7372fd82851    986 MB
```

Teste operacional validado:

```powershell
/api/generate com qwen2.5-coder:1.5b
```

Resposta: `OK`.

Teste do `qwen2.5-coder:7b`:

```text
Erro: model requires more system memory (4.3 GiB) than is available (4.2 GiB)
```

Conclusao: sistema local esta ativo com Ollama e `qwen2.5-coder:1.5b`. O `qwen2.5-coder:7b` esta instalado, mas depende de mais memoria livre para ficar operacional nesta maquina.
