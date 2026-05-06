# START_HERE_FOR_NEW_GPT.md

## Guia de Início para Nova Conta GPT

### 1️⃣ O que é o projeto
O Aurion BIM é uma plataforma SaaS completa de Building Information Modeling que oferece uma alternativa inteligente e acessível ao Revit. Combina modelagem paramétrica, estimativa de custos automática, simulações avançadas e IA integrada em uma solução web-based.

### 2️⃣ Onde está o código
Todo o codigo esta localizado na raiz clonada do repositorio (`<repo>/`). A estrutura principal inclui:
- `apps/`: Módulos da aplicação
- `tests/`: Testes automatizados
- `docs/`: Documentação completa
- `aurion_data/`: Dados persistentes

### 3️⃣ Como continuar o desenvolvimento
1. **Ative o ambiente**: Execute `aurion_env_activate.cmd`
2. **Instale dependências**: `pip install -r requirements.txt`
3. **Rode testes**: `python -m pytest --ignore=tests/_experimental --tb=short -x`
4. **Verifique saúde**: `curl http://localhost:8000/health`
5. **Inicie desenvolvimento** seguindo o roadmap consolidado

### 4️⃣ Quais documentos ler primeiro
**Ordem recomendada:**

1. **`AURION_PROJECT_MASTER_CONTEXT.md`** - Visão geral completa do projeto
2. **`ROADMAP_CONSOLIDATED.md`** - Status atual e próximos passos
3. **`CODEX_GUIDE.md`** - Como trabalhar com o código
4. **`DEVELOPMENT_PIPELINE.md`** - Pipeline de desenvolvimento
5. **`IMPORTANT_FILES_INDEX.md`** - Arquivos importantes
6. **`PROJECT_FOLDER_STRUCTURE.md`** - Estrutura de pastas

### Próximos Passos Imediatos
- Completar a UI do editor paramétrico
- Implementar sistema de colaboração
- Desenvolver marketplace de plugins
- Preparar infraestrutura SaaS

### Contato e Suporte
Para dúvidas específicas, consulte a documentação em `docs/` ou os arquivos de referência no repositório.
