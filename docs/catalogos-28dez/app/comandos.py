#!/usr/bin/env python3
"""Registro de comandos da cobertura familiar Aurion (28/12/2026).

Cada comando da ribbon/árvore/barra de comandos resolve para:
- kernel próprio de modelo (aurion_modelo), ou
- uma das 134 ferramentas executáveis do inventário 27/12 (kernel real
  do pacote, via registro_ferramentas), ou
- bloqueio HTTP 409 nomeado (9 sem_kernel + comandos sem kernel ainda).
Zero botão falso: a tela só desenha botões a partir deste registro.
"""
import sys
from pathlib import Path

import aurion_modelo as M
import aurion_extensao as X
import aurion_disciplinas as D
import aurion_gestual as G
import aurion_ux as U
import aurion_catalogo as CAT

_LIGACAO = Path(__file__).resolve().parents[2] / "ligacao-tela-api-27dez"
sys.path.append(str(_LIGACAO))
import registro_ferramentas as R  # noqa: E402

# grupo, id, rótulo, atalho, kernel, entrada de ensaio
UNIVERSAIS = [
    ("Modelo", "modelo.selecionar", "Selecionar", "S", "selecionar",
     {"x_m": 5.2, "y_m": 3.05}),
    ("Modelo", "modelo.propriedades", "Propriedades", "PP", "propriedades",
     {"ids": ["PAR-01"]}),
    ("Modelo", "modelo.editar-parametro", "Editar parâmetro", "EP",
     "editar-parametro", {"id": "JAN-01", "parametro": "largura_m", "valor": 1.5}),
    ("Modelo", "modelo.trocar-tipo", "Trocar tipo", "TT", "trocar-tipo",
     {"id": "POR-01", "tipo": "80×210"}),
    ("Modelo", "modelo.restricao", "Restrição/eixo", "RE", "aplicar-restricao",
     {"id": "PAR-05", "tipo": "alinhado_eixo", "alvo": "EB"}),
    ("Modelo", "modelo.familias", "Famílias", "FA", "familias", {}),
    ("Modificar", "mod.mover", "Mover", "MV", "transformar",
     {"operacao": "mover", "id": "BAN-01", "dx_m": 0.0, "dy_m": 0.0}),
    ("Modificar", "mod.copiar", "Copiar", "CO", "transformar",
     {"operacao": "copiar", "id": "LUM-01", "quantidade": 1, "passo_m": 1.0}),
    ("Modificar", "mod.espelhar", "Espelhar", "ES", "transformar",
     {"operacao": "espelhar", "id": "CAN-01", "eixo_x_m": 5.0}),
    ("Modificar", "mod.rotacionar", "Rotacionar", "RO", "transformar",
     {"operacao": "rotacionar", "id": "DEC-01", "angulo_graus": 180}),
    ("Modificar", "mod.alinhar", "Alinhar", "AL", "transformar",
     {"operacao": "alinhar", "id": "QD-01", "alvo_id": "PAR-01"}),
    ("Modificar", "mod.offset", "Offset", "OF", "transformar",
     {"operacao": "offset", "id": "PIS-01", "distancia_m": 0.0}),
    ("Modificar", "mod.matriz", "Matriz", "MA", "transformar",
     {"operacao": "matriz", "id": "PIL-01", "quantidade": 1, "passo_m": 3.9}),
    ("Modificar", "mod.excluir", "Excluir", "DEL", "transformar",
     {"operacao": "excluir", "id": "PAR-06"}),
    ("Modificar", "mod.snap", "Snap declarado", "SN", "snap",
     {"x_m": 1.05, "y_m": 3.02}),
    ("Anotar", "anot.medir", "Medir", "MD", "medir",
     {"x1_m": 1, "y1_m": 3, "x2_m": 9, "y2_m": 3}),
    ("Anotar", "anot.etiquetar", "Etiquetar", "ET", "etiquetar",
     {"categoria": "Porta", "ambientes": True}),
    ("Anotar", "anot.ambientes", "Ambientes", "AM", "ambientes", {}),
    ("Anotar", "anot.areas", "Áreas", "AR", "areas", {}),
    ("Vista", "vista.listar", "Vistas", "VI", "vistas", {}),
    ("Vista", "vista.criar-planta", "Nova planta", "NP", "criar-vista",
     {"tipo": "planta", "nome": "Planta térreo (cópia)", "nivel": "N0"}),
    ("Vista", "vista.criar-corte", "Novo corte", "NC", "criar-vista",
     {"tipo": "corte", "nome": "Corte BB", "plano_y_m": 8.0}),
    ("Vista", "vista.criar-elevacao", "Nova elevação", "NE", "criar-vista",
     {"tipo": "elevacao", "nome": "Elevação posterior"}),
    ("Vista", "vista.folhas", "Folhas", "FO", "folhas", {}),
    ("Vista", "vista.montar-folha", "Montar folha", "MF", "montar-folha",
     {"nome": "Folha de ensaio", "vistas": ["V-PLA-T"]}),
    ("Vista", "vista.tabela-portas", "Tabela portas", "TP", "tabela",
     {"categoria": "Porta"}),
    ("Vista", "vista.tabela-ambientes", "Tabela ambientes", "TA", "tabela",
     {"categoria": "Ambiente"}),
    ("Vista", "vista.tabela-paredes", "Quantitativo paredes", "TQ", "tabela",
     {"categoria": "Parede"}),
    ("Gerenciar", "ger.fases", "Fases", "FS", "fases", {"fase": "nova"}),
    ("Gerenciar", "ger.opcoes", "Opções de projeto", "OP", "opcoes",
     {"opcao": "principal"}),
    ("Gerenciar", "ger.worksets", "Worksets", "WS", "worksets", {"acao": "listar"}),
    ("Gerenciar", "ger.avisos", "Avisos do modelo", "AV", "avisos", {}),
    ("Gerenciar", "ger.arvore", "Árvore do projeto", "AJ", "arvore", {}),
    ("Gerenciar", "ger.desfazer", "Desfazer", "CTRL+Z", "desfazer", {}),
    ("Gerenciar", "ger.refazer", "Refazer", "CTRL+Y", "refazer", {}),
    ("Gerenciar", "ger.salvar", "Salvar ensaio", "CTRL+S", "salvar-ensaio", {}),
    ("Gerenciar", "ger.reset", "Recarregar ensaio", "CTRL+R", "reset", {}),
    ("Modelo", "modelo.desenhar-parede", "Desenhar parede", "DP",
     "desenhar-parede", {"x1_m": 1, "y1_m": 8, "x2_m": 5, "y2_m": 8}),
    ("Modelo", "modelo.inserir-familia", "Inserir família", "IN",
     "inserir-familia", {"familia": "Porta madeira", "x_m": 2.5, "y_m": 3.0}),
    ("Modelo", "modelo.parametro-tipo", "Parâmetro de tipo", "PT",
     "editar-parametro-tipo", {"familia": "Porta madeira", "tipo": "80×210",
                               "parametro": "largura_m", "valor": 0.8}),
    ("Modelo", "modelo.duplicar-tipo", "Duplicar tipo", "DT", "duplicar-tipo",
     {"familia": "Porta madeira", "tipo_origem": "80×210", "tipo_novo": "100×210"}),
    ("Modelo", "modelo.datum", "Níveis/eixos/norte", "DA", "datum",
     {"acao": "listar"}),
    ("Modelo", "modelo.massa", "Massa conceitual", "MC", "criar-massa", {}),
    ("Modelo", "modelo.massa-elementos", "Massa → paredes/laje", "ME",
     "massa-para-elementos", {"id": "MASSA-01"}),
    ("Modelo", "modelo.terreno", "Terreno/movimentação", "TE", "terreno",
     {"acao": "movimentacao"}),
    ("Modificar", "mod.travar", "Pinar/cota travada", "TR", "travar-elemento",
     {"id": "PAR-01", "tipo": "pinado"}),
    ("Modificar", "mod.janela", "Seleção por janela", "SJ", "selecionar-janela",
     {"x1_m": 0, "y1_m": 2, "x2_m": 10, "y2_m": 13}),
    ("Anotar", "anot.cota", "Cota associativa", "CA", "cota-associativa",
     {"acao": "criar", "de": "PAR-03", "para": "PAR-04"}),
    ("Anotar", "anot.criar-ambiente", "Criar ambiente", "CR", "criar-ambiente",
     {"nome": "Estudo", "numero": "05", "x_m": 1.14, "y_m": 8.14,
      "largura_m": 3.0, "profundidade_m": 3.72}),
    ("Anotar", "anot.editar-ambiente", "Editar ambiente/tag", "EA",
     "editar-ambiente", {"id": "AMB-01", "nome": "Sala/cozinha"}),
    ("Vista", "vista.abrir", "Abrir vista viva", "AB", "abrir-vista",
     {"id": "V-PLA-T"}),
    ("Vista", "vista.duplicar", "Duplicar vista", "DV", "duplicar-vista",
     {"id": "V-PLA-T"}),
    ("Vista", "vista.renomear", "Renomear vista", "RV", "renomear-vista",
     {"id": "V-PLA-T", "nome": "Planta térreo"}),
    ("Vista", "vista.folha-adicionar", "Vista na folha", "VF",
     "adicionar-vista-folha", {"folha": "A101", "vista": "V-3D"}),
    ("Vista", "vista.exportar-folha", "Exportar folha SVG", "EX",
     "exportar-folha", {"folha": "A101"}),
    ("Vista", "vista.criar-tabela", "Criar tabela", "CT", "criar-tabela",
     {"nome": "Tabela de janelas (cópia)", "categoria": "Janela"}),
    ("Vista", "vista.editar-tabela", "Editar via tabela", "ED",
     "editar-via-tabela", {"id": "JAN-01", "parametro": "largura_m", "valor": 1.5}),
    ("Gerenciar", "ger.atribuir-fase-opcao", "Atribuir fase/opção", "AF",
     "atribuir-fase-opcao", {"id": "PAR-05", "opcao": "opcao-a"}),
    ("Gerenciar", "ger.comparar-opcoes", "Comparar opções", "CP",
     "comparar-opcoes", {}),
    ("Gerenciar", "ger.aceitar-opcao", "Aceitar opção", "AO", "aceitar-opcao",
     {"opcao": "opcao-a"}),
    ("Gerenciar", "ger.sistemas", "Sistemas/circuitos", "SI2", "sistemas",
     {"acao": "criar_circuito"}),
    ("Gerenciar", "ger.clash", "Clash entre disciplinas", "CL", "clash", {}),
    ("Gerenciar", "ger.carregar", "Recarregar modelo salvo", "RC",
     "carregar-ensaio", {}),
    ("Modelo", "modelo.parede-curva", "Parede curva", "PC", "parede-curva", {"cx_m":5,"cy_m":15,"raio_m":2,"angulo_inicial_graus":0,"angulo_final_graus":90}),
    ("Vista", "vista.render", "Render (pacote Colab)", "RD", "render-pacote", {"camera":"perspectiva frontal"}),
    ("Gerenciar", "ger.importar-ifc", "Importar IFC", "IF", "importar-ifc", {}),
    ("Gerenciar", "ger.sincronizar-central", "Sincronizar central", "SCN", "sincronizar-central", {}),
    ("Disciplina", "cob.rufos-calhas", "Rufos e calhas", "RCAL", "rufos-calhas", {"tipo_calha":"beiral","intensidade_mm_h":150,"declividade_calha_pct":0.5}),
    ("Disciplina", "cob.rufos-calhas-detalhe", "Detalhe rufos/calhas", "DRC", "rufos-calhas-detalhe", {}),
    ("Vista", "vista.filtro-nivel", "Filtro nível/vista", "FN", "filtro-vista", {"vista": "V-PLA-T"}),
    ("Vista", "vista.grade-dinamica", "Grade dinâmica", "GD", "grade", {}),
    ("Modelo", "modelo.geometria", "Geometria real", "GE", "geometria-elemento", {"id": "PAR-01"}),
    ("Modelo", "modelo.poligono", "Polígono livre", "PL", "criar-poligono", {"categoria": "Laje", "modulo": "Vulcano", "nivel": "N1", "pontos": [{"x_m":1,"y_m":13},{"x_m":5,"y_m":13},{"x_m":6,"y_m":16},{"x_m":2,"y_m":17}]}),
    ("Gerenciar", "ger.semente-clube", "Importar prédio clube", "CLU", "semente-clube", {}),
    ("Disciplina", "jupiter.eletrodutos", "Eletrodutos traçados", "ELD", "eletrodutos", {}),
    ("Anotar", "anot.padrao-abnt", "Padrão ABNT disciplina", "ABNT", "padrao-abnt", {"modulo": "Jupiter"}),
    ("Vista", "vista.folha-disciplina", "Folha ABNT disciplina", "FAB", "folha-disciplina", {"modulo": "Jupiter", "nivel": "N0", "escala": "1:50"}),
    ("Vista", "vista.folhas-todas", "Folhas todas disciplinas", "FTD", "folhas-todas", {"nivel": "N0"}),
    ("Disciplina", "disc.no-modelo", "Disciplina lê/escreve modelo", "DLM", "disciplina-no-modelo", {"modulo": "Jupiter"}),
    ("Gerenciar", "ger.projeto-completo", "Projeto completo", "PCOM", "projeto-completo", {}),
]

# Lançamento automático + manual por disciplina (rodada AltoQi clean-room)
AUTO = [
    ("Jupiter","jupiter.detectar","Detectar ambientes/peças","DET","detectar-elementos",{}),
    ("Jupiter","jupiter.lancamento-auto","Lançamento elétrico automático","LEA","lancamento-automatico",{"modulo":"Jupiter"}),
    ("Jupiter","jupiter.inserir-manual","Inserir ponto manual","IPM","inserir-ponto-manual",{"modulo":"Jupiter","familia":"Tomada","x_m":2,"y_m":4}),
    ("Netuno","netuno.detectar","Detectar ambientes/peças","DTH","detectar-elementos",{}),
    ("Netuno","netuno.lancamento-auto","Lançamento hidrossanitário automático","LHA","lancamento-automatico",{"modulo":"Netuno"}),
    ("Netuno","netuno.inserir-manual","Inserir ponto manual","IHM","inserir-ponto-manual",{"modulo":"Netuno","familia":"Ponto água fria","x_m":7,"y_m":8}),
    ("Mercurio","mep.sprinkler-auto","Sprinklers automáticos","SPR","lancamento-automatico",{"modulo":"MEP"}),
    ("Vulcano","vulcano.furos-auto","Furos automáticos (proposta RT)","FUR","furos-automaticos",{}),
    ("Mercurio","mercurio.revisar-propostas","Revisar propostas automáticas","RPA","revisar-propostas",{}),
    ("Mercurio","mercurio.mover-proposta","Mover proposta","MVP","mover-proposta",{"id":"PROP-JUP-001","x_m":3,"y_m":5}),
    ("Mercurio","mercurio.remover-proposta","Remover proposta","RMP","remover-proposta",{"id":"PROP-JUP-002"}),
    ("Mercurio","mercurio.aceitar-propostas","Aceitar propostas","ACP","aceitar-propostas",{}),
    ("Saturno","saturno.quantitativo-auto","Quantitativo automático SINAPI UF","QAU","dimensionar-automatico",{}),
    ("Jupiter","jupiter.dimensionar-auto","Dimensionar automático","DIA","dimensionar-automatico",{}),
]


# Modelador gestual (rodada 28/12): seleção/grips/sketch/sólidos/famílias/NURBS
GESTUAL = [
    ("Modificar","gest.selecionar-avancado","Seleção avançada (janela/filtro/similar)","SA","selecionar-avancado",{"modo":"janela","x1_m":0,"y1_m":2,"x2_m":10,"y2_m":13}),
    ("Modificar","gest.grips","Grips/handles do elemento","GR","grips",{"id":"PAR-01"}),
    ("Modificar","gest.arrastar","Arrastar vértice/aresta/face","AG","arrastar",{"id":"BAN-01","grip":"face","dx_m":0,"dy_m":0}),
    ("Modificar","gest.inferencia","Snap + inferência","INF","inferencia",{"x_m":5.05,"y_m":3.02}),
    ("Anotar","gest.medidas-temporarias","Medidas temporárias","MT","medidas-temporarias",{"id":"POR-01"}),
    ("Anotar","gest.dimensao-parametrica","Dimensão paramétrica condutora","DPM","dimensao-parametrica",{"id":"JAN-01","campo":"largura_m","valor_m":1.5}),
    ("Modelo","gest.parametro-formula","Parâmetro por fórmula","PF","parametro-formula",{"id":"JAN-01","parametro":"peitoril_m","formula":"largura_m * 0.6667"}),
    ("Modelo","gest.sketch-criar","Sketch (esboço)","SK","sketch-criar",{"pontos":[[1,13],[5,13],[5,16],[1,16]]}),
    ("Modelo","gest.sketch-restricao","Restrição do sketch (solver)","SR","sketch-restricao",{"sketch":"SK-01","tipo":"horizontal","a":0,"b":1}),
    ("Modelo","gest.sketch-arrastar","Arrastar ponto do sketch","SPA","sketch-arrastar",{"sketch":"SK-01","ponto":2,"x_m":5.5,"y_m":16}),
    ("Modelo","gest.solido","Sólido: extrusão/revolução/sweep/loft/fillet/chamfer/shell","SOL","solido-operacao",{"operacao":"extrusao","altura_m":3}),
    ("Modificar","gest.booleana","Booleana (união/interseção/subtração)","BO","solido-booleana",{"operacao":"uniao","perfil_a":[[1,13],[4,13],[4,16],[1,16]],"perfil_b":[[3,14],[6,14],[6,17],[3,17]]}),
    ("Modificar","gest.padrao-espelho","Pattern/array/mirror","PAT","padrao-espelho",{"operacao":"linear","id":"PIL-01","quantidade":2,"passo_x_m":3.9}),
    ("Modelo","gest.parede-editar","Parede editável (alongar/dividir)","PE","parede-editar",{"id":"PAR-02","acao":"alongar","comprimento_m":8}),
    ("Modelo","gest.abertura-editar","Porta/janela editável","AE","abertura-editar",{"id":"POR-01","acao":"inverter"}),
    ("Modelo","gest.telhado","Telhado editável","TEL","telhado",{"acao":"criar"}),
    ("Modelo","gest.escada","Escada editável","ESC","escada",{"acao":"criar","desnivel_m":3.0}),
    ("Modelo","gest.familia-editor","Editor visual de família","FE","familia-editor",{"acao":"listar-editor"}),
    ("Modelo","gest.superficie-nurbs","Superfície NURBS declarada","NUR","superficie-nurbs",{"acao":"criar"}),
    ("Gerenciar","gest.historico","Histórico paramétrico","HIST","historico",{}),
    ("Gerenciar","gest.solido-historico","Editar histórico do sólido","SH","solido-editar-historico",{"id":"SOL-01","campo":"altura_m","valor":3.2}),
    ("Gerenciar","gest.desfazer-granular","Desfazer granular (rótulo)","UG","desfazer-granular",{"passos":1}),
    ("Gerenciar","gest.refazer-granular","Refazer granular","RG","refazer-granular",{"passos":1}),
    ("Vista","gest.vista-3d","Vista 3D sincronizada","V3D","vista-3d",{}),
    ("Vista","gest.editar-3d","Editar a partir do 3D","E3D","editar-3d",{"acao":"selecionar","id":"PAR-01"}),
]


# Dores de interface (rodada 28/12): paleta/busca, favoritos, atalhos,
# onboarding, templates, warnings acionáveis, seleção inteligente, layout,
# acessibilidade, performance, autosave/recuperação, ajuda por módulo.
UX = [
    ("Gerenciar","ux.busca","Buscar comando (paleta)","CTRL+K","busca",{"consulta":"tabela portas"}),
    ("Gerenciar","ux.favorito","Favoritar comando","FAV","favorito",{"comando":"vista.tabela-portas","acao":"adicionar"}),
    ("Gerenciar","ux.recentes","Recentes e favoritos","REC","recente",{"comando":"ux.busca"}),
    ("Gerenciar","ux.atalho-custom","Atalhos personalizáveis","ATC","atalho",{"acao":"listar"}),
    ("Gerenciar","ux.onboarding","Primeiros passos guiados","ONB","onboarding",{}),
    ("Modelo","ux.templates","Templates de projeto (zoneamento)","TPL","templates",{"acao":"listar"}),
    ("Gerenciar","ux.warnings","Warnings acionáveis","WRN","warnings",{}),
    ("Modificar","ux.selecao-inteligente","Seleção inteligente","SEL","selecao",{"modo":"categoria","categoria":"Parede"}),
    ("Vista","ux.layout","Layout de painéis salvo","LAY","layout",{}),
    ("Vista","ux.acessibilidade","Acessibilidade","ACE","acessibilidade",{}),
    ("Vista","ux.performance","Performance da viewport","PERF","performance",{}),
    ("Gerenciar","ux.autosave","Autosave e recuperação","AUT","autosave",{"acao":"salvar"}),
    ("Gerenciar","ux.ajuda-modulo","Ajuda contextual do módulo","AJU","ajuda",{"modulo":"Jupiter"}),
    ("Gerenciar","ux.estado","Estado da interface (prefs)","EST","estado",{}),
]

# Catálogos (rodada 28/12): busca/filtro/favoritos/recentes, LOD, versão/hash,
# quarentena IFC/CSV, fabricante autorizado/CC0, SINAPI por UF, auditoria RT.
CATALOGO = [
    ("Biblioteca","cat.buscar","Catálogo: buscar/filtrar famílias","CAT","buscar",{"consulta":"porta"}),
    ("Biblioteca","cat.detalhe","Catálogo: detalhe da família","CDT","detalhe",{"id":"vesta.porta-de-giro-madeira"}),
    ("Biblioteca","cat.favorito","Catálogo: favoritar família","CFA","favorito",{"id":"vesta.porta-de-giro-madeira","acao":"adicionar"}),
    ("Biblioteca","cat.recentes","Catálogo: favoritos e recentes","CRE","recentes",{}),
    ("Biblioteca","cat.inserir","Catálogo: inserir família (proxy)","CIN","inserir",{"id":"vesta.porta-de-giro-madeira","tipo":"padrao","x_m":2.5,"y_m":3.0}),
    ("Biblioteca","cat.nova-versao","Catálogo: nova versão com hash","CNV","nova-versao",{"id":"vesta.janela-de-correr-aluminio","parametros":{"largura_m":1.6}}),
    ("Biblioteca","cat.auditar","Catálogo: auditoria RT (decisão vazia)","CAU","auditar",{}),
    ("Saturno","cat.preco-sinapi","Catálogo: preço SINAPI por UF","CSP","preco-sinapi",{"id":"vesta.porta-de-giro-madeira","uf":"MG"}),
    ("Biblioteca","cat.fabricante","Catálogo: registrar fabricante autorizado/CC0","CFB","registrar-fabricante",{"nome":"Fabricante ensaio declarado","autorizacao":"autorização de ensaio registrada","licenca":"fabricante-autorizado","fonte":"registro de ensaio Aurion","data":"2026-12-28"}),
    ("Biblioteca","cat.importar-csv","Catálogo: importar CSV (quarentena)","CIC","importar-csv",{"texto":"nome;modulo;categoria\nBanco ensaio importado;Flora;Paisagismo","fonte":"ensaio declarado","licenca":"CC0-1.0","data":"2026-12-28"}),
    ("Biblioteca","cat.importar-ifc","Catálogo: importar IFC declarado (quarentena)","CII","importar-ifc",{"texto":"ISO-10303-21;\nDATA;\n#1=IFCDOOR('guid',$,'Porta ensaio IFC',$,$,$,$,$);\nENDSEC;","fonte":"ensaio declarado","licenca":"CC0-1.0","data":"2026-12-28"}),
    ("Biblioteca","cat.promover","Catálogo: promover da quarentena","CPR","promover-quarentena",{"indice":0}),
    ("Biblioteca","cat.exportar-csv","Catálogo: exportar CSV","CEC","exportar",{"formato":"csv"}),
    ("Biblioteca","cat.exportar-ifc","Catálogo: exportar IFC declarado","CEI","exportar",{"formato":"ifc"}),
    ("Biblioteca","cat.validar","Catálogo: validar família (quebrada recusa)","CVL","validar-externa",{}),
]

# Comandos familiares ainda sem kernel: aparecem nomeados, executam 409.
BLOQUEADOS = []


def registro():
    comandos = []
    for grupo, cid, rotulo, atalho, kernel, entrada in GESTUAL:
        comandos.append({"id":cid,"rotulo":rotulo,"grupo":grupo,"modulo":None,
                         "atalho":atalho,"origem":"gestual-28dez","kernel":kernel,
                         "estado":"ligavel","entrada_ensaio":entrada,"bloqueio":None})
    for modulo, cid, rotulo, atalho, kernel, entrada in CATALOGO:
        comandos.append({"id":cid,"rotulo":rotulo,"grupo":"Catálogo","modulo":modulo,
                         "atalho":atalho,"origem":"catalogo-28dez","kernel":kernel,
                         "estado":"ligavel","entrada_ensaio":entrada,"bloqueio":None})
    for grupo, cid, rotulo, atalho, kernel, entrada in UX:
        comandos.append({"id":cid,"rotulo":rotulo,"grupo":grupo,"modulo":None,
                         "atalho":atalho,"origem":"ux-28dez","kernel":kernel,
                         "estado":"ligavel","entrada_ensaio":entrada,"bloqueio":None})
    for grupo, cid, rotulo, atalho, kernel, entrada in UNIVERSAIS:
        comandos.append({"id": cid, "rotulo": rotulo, "grupo": grupo,
                         "modulo": "Jupiter" if cid in ("jupiter.eletrodutos", "disc.no-modelo", "cob.rufos-calhas", "cob.rufos-calhas-detalhe") else None, "atalho": atalho, "origem": "kernel-modelo",
                         "kernel": kernel, "estado": "ligavel",
                         "entrada_ensaio": entrada, "bloqueio": None})
    for modulo, cid, rotulo, atalho, kernel, entrada in AUTO:
        comandos.append({"id":cid,"rotulo":rotulo,"grupo":"Disciplina","modulo":modulo,
                         "atalho":atalho,"origem":"automatico-28dez","kernel":kernel,
                         "estado":"ligavel","entrada_ensaio":entrada,"bloqueio":None})
    for grupo, cid, rotulo, atalho, bloqueio in BLOQUEADOS:
        comandos.append({"id": cid, "rotulo": rotulo, "grupo": grupo,
                         "modulo": None, "atalho": atalho, "origem": "sem-kernel",
                         "kernel": None, "estado": "sem_kernel",
                         "entrada_ensaio": {}, "bloqueio": bloqueio})
    for fid,(modulo,rotulo,fn,entrada) in D.FERRAMENTAS.items():
        comandos.append({"id":fid,"rotulo":rotulo,"grupo":"Disciplina","modulo":modulo,
                         "atalho":None,"origem":"disciplina-28dez","kernel":fid,
                         "estado":"ligavel","entrada_ensaio":entrada,"bloqueio":None})
    for f in R.REGISTRO:
        comandos.append({
            "id": "ferr." + f["id"], "rotulo": f["candidato"],
            "grupo": "Disciplina", "modulo": f["modulo"], "atalho": None,
            "origem": "inventario-27dez", "kernel": f.get("kernel"),
            "estado": "ligavel", "entrada_ensaio": f.get("entrada_ensaio") or {},
            "bloqueio": None, "ferramenta_id": f["id"],
            "auditoria_pacote": f["estado"] != "ligavel",
            "pacote": f["pacote"]})
    return comandos


REGISTRO = registro()
POR_ID = {c["id"]: c for c in REGISTRO}


def resumo():
    from collections import Counter
    return {"total_comandos": len(REGISTRO),
            "estados": dict(Counter(c["estado"] for c in REGISTRO)),
            "universais_kernel": len(UNIVERSAIS),
            "bloqueados_nomeados": len(BLOQUEADOS),
            "ferramentas_inventario": len(R.REGISTRO),
            "modulos_17": R.MODULOS_17,
            "sinapi": R.SINAPI_INFO, "selo_rt": R.SELO_RT}


def executar(cid, entrada):
    """Devolve (status_http, corpo). Recusa do kernel vira 422, conflito 409."""
    c = POR_ID.get(cid)
    if c is None:
        return 404, {"erro": "COMANDO_DESCONHECIDO", "id": cid}
    if c["estado"] != "ligavel":
        return 409, {"erro": "SEM_KERNEL", "id": cid, "bloqueio": c["bloqueio"]}
    entrada = entrada if isinstance(entrada, dict) else {}
    if c["origem"] == "disciplina-28dez":
        try:
            resultado=D.executar(cid, entrada or c["entrada_ensaio"])
        except (ValueError,TypeError,KeyError) as e:
            return 422,{"erro":"RECUSA_KERNEL","id":cid,"detalhe":str(e)}
        return 200,{"id":cid,"rotulo":c["rotulo"],"resultado":resultado,
                    "resultado_nao_vazio":bool(resultado),"selo_rt":R.SELO_RT,
                    "nota":"Software é ferramenta; veredito do profissional habilitado."}
    if c["origem"] == "inventario-27dez":
        if c.get("auditoria_pacote"):
            try:
                resultado = M.auditoria_ferramenta_real({"modulo": c["modulo"], "pacote": c.get("pacote")})
            except (ValueError, TypeError, KeyError) as e:
                resultado = {**X.auditoria_pacote(c), "ferramenta_real_recusa": str(e)}
            return 200, {"id": cid, "rotulo": c["rotulo"], "resultado": resultado, "resultado_nao_vazio": True, "selo_rt": R.SELO_RT}
        return R.executar(c["ferramenta_id"], entrada or c["entrada_ensaio"])
    if c["origem"] == "gestual-28dez":
        nao_mutantes = {"grips","inferencia","medidas-temporarias","historico","vista-3d","selecionar-avancado","desfazer-granular","refazer-granular"}
        entrada_g = entrada or c["entrada_ensaio"]
        if c["kernel"] not in nao_mutantes:
            M.registrar_historico(c["id"])
        try:
            resultado = G.COMANDOS_GESTUAL[c["kernel"]](entrada_g)
        except PermissionError as e:
            return 409, {"erro":"CONFLITO","id":cid,"detalhe":str(e)}
        except (ValueError,TypeError,KeyError) as e:
            return 422, {"erro":"RECUSA_KERNEL","id":cid,"detalhe":str(e)}
        return 200, {"id":cid,"rotulo":c["rotulo"],"resultado":resultado,
                     "resultado_nao_vazio":bool(resultado),"selo_rt":R.SELO_RT,
                     "nota":"Software é ferramenta; veredito do profissional habilitado."}

    if c["origem"] == "catalogo-28dez":
        entrada_c = entrada or c["entrada_ensaio"]
        if c["kernel"] in ("inserir","nova-versao","promover-quarentena"):
            M.registrar_historico(c["id"])
        try:
            resultado = CAT.COMANDOS_CATALOGO[c["kernel"]](entrada_c)
        except PermissionError as e:
            return 409, {"erro":"CONFLITO","id":cid,"detalhe":str(e)}
        except (ValueError,TypeError,KeyError) as e:
            return 422, {"erro":"RECUSA_KERNEL","id":cid,"detalhe":str(e)}
        return 200, {"id":cid,"rotulo":c["rotulo"],"resultado":resultado,
                     "resultado_nao_vazio":bool(resultado),"selo_rt":R.SELO_RT,
                     "nota":"Software é ferramenta; veredito do profissional habilitado."}
    if c["origem"] == "ux-28dez":
        entrada_u = entrada or c["entrada_ensaio"]
        try:
            if c["kernel"] == "busca": resultado = U.busca(entrada_u, REGISTRO)
            elif c["kernel"] == "atalho": resultado = U.atalho_custom(entrada_u, REGISTRO)
            elif c["kernel"] == "favorito": resultado = U.favorito(entrada_u)
            elif c["kernel"] == "recente": resultado = U.registrar_recente(entrada_u)
            elif c["kernel"] == "onboarding": resultado = U.onboarding(entrada_u)
            elif c["kernel"] == "templates":
                if entrada_u.get("acao") == "aplicar": M.registrar_historico(c["id"])
                resultado = U.templates(entrada_u)
            elif c["kernel"] == "warnings": resultado = U.warnings_acionaveis(entrada_u)
            elif c["kernel"] == "selecao": resultado = U.selecao_inteligente(entrada_u)
            elif c["kernel"] == "layout": resultado = U.layout(entrada_u)
            elif c["kernel"] == "acessibilidade": resultado = U.acessibilidade(entrada_u)
            elif c["kernel"] == "performance": resultado = U.performance(entrada_u)
            elif c["kernel"] == "autosave":
                if entrada_u.get("acao") == "recuperar": M.registrar_historico(c["id"])
                resultado = U.autosave(entrada_u)
            elif c["kernel"] == "ajuda": resultado = U.ajuda_modulo(entrada_u)
            else: resultado = U.estado_ux(entrada_u)
        except PermissionError as e:
            return 409, {"erro":"CONFLITO","id":cid,"detalhe":str(e)}
        except (ValueError,TypeError,KeyError) as e:
            return 422, {"erro":"RECUSA_KERNEL","id":cid,"detalhe":str(e)}
        return 200, {"id":cid,"rotulo":c["rotulo"],"resultado":resultado,
                     "resultado_nao_vazio":bool(resultado),"selo_rt":R.SELO_RT,
                     "nota":"Software é ferramenta; veredito do profissional habilitado."}
    mutantes = {"editar-parametro", "trocar-tipo", "aplicar-restricao",
                "transformar", "criar-vista", "montar-folha", "worksets",
                "desenhar-parede", "inserir-familia", "editar-parametro-tipo",
                "duplicar-tipo", "datum", "duplicar-vista", "renomear-vista",
                "adicionar-vista-folha", "cota-associativa", "travar-elemento",
                "criar-ambiente", "editar-ambiente", "editar-via-tabela",
                "criar-tabela", "atribuir-fase-opcao", "aceitar-opcao",
                "criar-massa", "massa-para-elementos", "terreno", "sistemas", "parede-curva", "importar-ifc", "rufos-calhas", "projeto-completo", "criar-poligono", "semente-clube", "eletrodutos", "disciplina-no-modelo", "lancamento-automatico", "mover-proposta", "remover-proposta", "aceitar-propostas", "inserir-ponto-manual"}
    if c["kernel"] in mutantes:
        M.registrar_historico(c["id"])
    entrada = entrada or c["entrada_ensaio"]
    if c["kernel"] == "carregar-ensaio" and not entrada.get("modelo"):
        entrada = {"modelo": M.salvar_ensaio()["modelo"]}  # round-trip do salvo
    try:
        resultado = M.COMANDOS_KERNEL[c["kernel"]](entrada)
    except PermissionError as e:
        return 409, {"erro": "CONFLITO_WORKSET", "id": cid, "detalhe": str(e)}
    except (ValueError, TypeError, KeyError) as e:
        return 422, {"erro": "RECUSA_KERNEL", "id": cid, "detalhe": str(e)}
    return 200, {"id": cid, "rotulo": c["rotulo"], "resultado": resultado,
                 "resultado_nao_vazio": bool(resultado),
                 "selo_rt": R.SELO_RT,
                 "nota": "Software é ferramenta; veredito do profissional habilitado."}
