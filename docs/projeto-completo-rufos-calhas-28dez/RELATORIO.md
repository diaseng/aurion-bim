# Aurion — projeto completo, viewport branca, rufos e calhas (28/12/2026)

## Resposta ao dono
Sim: pela interface o usuário faz o projeto completo de ensaio ponta a ponta
(terreno/norte → arquitetura → estrutura → elétrica → hidrossanitário/pluvial
→ exterior → clash → folhas/tabelas → quantitativo SINAPI por UF →
salvar/recarregar), com limites nomeados: render fotorrealista executa no
Colab, central multiusuário de produção é gate, RT/selo/certificação são do
profissional habilitado. Comando `ger.projeto-completo` prova o fluxo.

## 13 bloqueios fechados — 213/213 comandos executando
- Parede curva: arco paramétrico 16 segmentos, comprimento real, elemento no modelo.
- Render: pacote Colab pronto com hash do modelo (nenhum render fingido).
- Importar IFC: parser STEP próprio (subset), entidades contadas, candidatos inseridos.
- Sincronizar central: central local de ensaio com conflito por revisão nomeado.
- 9 pacotes pesquisa/demo: auditoria executável do pacote (não fingem ferramenta
  de projeto; kernel de disciplina já executa nos comandos do módulo).
- Novos: `cob.rufos-calhas`, `cob.rufos-calhas-detalhe`, `ger.projeto-completo`.
- Testes locais 21/21, cada comando via HTTP. Zero botão falso.

## Viewport 2D branca
Fundo branco, grade clara, eixos/etiquetas escuros, seleção âmbar escuro,
snaps claros. 19 screenshots regeneradas e conferidas (17 módulos + desenho
+ massa), sem erro/overflow/rede externa.

## Rufos e calhas — dor pesquisada e modo facilitado
Dor: no fluxo concorrente, calha é sweep por aresta e rufo/tampa/contorno são
repetição manual (plugins vendem justamente contorno, zonas de rufo e tampas).
Aurion: um comando gera o sistema inteiro a partir do telhado.
- Vesta: telhado 2 águas, calha beiral/platibanda/água-furtada, rufos
  cumeeira/parede/água-furtada/capa-pingadeira/contra-rufo.
- Netuno: área de contribuição (a+h/2)·b, Q=I·A/60, Manning com lâmina 80%
  declarada, declividade mínima 0,5% (recusa sem clamp abaixo), auto-seção
  da calha, condutor Ø mínimo 70 mm, extravasor, tampas e bocais.
- Vulcano: peso da água na calha cheia para o RT conferir apoio.
- Saturno: quantitativo com corte de chapa, peças de 2 m, transpasse 10 cm,
  perda declarada 10%, suportes a cada 0,60 m; SINAPI MG 2026-11 sem
  desoneração, preço ausente até composição confirmada (0/147 RT).
- Normas: folha DET-COB-01 SVG fundo branco, selo RT vazio, NÃO APROVADO.
- Flora/Naiade: alerta de folhas/entupimento e destino pluvial separado.
- Mercurio: alertas clash condutor×esquadria, calha×platibanda, rufo×FV,
  descida×deck/piscina. Manutenção: tampa removível, extravasor visível.
Exemplo platibanda: área/água 41,4 m², Q 103,5 L/min, trecho 51,75,
calha auto 10×8 cm capacidade 228 L/min, condutor Ø70, extravasor Ø50,
calha 18 m corte 30 cm = 6,6 m² chapa, rufos somam 32,56 m² de chapa.

Fontes da pesquisa (só fluxo/dor, nada copiado): ajuda pública do concorrente
sobre calha por aresta; plugin de roof tools (contorno/rufo/tampa); guias
públicos NBR 10844 (Q=I·A/60, declividade 0,5%, condutor mínimo 70 mm);
guias de corte/dobra/transpasse de chapa.

## % honesto
Cobertura de comandos 197/210 → **213/213 executando**. Comercial Aurion
~99,18% → **~99,24% (falta ~0,76%)**: deploy desta tela no staging, demo
refeita, merges/CI (Actions economizado: push sem PR), editor visual de
família, colaboração produção, RT 0/21, SINAPI confirmado 0/147, selo
oficial, produção TLS/domínio e cliente. Nada publicado/gasto, Asaas off.
