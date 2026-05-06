# CODEX_GUIDE.md

## Guia para Usar Codex no Projeto Aurion BIM

### Como rodar testes
```bash
# Testes unitários básicos
python -m pytest tests/unit/ -v

# Testes ignorando experimentais
python -m pytest --ignore=tests/_experimental --tb=short -x

# Testes com output detalhado
python -m pytest tests/ -v --tb=long
```

### Como rodar compileall
```bash
# Compilar todos os arquivos Python
python -m compileall apps tests tools -q

# Verificar syntax errors
python -m py_compile apps/**/*.py
```

### Como corrigir erros
1. **Syntax Errors**: Rode `python -m compileall` para identificar
2. **Import Errors**: Verifique se todos os módulos estão instalados
3. **Test Failures**: Rode testes individuais com `-v` para debug
4. **Runtime Errors**: Use logging e debug prints

### Como executar prompts incrementalmente
1. **Quebre tarefas grandes** em subtarefas menores
2. **Teste cada mudança** antes de prosseguir
3. **Use versionamento** para reverter se necessário
4. **Documente mudanças** no CHANGELOG.md

### Como evitar loops
- **Defina objetivos claros** para cada prompt
- **Limite escopo** de mudanças
- **Teste frequentemente** durante desenvolvimento
- **Use ferramentas apropriadas** (não edite manualmente grandes arquivos)
- **Peça feedback** se estiver perdido

### Comandos Essenciais
```bash
# Ativar ambiente
call aurion_env_activate.cmd

# Instalar dependências
pip install -r requirements.txt

# Rodar backend
python -m uvicorn apps.orchestrator_app:app --reload

# Rodar engine específico
python -m uvicorn apps.vesta.engine_vesta_app:app --host 0.0.0.0 --port 8001

# Verificar saúde
curl http://localhost:8000/health
```

### Debugging Workflow
1. Rode testes unitários
2. Verifique logs do servidor
3. Teste endpoints manualmente com curl
4. Use debugger do VS Code se necessário
5. Verifique arquivos de configuração

### Prevenção de Problemas
- Sempre ative o ambiente virtual antes de trabalhar
- Rode `compileall` após mudanças significativas
- Mantenha requirements.txt atualizado
- Use branches para features experimentais