# Aurion — catálogos próprios em profundidade (28/12/2026)

Ordem do dono (autonomia total, interface descongelada): engenharia
reversa limpa de catálogos frente a Revit/Archicad/AltoQi/Edificius/
Promob/SketchUp, um por vez, sem copiar biblioteca/layout/ícone/texto.
Base auditada antes de duplicar: `dores-interface-28dez` (294 comandos,
Ctrl+K de comandos, favoritos/recentes de comando), `modelador-gestual-28dez`,
`altoqi-automatico-28dez`, e as bibliotecas anteriores
(`biblioteca-completa-25dez` 173 famílias sem tela de catálogo,
`familias-parameticas-27dez`, `edificius-e10-biblioteca-27dez`,
`jardinagem-catalogo-irrigacao-25dez`) — esta rodada liga o catálogo à
tela→API sobre o mesmo app, sem recriar família de terceiro.
Base: ~99,55%, 294 comandos, 17 módulos, viewport branca, preço
Profissional R$ 299/mês. Software é ferramenta; veredito é do
profissional habilitado. Selo RT vazio 0/21 · prefeitura NÃO APROVADO ·
SINAPI sempre por UF/regime/data-base (MG, sem_desoneracao, 2026-11,
seleção Muse 54/147, confirmado RT 0/147) · Asaas desligado ·
nada publicado/gasto/contatado.

## Implementado (tela → API, zero botão falso)
Novo kernel `aurion_catalogo.py` + 15 comandos `cat.*` (**309 no total**)
e painel "Catálogo de famílias" na tela:
- **68 famílias paramétricas originais** (4 por módulo × 17 módulos),
  tipos compacto/padrão/amplo, parâmetros largura/profundidade/altura
  com faixa e unidade, premissas declaradas (conceitual/premissa no nome).
- **Busca/filtro/favoritos/recentes:** busca sem acento por
  token/prefixo em nome/módulo/categoria/tags; filtros módulo, licença,
  peso proxy máximo, só favoritos; ordenação relevância/nome/peso;
  ★ favoritar e ↺ recentes no painel; **Ctrl+K acha comando e família**
  na mesma paleta, clique insere.
- **Metadados obrigatórios:** fonte/licença/data/autor em cada família;
  ausência ou licença desconhecida = família quebrada recusada.
- **LOD:** proxy leve 24 tri/6–9 KB na viewport × detalhe
  1.200–2.400 tri no render, mesma versão/hash; proxy pesado (>240 tri)
  ou LOD invertido recusados.
- **Versionamento com hash:** sha256 do conteúdo, histórico de
  versão/hash, conflito de base nomeado (409), hash adulterado detectado.
- **Importação IFC/CSV declarada com quarentena:** importado não entra
  no catálogo; linha inválida recusada com linha/motivo; promoção só com
  metadados completos + licença permitida (+ fabricante registrado),
  duplicado recusado. Exportação CSV e IFC declarado (subconjunto de
  entidades, sem alegar certificação) com hash.
- **Fabricante só autorizado/CC0 com registro:** sem autorização
  registrada, recusa; CC0 exige fonte/data. Fabricantes reais
  autorizados hoje: **0** (ausência nomeada; só registro de ensaio).
- **Preço SINAPI por UF sem inventar:** preço embutido na família é
  recusado pelo validador; `cat.preco-sinapi` só devolve preço com
  UF/regime/data-base exatos do projeto e linha confirmada por RT —
  outra UF/regime/data-base recusados, sem média entre estados; sem
  confirmação, ausência nomeada (54/147 em quarentena, 0/147 confirmado).
- **Auditoria RT:** `cat.auditar` lista famílias/módulos/quebradas/
  quarentena/fabricantes/SINAPI com **decisão vazia** — quem decide é o RT.
- **Família quebrada detectada/recusada sem clamp:** padrão fora da
  faixa, min>max, NaN/booleano, metadado ausente, fabricante sem
  registro, LOD quebrado, hash divergente — na validação, na inserção
  (parâmetro fora da faixa recusa) e na nova versão.

Matriz dor→solução com fontes públicas em `MATRIZ-CATALOGOS.md`.

## Prova
- **309 comandos executando** (294 + 15 cat), zero botão falso: a tela
  só desenha comandos do registro da API; teste executa cada um.
- Testes locais **65/65** (57 herdados + 8 catálogo), incluindo busca
  sem acento/filtro/favorito/recente, quebrada sem clamp, versão/hash/
  conflito 409, SINAPI outra UF recusada e ausência nomeada, fabricante
  sem autorização recusado, quarentena CSV/IFC→promoção, exportar CSV/IFC.
- Screenshots 36–40 com gestos reais no navegador local (busca "tomada"
  + filtro Jupiter, detalhe com fonte/licença/data/LOD/hash/SINAPI/RT,
  inserir proxy + recentes, Ctrl+K "arvore" achando família, auditoria
  RT), viewport branca conferida visualmente, sem erro de página,
  sem overflow.
- Marketing interno atualizado (nota na campanha early adopters),
  nada publicado/gasto/contatado, Asaas desligado, push sem PR
  (economia de Actions até 01/01/2027) em branch nova.

## Limites restantes honestos
Catálogo de fabricante real segue **zero** (depende de autorização de
marca/CC0 com fonte — não inventado); geometria detalhada de render é
LOD declarado, não malha real por família; IFC é subconjunto declarado,
não certificação buildingSMART; favoritos/recentes/quarentena vivem na
sessão de ensaio (persistência de cliente é gate separado); as 173
famílias de `biblioteca-completa-25dez` ainda não foram fundidas neste
catálogo de tela (próxima fusão, sem duplicar); deploy desta tela no
staging, demo refeita, merges/CI, RT 0/21, SINAPI confirmado 0/147,
selo prefeitura NÃO APROVADO, produção TLS/domínio e cliente seguem abertos.

## % honesto
Aurion ~99,55% → **~99,59%**, falta **~0,41%**. O catálogo deixou de ser
lacuna de interface (achar, filtrar, confiar na origem, versionar,
importar sem poluir, preço sem emprestar UF); o restante é fabricante
real autorizado, fusão da biblioteca completa, produção/RT/cliente.
Frente aos concorrentes: metadado fonte/licença/data obrigatório,
quarentena de importação, família quebrada recusada sem clamp e preço
SINAPI que recusa outra UF são o diferencial demonstrável — sem prometer
o acervo de fabricante que Edificius/Promob/AltoQi já têm e o Aurion ainda não.
