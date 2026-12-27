# Perfil de premissas do escritório/usuário — Aurion (27/12/2026)

Ordens do dono: 19:47 RT do escritório pré-preenchido no pacote early
adopters; 19:48 "inclusive BDI e outras questões dependentes do
projetista ou usuário"; decisão 19:48: **RT pré-preenchido ENTRA no
pacote early adopter**. Aurion ~98,37% → **~98,38%** (falta ~1,62%),
+0,01 honesto, atrás da interface congelada (nenhum arquivo de UI
tocado; item 5 documentação já executado, sem colisão — arquivos
novos). Nada publicado/contatado/gasto, Asaas por último, zero cliente.

## Inventário — tudo dependente de projetista/usuário/RT pré-preenchível autorizado

Cada campo: quem declara + fonte + data obrigatórios, hash na trilha,
revogação a qualquer tempo (volta a ausência), não preenchido =
**ausência declarada**, nunca default inventado.

| Grupo | Campos | Quem declara |
|---|---|---|
| RT/escritório | nome, título, CREA/CAU+UF, disciplinas, e-mail, validade registro, razão social, logo (hash), selo padrão, padrão de prancha | RT / escritório |
| Orçamento | BDI direto **ou** componentes AC/SG/R/DF/L/I, encargos sociais, SINAPI UF/regime/data-base, margem, prazo padrão, condições comerciais, validade da proposta | projetista/usuário / escritório |
| Premissas técnicas | coeficientes estrutural/elétrica/hidráulica/MEP-incêndio/fundação-sondagem, biblioteca de famílias | RT / escritório |

## Implementado (`aurion_perfil_premissas.py`, 8/8 testes)

- Declaração incompleta (sem valor/declarante/fonte/data) recusa;
  campo desconhecido recusa; revogação volta a ausência declarada.
- **BDI só entra no Saturno quando declarado**: direto, ou componentes
  completos pela fórmula (1+AC+SG+R)(1+DF)(1+L)/(1−I)−1; componente
  faltando = ausência nomeada com lista, orçamento sai sem BDI.
  Prova ensaio declarado: componentes 4/0,8/1,27/1,23/7,4/8,65 →
  BDI 26,24%; parede MG R$ 9.484,09 → R$ 11.972,72 com BDI declarado;
  sem declaração, total segue R$ 9.484,09 "BDI ausente".
- Selo sai com RT do escritório autorizado; **assinatura e ART/RRT
  sempre vazias — ato do RT**; sem RT declarado, marca "anteprojeto —
  sem assinatura".
- SINAPI por estado: UF/regime/data-base do perfil conferem com o
  projeto; divergência recusa sem conversão.
- Trilha/hash de declaração, revogação e cada uso em orçamento.

## Oferta/pacote

RT do escritório pré-preenchido + perfil de premissas (BDI e demais)
**incluídos no pacote early adopter Aurion**, preço vigente mantido:
Profissional R$ 1.490 + R$ 1.490 + R$ 299/mês — nenhum valor novo
inventado. Opção nomeada para decisão futura do dono, sem preço:
onboarding assistido de perfil para escritórios maiores
(Escritório/Construtora) — só entra com valor aprovado por ele.
Responsabilidade técnica nunca da Aurion: RT é do escritório,
software preenche o autorizado e calcula; RT concorda e assina.

Pendentes nomeadas: tela de onboarding/perfil ao descongelar
interface, verificação CREA/CAU é do escritório declarada, texto
comercial peça a peça aprovado antes de divulgar, merge/CI/PR #2,
gateway/produção/cliente.
