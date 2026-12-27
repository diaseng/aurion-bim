# Marketing — atualização 27/12/2026 (noite8): paginação contada bloco por bloco

Rascunho onda 0 Lavras. **Nada publicado, ninguém contatado.** Peça só sai
com texto+canal+hora aprovados. Skills: demo-prova-numero-um-por-vez +
paginacao-alvenaria-estrutural-aurion. Percentual interno não entra em
legenda — vende prova, não porcentagem.

## Livro de prova (cada número da peça tem linha)

| Número | Fonte | Data | Hash/ambiente | Quem conferiu |
|---|---|---|---|---|
| **1.274 blocos** no golden Lavras 10×20 (projeção 8×12, altura premissa 2,60 m): 1.193 inteiros, 70 meios, 11 canaletas | `pacote/quadro-contagem-reconciliada.md` + `modelo-paginado.json`, motor `aurion_paginacao.py` | 27/12/2026 | hash do modelo `ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171` | testes 12/12; canaletas (3+4+4), laterais (377+12) e fundos (248+12) conferidos à mão; cômodo de teste 466 blocos à mão |
| Reconciliação fiadas = elevações = 3D = quantitativo, mesmo GUID | teste `test_reconciliacao_mesmo_guid_hash` (divergência de 1 bloco recusa o pacote) | 27/12/2026 | `evidencia-testes.txt` | teste automatizado |
| SINAPI confirmado **0/147**, RT **0/21**, zero cliente | estado relatado pelo pai + pacote declara candidato/RT vazio | 27/12/2026 | — | declarado na folha de elevação |

Número de terceiro não entra: a contagem do reel que inspirou a técnica é
dele; a nossa é 1.274, do nosso modelo, reconciliada.

## Roteiro-base (um por vez, mesma câmera)

1. **Gancho (0–3 s)**: "1.274 blocos. Não contei nenhum na mão." — fala,
   imagem e texto na tela ao mesmo tempo.
2. **Antes honesto (3–6 s)**: planta 2D do golden 10×20, projeção 8×12.
3. **Um por vez (miolo)**: parede sobe fiada por fiada com contador
   (fiada 7/13), amarração alternada visível, canaleta de verga sobre a
   porta e a janela nomeadas na tela. Animação é a fatia F5 (Colab) — até
   lá, a peça usa a elevação gerada, sem fingir animação pronta.
4. **Fechamento em documento**: elevação em prancha com selo de ensaio,
   caixa da prefeitura vazia NÃO APROVADO, quadro de contagem com GUIDs.
5. **Lacuna no mesmo tamanho**: "RT ainda vazio, SINAPI confirmado zero de
   147, zero cliente — é estudo declarado, não projeto aprovado."
6. **Convite consentido**: demo acompanhada de 30 min para quem constrói em
   Lavras e responder. Sem "comenta PALAVRA", sem DM em massa.

## Legenda rascunho (sem percentual)

> A casa do lote 10×20 aqui de Lavras, parede por parede, fiada por fiada:
> 1.274 blocos contados pelo modelo — inteiro, meio e canaleta de verga —
> com a mesma conta na elevação, no 3D e no quantitativo. Se divergir um
> bloco, o pacote não fecha.
>
> O que ainda não é: não é projeto aprovado. O RT ainda não assinou, o
> custo SINAPI ainda não foi confirmado por profissional habilitado e
> ainda não temos cliente. É estudo declarado, mostrado como ele é.
>
> Você projeta ou constrói em Lavras? Mostro rodando, acompanhado, sem
> compromisso.

## O que não dizer

- Não chamar parede de "estrutural" (sem RT é estudo), nem a elevação A3 de
  prancha de protocolo (físico em Lavras é A1/A0).
- Não prometer preço, economia de obra, aprovação na prefeitura ou
  certificação; SINAPI é candidato 0/147.
- Não usar a contagem, a cena ou o texto do reel de origem.
- Não esconder a lacuna atrás de render; não dizer "pronto" nem percentual.
- Multifamiliar no 10×20 não entra na peça: a lei de Lavras pede 300 m²/12 m
  e o próprio software recusa citando a LC 156/2008 Anexo III.
