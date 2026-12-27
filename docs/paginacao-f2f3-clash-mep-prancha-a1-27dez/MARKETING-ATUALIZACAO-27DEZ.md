# Marketing — atualização 27/12/2026 (noite9): prancha A1 + clash MEP nas fiadas

Rascunho onda 0 Lavras. **Nada publicado, ninguém contatado.** Peça só sai
com texto+canal+hora aprovados. Skills: demo-prova-numero-um-por-vez +
paginacao-alvenaria-estrutural-aurion (F2+F3) + cena-3d-bonita-leve
(instancing/batching/culling/LOD medidos no dado). Percentual interno não
entra em legenda — vende prova, não porcentagem.

## Livro de prova (cada número da peça tem linha)

| Número | Fonte | Data | Hash/ambiente | Quem conferiu |
|---|---|---|---|---|
| **1.274 blocos** no golden Lavras 10×20 (1.193 inteiros, 70 meios, 11 canaletas), contagem inalterada pelo clash | `pacote/quadro-clash-cena-leve.md` + `modelo-f2f3.json` | 27/12/2026 | hash modelo `ae46ddf7…`, hash F2/F3 no manifesto | testes F2/F3 + regressão F1; contagem à mão da noite8 |
| **11 interseções MEP×bloco** nomeadas (4 elementos: caixa, eletroduto vertical, tubulação, ponto hidráulico), **0 bloqueantes**, **10 blocos furados contados** | quadro clash da prancha A1 | 27/12/2026 | premissas MEP declaradas de ensaio, sem dado de cliente | conferido à mão: 1+5+4+1=11; caixa+eletroduto furam o mesmo inteiro da fiada 5 |
| Prancha **A1** com elevações 1:100 e selo genérico declarado, caixa da prefeitura vazia NÃO APROVADO | `pacote/prancha-paginacao-clash-A1.pdf` | 27/12/2026 | A1 = formato de protocolo físico em Lavras (LC 425/2021); modelo oficial do selo não localizado | screenshot da folha conferida visualmente |
| Cena leve: **1.274 → 3 draw calls** por instancing/batching por tipo; proxy LOD 15.288 triângulos | quadro cena leve P0 | 27/12/2026 | medido no dado do modelo, atrás da tela congelada | teste automatizado; **fps não medido** — nenhum número de fps na peça |
| SINAPI confirmado **0/147**, RT **0/21**, zero cliente | estado relatado pelo pai + folha declara | 27/12/2026 | — | declarado na própria prancha |

## Roteiro-base (um por vez, mesma câmera)

1. **Gancho (0–3 s)**: "O eletroduto fura 5 fiadas. O Aurion nomeia as 5."
   — fala, imagem e texto na tela ao mesmo tempo.
2. **Antes honesto (3–6 s)**: elevação da parede frontal sem MEP.
3. **Um por vez (miolo)**: caixa de passagem entra (1 bloco), eletroduto
   sobe (fiadas 1 a 5), tubulação atravessa os fundos (4 blocos), ponto
   hidráulico (1 bloco) — contador de interseções 1→11, cada uma nomeada
   parede/fiada/bloco. Depois o bloqueio: caixa sobre a canaleta da verga
   e o pacote recusa, nomeando o motivo.
4. **Fechamento em documento**: prancha A1 inteira — elevações 1:100,
   detalhe ampliado, quadro clash, selo genérico declarado e caixa da
   prefeitura vazia NÃO APROVADO.
5. **Lacuna no mesmo tamanho**: "RT ainda vazio, SINAPI confirmado zero de
   147, zero cliente, selo ainda genérico — é estudo declarado, não
   projeto aprovado."
6. **Convite consentido**: demo acompanhada de 30 min para quem constrói
   em Lavras e responder. Sem "comenta PALAVRA", sem DM em massa.

## Legenda rascunho (sem percentual)

> Na casa do lote 10×20 aqui de Lavras, a parede já nasce paginada fiada
> por fiada — e agora a instalação entra na mesma conta: caixa,
> eletroduto e tubulação cruzam 11 blocos, cada cruzamento nomeado por
> parede e fiada, sem mudar a contagem de 1.274 blocos. Se a caixa cair
> sobre a verga da janela, o pacote não fecha: ele recusa e diz o porquê.
>
> O que ainda não é: não é projeto aprovado. O selo da prancha A1 ainda é
> genérico declarado, o RT ainda não assinou, o custo SINAPI ainda não
> foi confirmado por profissional habilitado e ainda não temos cliente.
>
> Você projeta ou constrói em Lavras? Mostro rodando, acompanhado, sem
> compromisso.

## O que não dizer

- Não dizer "aprovado pela prefeitura", nem que o selo é o modelo oficial
  (não foi localizado; caixa do carimbo está vazia e diz NÃO APROVADO).
- Não chamar parede de "estrutural" sem RT, nem o detalhe ampliado 1:20
  de escala de protocolo (elevações são 1:100; digital 1:1).
- Não prometer fps, preço, economia de obra ou aprovação; SINAPI é
  candidato 0/147 e fps não foi medido nesta rodada.
- Não esconder a lacuna atrás de render; não dizer "pronto" nem percentual.
- Multifamiliar no 10×20 não entra na peça: a lei de Lavras pede
  300 m²/12 m e o software recusa citando a LC 156/2008 Anexo III.
