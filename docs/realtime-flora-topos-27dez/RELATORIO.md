# Realtime Landscaping Architect → Flora/Topos executado — Aurion ~98,52% → ~98,53% (falta ~1,47%)

Fila concorrentes lagos/praias, candidato 2, engenharia reversa limpa de
fluxo público (Idea Spectrum), nada copiado. Interface congelada, cobertura
atrás da tela. Nada publicado/contatado/gasto, sem merge, PR #2 intocado,
RT vazio, prefeitura NÃO APROVADO, SINAPI por estado com preço fora do módulo.

## Cobertura
- Importação de elevação CSV/planilha x/y/z: fonte/data obrigatórias,
  quarentena nomeada (duplicado, número inválido), hash da carga.
- Curvas de nível marching squares sobre grade IDW + curva como ENTRADA
  (polilinha aberta/fechada numa cota vira pontos de controle do terreno).
- Crescimento de plantas no tempo por premissa fonte/data (curva declarada,
  projeção não promessa) + área de copa futura com limite nomeado.
- Legenda/etiquetas de plantas automáticas; espécie sem catálogo fonte/data
  vai para quarentena, fora da legenda.
- Lista de materiais reconciliada com hash; preço só SINAPI por estado.

## Prova ensaio declarado (kitnets 12×25)
CSV 7 linhas → 5 pontos válidos, 2 em quarentena, desnível 2,36 m.
Curvas equidistância 0,5 m: 103 segmentos (100,5–102,0 m).
Crescimento premissa ensaio: altura 0,8 m (ano 0) → 4,5102 m (ano 5) →
5,965 m (ano 20); copa ano 5 das 42 plantas = 268,6873 m² (soma sem
união, sobreposição não descontada, limite declarado).
Legenda 42 plantas reconciliadas. **10/10 testes OK.**

## Pendentes nomeadas
Importação DXF/DWG de elevação (hoje CSV), catálogo de espécies real com
fonte/data e parâmetros de crescimento por espécie, união geométrica de
copas, estação do ano (Rhino+Lands é o próximo), tela→API ao descongelar,
merge/CI/PR #2, cliente. Próximo da fila: Rhino+Lands Design.
