# Pacote de leis municipais Aurion — 27/12/2026

Ordem do dono 27/12 19:51: usuário carrega os documentos da lei municipal
da cidade dele e o programa trabalha dentro das premissas de zoneamento.
**Aurion ~98,39% → ~98,40%** (falta ~1,60%, percentual interno, fora de
legenda), +0,01 honesto. Atrás da interface congelada, nenhum arquivo de
UI tocado. Nada publicado/contatado/gasto, Asaas por último, zero cliente,
RT selo vazio, prefeitura NÃO APROVADO. Coordenado com item 7
Vesta/planejamento sem colisão (arquivos próprios).

## Desenho implementado (`aurion_leis_municipais.py`)

1. **Intake**: documento da lei (texto por página, PDF já extraído) com
   município/UF, título, fonte oficial declarada, data de publicação,
   data de carga e SHA-256 obrigatórios — ausência vai para quarentena
   nomeada e recusa a extração, sem clamp.
2. **Extração assistida**: regras estruturadas — lote mínimo, frente
   mínima, TO, CA, recuos frontal/lateral/fundos, vagas, permeável,
   altura máxima, usos permitidos — cada uma **RASCUNHO** com citação
   documento/artigo/página/trecho/hash. Extração não vale sozinha.
3. **Confirmação**: usuário/RT confirma regra a regra (quem+data+hash de
   trilha); revogação volta a ausência declarada. Regra de outro
   município/UF é recusada no perfil.
4. **Perfil de jurisdição versionado** por município/UF: versão sobe a
   cada confirmação/revogação, trilha registrada, resumo com confirmadas,
   rascunhos, conflitos e ausentes.
5. **Conflito nomeado**: mesmo campo com valores diferentes em documentos
   distintos gera conflito com citações; o programa não escolhe sozinho,
   usuário/RT confirma uma.
6. **Consumo**: `aplicar(perfil, projeto)` é a porta de Topos/Vesta —
   cada check carrega limite, citação e confirmação; regra ausente ou
   não confirmada = ausência declarada sem veredito naquele item.
   `citacao_para_prancha(perfil)` alimenta selo/memorial da documentação.

## Prova (documento fictício declarado + Lavras)

Lei fictícia de ensaio "Vale Exemplo/MG" declarada como fictícia:
11 regras extraídas como rascunho → antes da confirmação veredito
PARCIAL sem veredito item a item → após confirmação do usuário de
ensaio, projeto 12×25 kitnets **ATENDE nos 11 checks** com citação.
Lavras perfil existente LC 156/2008 Anexo III (LC 377/2018): kitnets
10×20 **NAO_ATENDE** lote mínimo 300 m²; unifamiliar 10×20 atende
200 m²/10 m; TO/CA/recuos/vagas/permeável/altura de Lavras seguem
ausência declarada até documento carregado e confirmado.
**12/12 testes OK** (`evidencia-testes.txt`,
`exemplos/prova-leis-municipais.json`).

## Marketing

Incluído no pacote early adopter Aurion, preço vigente mantido
(Profissional R$ 1.490 + R$ 1.490 + R$ 299/mês), nenhum valor novo:
"carregue a lei da sua cidade, confirme as regras, projete dentro do
zoneamento com citação". Ver
`campanha-early-adopters-27dez-v2/ATUALIZACAO-27DEZ-LEIS-MUNICIPAIS.md`.
Texto comercial só com aprovação peça a peça.

## Pendentes nomeadas

Tela de carga/revisão de lei ao descongelar interface; extração de PDF
binário/OCR no intake (hoje texto por página); tabelas por zona dentro
do mesmo município (hoje uso + geral); leis estaduais/federais correlatas
(incêndio, acessibilidade) como documentos próprios; merge/CI/PR #2 do
dono; gateway/produção/cliente. Veredito final sempre RT/prefeitura.
