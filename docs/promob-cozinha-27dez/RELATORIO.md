# Promob cozinhas planejadas executado — Aurion ~98,57% → ~98,58% (falta ~1,42%)

Fila engenharia reversa limpa (playlist registrada 27/12 20:13, Promob 35
vídeos): inspiração de fluxo módulos/ferragens/materiais/plano de corte,
biblioteca e regra construtiva próprias, nada copiado de tela/texto/dataset/
biblioteca. Interface congelada, cobertura atrás da tela. Nada publicado/
contatado/gasto, sem merge, PR #2 intocado, RT selo vazio.

## Cobertura (`aurion_promob_cozinha.py`)
- Módulos paramétricos balcão/gaveteiro/aéreo/torre/canto com faixa de
  dimensão declarada — fora da faixa recusa sem clamp.
- Explosão em peças: laterais, base, travessas, fundo 6 mm, prateleiras,
  portas, frentes e caixa de gaveta 15 mm; bitola/cor só com premissa
  fonte/data, bitola fora do catálogo recusa.
- Ferragens contadas: dobradiças por altura da porta, corrediças por gaveta,
  puxadores, pés reguláveis, pistão basculante no aéreo.
- Fita de borda quantificada por peça (frentes e laterais).
- Plano de corte guilhotina best-area-fit com kerf, peça pode girar,
  **chapa por bitola** (18/15/6 mm nunca misturam), colocações dentro da
  chapa provadas em teste, área peças + perda = área chapas reconciliado.
- Quantitativo Saturno SINAPI por estado: linha por bitola/fita/ferragem
  com UF/regime/data-base; sem preço na tabela da UF = ausência nomeada
  fora do total; preço de outra UF recusa `UF_DIVERGENTE`; BDI ausente,
  só declarado no perfil do escritório; confirmado RT 0.

## Prova ensaio declarado (cozinha 6 módulos)
Balcão pia 1,20 + gaveteiro 0,60/4 gavetas + balcão cooktop 0,80 +
aéreo 1,20 + basculante 0,80 + torre forno 2,10, MDF 18 mm premissa:
**74 peças de corte, fita de borda 55,7675 m**, ferragens 18 dobradiças,
5 pares de corrediças, 14 puxadores, 16 pés, 1 pistão.
Chapas 2,75×1,85 premissa: **7 chapas** (18 mm: 4, aproveitamento
76,68%; 15 mm: 1; 6 mm: 2), área peças 22,6179 m² + perda 12,9946 m²
= 35,6125 m² reconciliado. **13/13 testes OK.**

Diferencial no modelo federado: cozinha nasce com Jupiter (pontos) e
Netuno (pia) no clash Mercurio, lei municipal e SINAPI por estado.

Pendentes nomeadas: otimizador de corte com reaproveitamento de retalho
entre projetos, catálogo de ferragens/eletros/cubas com fonte/data,
guarda-roupa/dormitório (P3), materiais/render humanizado (P4),
tela→API ao descongelar, merge/CI/PR #2 do dono, cliente.

**Próximo da fila: Hellomob** (engenharia do módulo/MDF/fita → cozinha
completa → CorteCloud pedido consentido).
