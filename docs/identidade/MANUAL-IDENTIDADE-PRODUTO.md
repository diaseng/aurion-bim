# Aurion BIM — manual de identidade do produto (vigente)

**Estado: identidade vigente do produto, aprovada pelo dono em
26/12/2026** (proposta completa da rodada 22 aprovada: paleta
grafite/aço, acentos por disciplina, 20 logos de módulo e Minerva
de coração aceso âmbar nos 3 estados). Este manual substitui, como
referência vigente, o manual da rodada 14, que declarava cores da
Cartografia do Passo. Aprovação da identidade não é aprovação de
push: nada foi enviado ao repositório nesta rodada
(`diaseng/aurion-bim`, PR#1 segue draft aguardando o primeiro check
run; CI não afirmado). A entrada no GitHub, nos caminhos indicados
no fim, segue aguardando aprovação expressa do push pelo dono.

## Por que revisar

O manual da rodada 14 (`rodada14-25dez/identidade/
MANUAL-IDENTIDADE-MODULOS.md`) declara que as cores dos módulos
vieram da Cartografia do Passo (verde profundo `#14532d`, amarelo
quente `#d97706`, fundo osso `#f4f1e8`, preto asfalto `#17211a`,
roxo `#6d28d9`). Em 25/12/2026 o dono corrigiu: essa é a identidade
pessoal do conteúdo/Instagram, não a do software. A rodada 21
refez a viewport em grafite/aço e registrou a proposta curta; a rodada 22 entregou a proposta completa e o dono a aprovou em 26/12/2026: paleta, tipografia, logos dos
20 módulos recoloridos e avatar da Minerva nos 3 estados, com
gerador reproduzível e manifesto com hash
(`identidade/MANIFESTO.md`).

O que se mantém da rodada 14: os gestos/metáforas dos módulos,
grade 64 × 64, traço 4 com ponta e junção redondas, arquivo
vetorial abaixo de 1 KB sem imagem embutida/degradê/sombra, nomes
de arquivo iguais aos caminhos que o produto já usa, e a regra de
módulo sem função confirmada não ganhar desenho (Diana e Janus
seguem sem logo). O que saiu: só a paleta pessoal.

## Paleta vigente (ferramenta CAD/BIM profissional)

Neutros de trabalho — a tela é do projeto, não da marca:

| Token | Hex | Uso |
|---|---|---|
| grafite-barra | `#2b3138` | barra de título |
| grafite-texto | `#23282e` | texto principal, tinta dos logos |
| painel | `#f7f8f9` | painéis laterais e comandos |
| fundo-trabalho | `#eceef1` | fundo atrás da viewport |
| quadro | `#fbfcfd` | folha da planta/modelo |
| borda | `#ccd2d9` | bordas e divisores |
| texto-secundario | `#5b6572` | rótulos e metadados |
| tinta-clara | `#eef1f5` | texto/tinta sobre grafite |

Acentos funcionais, um por família de disciplina — cor significa
função, nunca enfeite:

| Token | Hex | Uso |
|---|---|---|
| azul-aco | `#1f5fa6` | seleção, foco, ativo; arquitetura/plataforma |
| azul-aco-fundo | `#dbe7f3` | fundo de seleção/aba ativa |
| petroleo | `#2e6f73` | instalações de água e clima (Netuno, Naiade) |
| verde-tecnico | `#3f7a5e` | terreno/flora como dado (Flora, Topos, Lares, Normas) |
| ambar | `#b45309` | energia e coração aceso (Vesta, Vulcano, Jupiter, MEP, Apolo, Minerva) |
| violeta-acinzentado | `#5b5ea6` | orçamento e intercâmbio (Saturno, Mercurio) |
| aviso-fundo / aviso-texto | `#fdf3e3` / `#9a5b13` | só onde há decisão pendente do RT |
| rejeita | `#a63a2e` | estado rejeitado da Minerva, contido |

Verde em desenho técnico só como dado do terreno quando o dado
pedir. Nenhuma cor da Cartografia do Passo entra: guarda em teste
reprova `#17211a`, `#14532d`, `#d97706`, `#f4f1e8` e `#6d28d9`
nos logos, no avatar e na viewport.

Contraste medido (WCAG, razão calculada nesta rodada): texto
principal sobre painel 13,96:1; texto secundário sobre painel
5,56:1; azul-aço sobre branco 6,47:1; tinta clara sobre
grafite-barra 11,59:1; aviso 4,92:1; verde-técnico sobre branco
5,05:1; âmbar sobre branco 5,02:1; violeta sobre branco 5,84:1;
petróleo sobre branco 5,77:1. Todos acima de 4,5:1 para texto.

## Tipografia vigente

Fonte de sistema da máquina de quem usa — `"Segoe UI", Inter,
Roboto, "Helvetica Neue", Arial, sans-serif` — sem fonte de post,
sem download, sem licença nova. Escala de trabalho: 13 px corpo,
11 px títulos de painel em caixa alta com espaçamento, 12–12,5 px
rótulos de desenho, 15 px título da ficha selecionada. Números de
cota e propriedade alinhados à esquerda na ficha; unidade sempre
visível (m, m², mm). Texto da tela em português direto, só o que
ajuda a decidir ou agir: rodada, fila, teste, agente e diagnóstico
ficam fora da tela de projeto (guarda em teste).

## Estrutura de tela (referência de uso, sem cópia visual)

Barra de título grafite com marca, projeto, selo de anteprojeto e
ações; abas de disciplina com o logo do módulo ao lado do nome;
faixa de ferramentas; navegador do projeto à esquerda (vistas,
níveis, terreno, famílias); viewport de projeto no centro com aba
da vista, planta/modelo inteiro sem corte, seleção com alças;
propriedades do elemento selecionado à direita; Minerva contida
(34 px) no rodapé do painel de propriedades; barra de estado com
selo anteprojeto/ART-RRT, escala, unidade e atribuição
OpenStreetMap (ODbL) quando houver mapa. Onde o profissional
espera árvore, propriedades, comandos e viewport — familiaridade
de uso, nenhum desenho copiado de concorrente.

## Logos dos módulos (20, recoloridos e aprovados)

Um gesto por módulo, vindo da metáfora do nome, tinta grafite
`#23282e` + um acento funcional. Arquivos em `identidade/logos/`,
todos abaixo de 1 KB, gerados por `identidade/gerar_identidade.py`
(reproduz byte a byte; hash de cada um no manifesto).

| Módulo | Função | Gesto | Acento |
|---|---|---|---|
| Vesta | arquitetura | casa com chama do lar | âmbar |
| Vulcano | estrutura | pórtico treliçado com chama | âmbar |
| Jupiter | elétrica | raio no círculo | âmbar |
| Netuno | hidráulica | tridente sobre onda | petróleo |
| MEP | incêndio e climatização | escudo com chama | âmbar |
| Flora | jardinagem | broto | verde-técnico |
| Naiade | piscinas e lagos | ondas | petróleo |
| Apolo | solar | sol | âmbar |
| Topos | terreno | curvas de nível e marco | verde-técnico |
| Stadium | esporte | campo oval | grafite |
| Saturno | quantidades e orçamento | planeta com anel | violeta |
| Minerva | inteligência do Aurion | robô de coração aceso | âmbar |
| Mercurio | intercâmbio de arquivos | órbita com seta | violeta |
| Lares | moradia | casa com coração | verde-técnico |
| Muros | fechamentos | alvenaria | grafite |
| Normas | conferência | folha com visto | verde-técnico |
| Plataforma (saas) | plataforma Aurion | nuvem | grafite |
| Trainer | treino | halteres | grafite |
| Otimização 3D | modelo leve | cubo | grafite |
| Renderização assistida | render | lente | grafite |

Uso: logo sempre ao lado do nome em tela de trabalho, nunca
sozinho; mínimo de leitura 20 px, abaixo disso só o nome; sobre
fundo escuro a tinta vira `#eef1f5` e o acento não inverte; não
esticar, girar, sombrear nem trocar o acento. Módulo novo entra
pelo mesmo caminho: função confirmada pelo dono, metáfora, um
gesto, grade 64, traço 4, um acento funcional, manifesto com hash
e aprovação antes do repositório.

## Minerva — avatar da IA do Aurion

Robô de coração aceso remetendo à função de assistente, com os
tufos da coruja da sabedoria. Contida na interface (34 px no
painel de propriedades, um aviso útil por vez); nada muda no
modelo sem aprovação de quem projeta. Três estados em
`identidade/minerva/`, recoloridos:

- **Aguardando** (`minerva-aguardando.svg`): olhos abertos,
  coração âmbar aceso. Apresentou a proposta; o modelo não muda.
- **Aprovou** (`minerva-aprova.svg`): olhos em arco, coração
  maior, sinal azul-aço — decisão registrada, sem verde pessoal.
- **Rejeitou** (`minerva-rejeita.svg`): olhos em cruz, coração
  cinza apagado, sinal vermelho contido. O modelo fica como estava.

## O que este registro não faz

Não mexe no repositório (sem push nesta rodada), não renomeia
módulo (Topos e Janus seguem nomes propostos aguardando
confirmação; Diana e Janus sem função confirmada seguem sem logo)
e não importa identidade de outro produto da casa. A identidade
pessoal de conteúdo/Instagram — Cartografia do Passo — continua
existindo onde ela vive, nos posts, separada desta: nenhuma cor
dela entra na interface, nos logos ou no avatar do Aurion.

## Registro da aprovação e pendências restantes

- Aprovado pelo dono em 26/12/2026: paleta grafite/aço e acentos
  por disciplina; 20 logos recoloridos e 3 estados da Minerva
  como substituição dos desenhos da rodada 14.
- Pendente, sem push nesta rodada: confirmar os caminhos no
  repositório (`frontend/public/branding/modules/<módulo>/
  <módulo>_icon.svg`, `frontend/public/branding/avatars/minerva/
  minerva_avatar.svg` no estado aguardando, e este manual em
  `docs/identidade/`, caminho exato a conferir com o repo) e
  aprovar o push; PR#1 segue draft aguardando o primeiro check.
- Pendente: confirmar nomes Topos e Janus (Janus sem função
  confirmada segue sem desenho).
