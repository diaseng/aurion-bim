# Sprint 124 · Web MVP Companion

Este é um **demonstrador web autocontido** entregue pelo Sprint 124 (Product Evolution + Full Audit + Status Documentation).

## Regra canônica respeitada

- **NÃO substitui** os módulos canônicos em `frontend/`, `apps/` ou `engines/`
- **NÃO é uma implementação paralela** — é apenas um candidato de demo (referência para HF Spaces)
- HF Demo continua sendo derivada do produto real conforme regra canônica travada no Sprint 123

## O que este MVP entrega

Fluxo end-to-end implementado do zero como referência de UX:

```
Novo Projeto → Vesta → Lares → Naiade → Saturno → Salvar → Reabrir → Continuar edição
```

- **Vesta:** canvas 2D com paredes, portas, janelas; snap; preview com dimensão em metros; seleção/edição/exclusão
- **Lares:** catálogo com 17 famílias de mobiliário; preview, inserção, arraste, propriedades editáveis
- **Naiade:** 10 famílias externas (piscinas, decks, mobiliário externo, churrasqueira)
- **Saturno:** área construída (envoltória convexa), quantitativos, orçamento demonstrativo em BRL
- **UX:** 100% português (Chivo · IBM Plex Sans · JetBrains Mono); Undo/Redo 100 níveis; Auto-Save 5s; projeto exemplo "Casa Térrea"
- **Persistência:** MongoDB

## Stack

- Frontend: React 19 + React Router 7 + Zustand + shadcn/ui + Tailwind (CRA/craco)
- Backend: FastAPI + Motor (MongoDB)
- Fontes: Chivo, IBM Plex Sans, JetBrains Mono (Google Fonts)

## Como rodar localmente

Requisitos: MongoDB rodando (`mongodb://localhost:27017`), Python 3.11+, Node 20+, yarn.

### Backend
```bash
cd demo/sprint124_web_mvp/backend
cp .env.example .env  # ajustar se necessário
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

### Frontend
```bash
cd demo/sprint124_web_mvp/frontend
cp .env.example .env  # apontar REACT_APP_BACKEND_URL
yarn install
yarn start
```

Acesse `http://localhost:3000`. Clique em **"Projeto Exemplo"** para começar.

## Endpoints

- `GET  /api/` — status do serviço
- `GET  /api/health`
- `POST /api/projects` — criar
- `GET  /api/projects` — listar (sem `data`)
- `GET  /api/projects/{id}` — abrir
- `PUT  /api/projects/{id}` — salvar
- `DELETE /api/projects/{id}` — excluir
- `GET  /api/catalog/lares` · `GET /api/catalog/naiade` — catálogos
- `GET  /api/projects/{id}/saturno` — quantitativos + orçamento

## Diferenças do produto real (por design)

| Item                 | Produto real (canônico)                     | Este demo                         |
|----------------------|---------------------------------------------|-----------------------------------|
| Stack frontend       | Vite + TypeScript                           | CRA + JavaScript                  |
| Módulos ativos       | 13 canônicos + operacionais                 | 4 CORE ativos + 8 `PLANNED`       |
| Área construída      | Room detection preciso                      | Envoltória convexa (aproximada)   |
| Orçamento            | SINAPI (custos reais brasileiros)           | Preços internos demonstrativos    |
| Persistência         | ProjectStore canônico + backend orchestrator | MongoDB simples via FastAPI       |
| Engines Python       | vesta/saturno/naiade/... reais               | inexistente (tudo no FastAPI)     |

## Próximos passos sugeridos

1. Publicar em HF Spaces via `.github/workflows/hf_deploy_template.yml`
2. Bridge do demo para consumir os engines Python reais (`engines/vesta`, `engines/saturno`)
3. Absorver funcionalidades específicas do demo no produto canônico (se validadas)
4. Room detection preciso substituindo envoltória convexa
5. Snap ortogonal com Shift, export PDF/CSV do Saturno

## Documentação relacionada

- `docs/reports/sprint124_initial_audit.md`
- `docs/reports/sprint124_final_audit.md`
- `docs/reports/sprint124_report.md`
