# AURION PRO UI LAYOUT FINAL

## Final screen hierarchy

1. Header de produto com branding, command palette e toggles globais.
2. Ribbon principal com grupos por contexto do modulo.
3. Browser esquerdo com arvore canonica de produto.
4. Canvas/workspace central.
5. Inspector direito contextual e honesto.
6. Status dock inferior com quantidades, custo e logs.

## Layout

```text
+----------------------------------------------------------------------------------+
| Header / Branding / Command Palette / View 2D-3D / User                         |
+----------------------------------------------------------------------------------+
| Browser Esquerdo | Ribbon + Workspace Central / Canvas / Viewer | Inspector     |
| Project Browser  | Create Modify Analyze Annotate Catalog View  | Contextual     |
| Hub / Vesta ...  | ------------------------------------------------------------- |               |
| Layout presets   | Modeling surface / viewer / direct editing / tool flows      |               |
+----------------------------------------------------------------------------------+
| Status dock: quantities | budget | logs | runtime                                |
+----------------------------------------------------------------------------------+
```

## Ribbon groups

- Create: elementos por modulo.
- Modify: mover, rotacionar, alinhar, copiar e constraints.
- Analyze: custo, consistencia, clima, clashes, prechecks.
- Annotate: cotas, niveis, grids, labels, sheets.
- Catalog: familias, materiais, library picker, assets.
- View: 2D, 3D, layers, federation.
- Export: reports, sheets, IFC assist, package.

## Browser tree

- Projetos
- Nucleo: Core, Kernel BIM, Editor
- Arquitetura: Vesta
- Disciplinas: Vulcano, Jupiter, Netuno, Apolo
- Interoperabilidade: Mercurio
- Custos: Saturno
- Outdoor: Topos, Urban, Flora, Naiade, Stadium
- Interiores: Lares
- AI: Minerva

## Inspector logic

- Sem selecao: mostra modulo ativo, preset e quick actions reais.
- Com selecao: mostra selection set, contexto do modulo e encaminha para o inspector real do modulo.
- Nunca inventa propriedades editaveis que nao estejam ligadas ao workspace real.

## Canvas states

- Empty project.
- Authoring 2D.
- Authoring 3D.
- Federation overlay.
- Review/compliance.
- Cost/documentation handoff.

## Command hierarchy

- command palette -> modulo
- command palette -> layout preset
- ribbon -> acao
- canvas -> selecao / desenho / drag
- inspector -> parametros reais do modulo

## Onboarding flow

Hub -> abrir projeto -> entrar em Vesta -> desenhar parede -> mover/editar -> revisar custo/documentacao -> abrir disciplina -> ver federacao.
