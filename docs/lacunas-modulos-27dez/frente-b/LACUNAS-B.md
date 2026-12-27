# Aurion BIM — Lacunas Frente B (MEP · Flora · Naiade) — 27/12/2026

Kitnets 12×25 (300 m²), 8 un., 135 m²/pav, h=6,65 m, Lavras/MG, anteprojeto, **RT 0/21**.
Interface congelada, nada de UI. Kernel: `aurion_lacunas_b.py` (Python stdlib).
**Software é ferramenta; veredito é do profissional habilitado.** Selo RT vazio
(`rt_nome/rt_registro/rt_assinatura = None`) em toda saída. Ids estáveis
determinísticos. Recusas sem clamp: valor fora de faixa ou premissa ausente =
`Recusa` com código nomeado, nunca ajuste silencioso.

**Rota de execução declarada:** pesquisa pública web (fontes abaixo) + kernel
Python stdlib local, testes locais. Sem pool externo nesta frente, sem
publicar/contatar/gastar, sem merge/push (pai integra).

## Tabela lacuna → fechada/pendente + destrave

| Lacuna (tela) | Estado | O que o kernel faz | Destrave / pendente |
|---|---|---|---|
| MEP: rede de hidrantes lançada e dimensionada por instrução técnica | **Fechada (kernel)** | `mep_rede_hidrantes`: pontos/trechos lançados, perda de carga Hazen-Williams (C = premissa declarada), velocidade, reserva **Q×t**, pressão residual; dispensa **nunca presumida** (alegar sem documento-fonte = recusa `DISPENSA_SEM_FONTE`) | Vazão/pressão mínimas, isenções e PSCIP: RT conforme CBMMG IT 17 vigente — parâmetros entram como premissa, tabela não transcrita |
| MEP: sprinklers (rede) | **Fechada (kernel)** | `mep_sprinklers`: bicos lançados, Q/bico = densidade×área de cobertura (premissas), simultâneos, reserva Q×t; dispensa nunca presumida | Classe de risco/densidade/área de operação: premissa do RT (CBMMG IT 18) |
| MEP: rota de fuga | **Fechada (kernel), veredito bloqueado nomeado** | `mep_rota_fuga`: grafo + Dijkstra determinístico; prova porta→escada **7,0 m**; sem limite com fonte declarada (NBR 9077/IT 08) → `BLOQUEADO_LIMITE_SEM_PREMISSA_FONTE` | RT declara limite + fonte (edição vigente) para liberar veredito |
| MEP: gás (modelagem) | **Fechada por premissa; sem premissa recusa** | `mep_gas_rede`: pontos de consumo kW→m³/h via PCI premissa; trechos com modelo declarado Δp=k·L·Q²/D⁵ (k premissa); compara com perda admissível premissa | Norma de gás aplicável/edição e pressões: **ausência declarada**, premissa do RT |
| MEP: climatização/HVAC (modelagem) | **Fechada (kernel)** | `mep_hvac_carga`: transmissão ΣU·A·ΔT + ocupação + iluminação (+equipamentos/solar só se declarados; ausência nomeada), W/BTU/h/TR, seleção conceitual por capacidade nominal **sem fabricante**; sem capacidade ≥ carga = recusa | U/ΔT/q_pessoa/capacidades são premissas de entrada; projeto HVAC detalhado é do RT |
| Flora: permeável ligado à certidão | **Calculado; veredito bloqueado nomeado** | `flora_permeavel`: % do lote por superfícies×fator premissa; prova kitnets **102/300 = 34% hipótese**; sem certidão → `BLOQUEADO_CERTIDAO_AUSENTE` | **Certidão de zoneamento de Lavras/MG** com permeável exigido (fonte nomeada) |
| Flora: irrigação ligada ao Netuno | **Fechada (kernel)** | `flora_irrigacao` (`NETUNO-IRRIGACAO-01`): demanda L/dia por área×lâmina premissa/eficiência, vazão na janela, perda de carga do trecho, pressão requerida vs disponível premissa, reservatório Netuno = demanda×autonomia | Lâminas por espécie e pressão disponível real do Netuno: premissas a confirmar em campo/RT |
| Flora: catálogo espécies/sombra/manutenção | **Fechada (estrutura)** | `flora_catalogo`: fonte+data por espécie ou `AUSENCIA_NOMEADA_FONTE_OU_DATA`; sombra (copa m²) e manutenção como dados | Popular catálogo real (prova 25/12) com fonte/data por espécie — não inventado aqui |
| Naiade: dimensionamento hidráulico completo lago/piscina 31,86 m² | **Fechada (kernel, por premissa)** | `naiade_dimensionamento`: volume A×prof. média, renovação Q=V/t, área filtrante, Ø filtro equivalente, potência da bomba ρgQH/η, perda de carga de trechos, casa de máquinas (lista), bordas/deck quantitativo, checklist de segurança **sem veredito** | Profundidade/tempo de renovação/vel. filtração/HMT são premissas; **norma de piscina (edição) = ausência declarada mantida** |
| Naiade no programa kitnets | **Registrado** | Lago natural 31,86 m² no fundo do lote, **fora do programa kitnets R60** (famílias de catálogo não alteradas) | — |

## Contas conferíveis (testes)

- Hazen-Williams: L=100 m, Q=10 L/s, D=100 mm, C=130 → hf = 10,67·100·0,010^1,852/(130^1,852·0,100^4,87) ≈ **1,90 m** (kernel: 1,9017 m).
- Reserva hidrantes: 0,005 m³/s × 30 min = **9,0 m³**. Sprinklers: 5 mm/min × 12 m² = 60 L/min/bico; 4 simultâneos → 0,004 m³/s; reserva 30 min = **7,2 m³**.
- Rota porta→escada: 3+4 = **7,0 m**. Permeável: 102/300 = **34%**.
- Irrigação: 100 m² × 2 mm/dia ÷ 0,8 = **250 L/dia**; reservatório 3 dias = 750 L.
- Lago: 31,86 × 1,2 = **38,232 m³**; renovação premissa 6 h → **6,372 m³/h**; filtro a 30 m/h premissa → 0,2124 m².
- HVAC: 2×10×8 + 2×130 + 100 = **520 W** (≈1.774 BTU/h).

## Fontes (consultadas 27/12/2026; só métodos/escopo, sem transcrever tabelas pagas)

- CBMMG IT 17 — Sistema de Hidrantes e Mangotinhos (1ª ed., portaria 70/2022): https://www.bombeiros.mg.gov.br/storage/files/shares/intrucoestecnicas/IT_17_1a_Ed_portaria_70_emenda_21.pdf
- CBMMG IT 08 — Saídas de Emergência (ref. NBR 9077): https://bombeiros.mg.gov.br/images/stories/dat/it/it08_2006_1a_edicao.pdf
- CBMMG IT 18 — Chuveiros Automáticos (escopo, via literatura PSCIP/UFMG): https://repositorio.ufmg.br/server/api/core/bitstreams/1b9efe30-3145-4d8c-9b0d-274c97a9c933/content
- Hazen-Williams SI e coeficientes C típicos por material: https://ferramentasdoengenheiro.com/calculadoras/perda-de-carga/ · https://en.wikipedia.org/wiki/Hazen%E2%80%93Williams_equation
- Carga térmica simplificada (parcelas transmissão/ocupação/iluminação; 1 W = 3,412 BTU/h): https://repositorio.ifsc.edu.br/server/api/core/bitstreams/bf221c75-3c88-42d0-954f-f0919e02804a/content
- Irrigação (1 mm/m² = 1 L; lâmina bruta = líquida/eficiência; reservatório por autonomia): https://calculadoras.modelosdez.com.br/agro-e-animais/calculadora-de-irrigacao · https://irrigat.com.br/saiba-como-calcular-o-tamanho-do-reservatorio/
- Piscina (método V=A·Hm, Q=V/t apenas; **tabela/edição normativa não adotada — ausência declarada**): https://suporte.unmep.com.br/docs/documentacao-tecnica/piscina/volume-e-tempo-de-filtragem

Parâmetro normativo sem fonte citável acima = premissa declarada de entrada,
fail-closed. Nenhum texto protegido/tabela paga copiado.

## Arquivos

- `aurion_lacunas_b.py` — kernel (MEP/Flora/Naiade + `prova_kitnets_12x25()`)
- `test_aurion_lacunas_b.py` — 23 testes unittest (perda de carga, Q×t, permeável %, volume/renovação, recusas, determinismo)
- `evidencia-testes.txt` — rodada real (23 testes OK, exit=0)
- `LACUNAS-B.md` — este arquivo
