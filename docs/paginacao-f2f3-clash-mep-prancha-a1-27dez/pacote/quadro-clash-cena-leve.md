# Quadro F2/F3 — prancha A1 + clash MEP + cena leve (golden Lavras 10×20)

- Status: ESTUDO/ENSAIO DECLARADO — NÃO APROVADO; RT vazio (0/21); prefeitura: AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO
- Folha: A1 841×594 mm, PAG-01/01, revisão R00, elevações 1:100, digital 1:1 (JSON)
- Selo: GENÉRICO DECLARADO — modelo oficial da Prefeitura de Lavras não localizado (busca pública 27/12/2026); trocar pelo oficial antes de protocolar
- Hash modelo F1: `ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171` · Hash F2/F3: `7e790cd7d17b8ec5ce6462a29b5c79f3756cbf8fb21cf3d493c17c9cdeeb147a`
- Total reconciliado: 1274 blocos {'canaleta': 11, 'inteiro': 1193, 'meio': 70} (inalterado pelo clash: bloco furado é contado e nomeado)
- SINAPI MG: candidato, confirmado 0/147, sem preço

## Clash MEP × bloco (todas as interseções nomeadas)

| MEP | Parede | Fiada | Bloco | Posição mm | Área mm² | Estado |
|---|---|---|---|---|---|---|
| CX-ELET-01 | P-FRONTAL | 5 | inteiro | 2600 | 10000 | resolvido_declarado |
| ELET-VERT-01 | P-FRONTAL | 1 | inteiro | 2600 | 5000 | resolvido_declarado |
| ELET-VERT-01 | P-FRONTAL | 2 | inteiro | 2800 | 5000 | resolvido_declarado |
| ELET-VERT-01 | P-FRONTAL | 3 | inteiro | 2600 | 5000 | resolvido_declarado |
| ELET-VERT-01 | P-FRONTAL | 4 | inteiro | 2800 | 5000 | resolvido_declarado |
| ELET-VERT-01 | P-FRONTAL | 5 | inteiro | 2600 | 2500 | resolvido_declarado |
| HID-HORIZ-01 | P-FUNDOS | 2 | inteiro | 2000 | 30000 | resolvido_declarado |
| HID-HORIZ-01 | P-FUNDOS | 2 | inteiro | 2400 | 30000 | resolvido_declarado |
| HID-HORIZ-01 | P-FUNDOS | 2 | inteiro | 2800 | 30000 | resolvido_declarado |
| HID-HORIZ-01 | P-FUNDOS | 2 | inteiro | 3200 | 30000 | resolvido_declarado |
| PONTO-HID-01 | P-LATERAL-E | 2 | inteiro | 4800 | 10000 | resolvido_declarado |

Resumo: 4 elementos MEP, 11 interseções, 0 bloqueantes, 10 blocos furados contados (CX-ELET-01 e ELET-VERT-01 furam o mesmo inteiro da fiada 5 frontal, em trechos vizinhos sem se sobrepor).
Bloqueante recusa o pacote nomeando parede/fiada: furo ou detalhe não declarado, canaleta de verga/contraverga, abertura, MEP×MEP, diâmetro maior que a espessura declarada, GUID divergente, MEP fora da parede ou sem fonte/data.

## Cena leve P0 (atrás da tela, medido no dado)

- **14 Instance scattering / instancing** — onde: blocos da paginação, por tipo; parâmetro: 3 tipos, 1274 instâncias, GUID por elemento preservado no dado; custo medido no dado: draw calls ingênuo 1274 → instanciado 3; como desligar: toggle instancing na demo; contagem não muda.
- **21 Draw-call batching** — onde: lote por tipo de bloco, sem fundir GUID; parâmetro: 1 lote/tipo na viewport; dado completo fora dela; custo medido no dado: 3 lotes p/ 1274 blocos; como desligar: toggle batching; volta a 1 chamada/bloco.
- **19 Frustum culling** — onde: paredes fora da câmera não desenham; parâmetro: visíveis 1274/1274 no recorte declarado; custo medido no dado: quantitativo permanece 1274 com ou sem culling; como desligar: toggle culling; desenho completo, mesma conta.
- **22 LOD / proxy leve** — onde: proxy caixa na viewport, geometria completa no render; parâmetro: proxy = 12 triângulos/bloco (caixa); custo medido no dado: 15288 triângulos de proxy p/ 1274 blocos; como desligar: toggle proxy; render usa geometria completa.
- FPS: NÃO MEDIDO nesta rodada (sem aparelho declarado) — nenhum número de fps entra em marketing.
- DOF/motion blur/bloom desligados na viewport de projeto.

Classificação: estudo declarado sem RT — nenhuma parede é chamada de estrutural; veredito é do profissional habilitado.
