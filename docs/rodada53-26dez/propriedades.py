#!/usr/bin/env python3
"""Fichas de propriedades do elemento selecionado na viewport.

Rodada 21: selecionar um elemento na planta mostra as propriedades
dele vindas do mesmo caso/modelo federado, e editar a cota do nivel
de cobertura propaga para a parede ancorada (altura e area) sem
reeditar a parede e sem trocar a identidade da instancia.

Rodada 22: arvore, arbusto e banco vem das instancias geo da
biblioteca no lote (geo_familias.py, mesmo modelo federado, um
GUID por instancia): posicao, distancia a casa e copa calculados;
especie e fonte do mapa ausentes declarados quando nao ha fonte.

Campo sem fonte/RT sai declarado como ausente, nunca preenchido
por presuncao. Selo de anteprojeto em tudo: software e ferramenta,
veredito e do responsavel tecnico habilitado com ART/RRT.
"""
from __future__ import annotations

from caso import caso
from comum import SELO
from federado import ModeloFederado
import geo_familias

AUSENTE_RT = "campo do RT — ausente"
AUSENTE_FONTE = "sem fonte — ausente"


def _fmt(v, casas=2):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _ficha_geo(inst, titulo, tipo):
    """Ficha de instancia geo da biblioteca: posicao e distancias
    do modelo; especie/copa sem fonte ficam ausentes declaradas."""
    g = inst["geo"]
    copa = g["raio_copa_m"]
    campos = [
        ["Posição no lote",
         f"x {_fmt(g['x_m'], 1)} m · y {_fmt(g['y_m'], 1)} m"],
        ["Distância à casa", f"{_fmt(g['distancia_casa_m'])} m"],
    ]
    if inst["categoria"] != "flora":
        campos.append(["Material", AUSENTE_FONTE])
        return {"titulo": titulo, "tipo": tipo, "campos": campos,
                "aviso": "Material só entra com fonte do fabricante/RT.",
                "selo": SELO}
    campos.append(["Espécie", AUSENTE_FONTE])
    if isinstance(copa, (int, float)):
        campos.append(["Copa (caso fictício)",
                       f"raio {_fmt(copa, 1)} m"])
        aviso = ("Com a copa do caso fictício ela sobrepõe a casa: "
                 "mover a árvore ou confirmar espécie/porte com "
                 "fonte — decisão do RT, nada foi encolhido.")
    else:
        campos.append(["Copa", AUSENTE_FONTE])
        aviso = ("Espécie e copa só entram com fonte; sem fonte, "
                 "o campo fica ausente e nada conclui sombra.")
    return {"titulo": titulo, "tipo": tipo, "campos": campos,
            "aviso": aviso, "selo": SELO}


def fichas():
    """Propriedades por elemento selecionavel da planta do caso."""
    r = caso()["resultados"]
    modelo_geo = ModeloFederado("casa ficticia lote 10x20 declive")
    modelo_geo.definir_nivel("terreo", 0.0)
    geo = geo_familias.caso_geo(modelo_geo)
    parede = r["parede_antes"]  # 3,6 m, terreo 0 -> cobertura 2,8
    return {
        "parede-cozinha": {
            "titulo": "Parede — Cozinha",
            "tipo": "Parede ancorada a níveis",
            "campos": [
                ["Nível base", "Térreo · cota 0,00 m"],
                ["Nível topo", "Cobertura · cota 2,80 m"],
                ["Comprimento", f"{_fmt(parede['comprimento_m'])} m"],
                ["Altura (derivada dos níveis)", f"{_fmt(parede['altura_m'])} m"],
                ["Área", f"{_fmt(parede['area_m2'])} m²"],
                ["Espessura", AUSENTE_RT],
                ["Material / acabamento", AUSENTE_FONTE],
            ],
            "aviso": ("Cozinha em L: a parede 2 excede 200 mm do espaço. "
                      "Ajustar módulo ou parede — nada foi encolhido no desenho."),
            "selo": SELO,
        },
        "escada-declive": {
            "titulo": "Escada do declive",
            "tipo": "Família — Terreno",
            "campos": [
                ["Degraus", f"{r['escada_declive']['valor']} em "
                             f"{r['escada_declive']['detalhes']['lances']} lances"],
                ["Patamares", str(r['escada_declive']['detalhes']['patamares'])],
                ["Comprimento horizontal",
                 f"{_fmt(r['escada_declive']['detalhes']['comprimento_horizontal_m'])} m"],
                ["Espelho real",
                 f"{_fmt(r['escada_declive']['detalhes']['espelho_real_m'], 4)} m"],
                ["Guarda / piso tátil", AUSENTE_RT],
            ],
            "aviso": "Conforto e guarda são conferência do RT (NBR 9050 citada).",
            "selo": SELO,
        },
        "estrada-acesso": {
            "titulo": "Estrada de acesso",
            "tipo": "Família — Terreno",
            "campos": [
                ["Área", f"{_fmt(r['estrada']['valor'], 1)} m²"],
                ["Trechos acima do limite",
                 str(len(r['estrada']['detalhes']['trechos_acima_do_limite']))],
                ["Inclinação máxima combinada", "15% (caso fictício)"],
                ["Pavimento / drenagem", AUSENTE_RT],
            ],
            "aviso": ("Um trecho passa da inclinação combinada e fica marcado; "
                      "não é suavizado no desenho."),
            "selo": SELO,
        },
        "lote": {
            "titulo": "Lote — Lavras",
            "tipo": "Terreno 10 × 20 m",
            "campos": [
                ["Frente × fundo", "10,00 × 20,00 m"],
                ["Área do programa", "200 m² (unifamiliar)"],
                ["Multifamiliar neste lote", "não cabe — pede 300 m² / 12 m"],
                ["Declive", "4 m em 20 m · 20%"],
                ["Certidão de zoneamento", AUSENTE_RT],
            ],
            "aviso": "Régua LC 156/2008, Anexo III (LC 377/2018). Certidão é do RT/prefeitura.",
            "selo": SELO,
        },
        "arvore": _ficha_geo(geo["arvore"], "Árvore — fundo do lote",
                             "Família — Paisagismo"),
        "arbusto": _ficha_geo(geo["arbusto"], "Arbusto — quintal",
                              "Família — Paisagismo"),
        "banco": _ficha_geo(geo["banco"], "Banco — quintal",
                            "Família — Mobiliário"),
        "talude": {
            "titulo": "Talude em bancadas",
            "tipo": "Família — Terreno",
            "campos": [
                ["Bancadas", str(r['talude_bancadas']['valor'])],
                ["Projeção horizontal",
                 f"{_fmt(r['talude_bancadas']['detalhes']['projecao_horizontal_m'], 1)} m"],
                ["Estabilidade / contenção", AUSENTE_RT],
            ],
            "aviso": "Estabilidade é do RT/geotecnia (NBR 11682 citada).",
            "selo": SELO,
        },
    }


def editar_cota_cobertura(nova_cota_m):
    """Escreve de volta: mover o nivel atualiza a parede ancorada.

    Devolve altura/area recalculadas e confirma identidade estavel
    da instancia (mesma parede, sem reedicao manual)."""
    if nova_cota_m is None or nova_cota_m <= 0:
        raise ValueError("cota de cobertura deve ser positiva")
    modelo = ModeloFederado("casa ficticia lote 10x20 declive")
    modelo.definir_nivel("terreo", 0.0)
    modelo.definir_nivel("cobertura", 2.8)
    parede = modelo.parede_ancorada("parede-cozinha", 3.6, "terreo", "cobertura")
    antes = dict(parede)
    modelo.mover_nivel("cobertura", float(nova_cota_m))
    depois = modelo.paredes[parede["guid"]]
    return {
        "identidade_estavel": antes["guid"] == depois["guid"],
        "altura_m": depois["altura_m"],
        "area_m2": depois["area_m2"],
        "comprimento_m": depois["comprimento_m"],
        "selo": SELO,
    }


def fichas_disciplinas():
    """Fichas das abas de disciplina (rodada 23): mesmo modelo
    federado de disciplinas.modelo_caso(), um GUID por elemento.
    {altura}/{area} sao derivados dos niveis e a viewport recalcula
    ao editar a cota — a mesma propagacao provada em Python."""
    import disciplinas
    v = disciplinas.vistas(disciplinas.modelo_caso())
    est, ins, ter, orc = (v["estrutura"], v["instalacoes"],
                          v["terreno"], v["orcamento"])
    return {
        "estrutura": {
            "titulo": "Estrutura — Vulcano",
            "tipo": "Mesma parede e mesmos níveis da Arquitetura",
            "campos": [
                ["Parede hospedeira", "Parede — Cozinha"],
                ["Altura derivada dos níveis", "{altura} m"],
                ["Área da parede", "{area} m²"],
                ["Pilar da cozinha", "hospedado na parede"],
                ["Viga de cobertura", f"vão {_fmt(est['viga']['vao_m'])} m"],
                ["Seção / material", AUSENTE_RT],
                ["Carga / fundação", AUSENTE_RT],
            ],
            "aviso": ("Posiciona e deriva dos níveis; dimensionamento "
                      "é do RT com ART/RRT."),
            "selo": SELO,
        },
        "instalacoes": {
            "titulo": "Instalações — Jupiter e Netuno",
            "tipo": "Pontos hospedados na parede da cozinha",
            "campos": [
                ["Pontos no modelo", str(ins["total_pontos"])],
                ["Tomada — cozinha", "hospedada na parede"],
                ["Ponto de água — pia", "hospedado na parede"],
                ["Carga elétrica", AUSENTE_RT],
                ["Vazão de água", AUSENTE_RT],
                ["Quadro de distribuição", AUSENTE_RT],
            ],
            "aviso": ("Ponto posicionado não é circuito dimensionado: "
                      "carga e proteção são do RT/fabricante."),
            "selo": SELO,
        },
        "terreno": {
            "titulo": "Terreno — Topos e Flora",
            "tipo": "Lote 10 × 20 m em declive (caso fictício)",
            "campos": [
                ["Frente × fundo", "10,00 × 20,00 m"],
                ["Uso na régua de Lavras", "unifamiliar · 200 m²"],
                ["Multifamiliar neste lote", "não cabe — pede 300 m² / 12 m"],
                ["Árvore / arbusto / banco", "instanciados no lote"],
                ["Certidão de zoneamento", AUSENTE_RT],
                ["Espécie da árvore", AUSENTE_FONTE],
            ],
            "aviso": "Régua LC 156/2008, Anexo III (LC 377/2018). Certidão é do RT/prefeitura.",
            "selo": SELO,
        },
        "orcamento": {
            "titulo": "Orçamento — Saturno",
            "tipo": "Quantidades do mesmo modelo, sem preço inventado",
            "campos": [
                ["Área da parede", "{area} m²"],
                ["Chapa da cozinha",
                 f"{_fmt(orc['area_chapa_cozinha_m2'], 3)} m²"],
                ["Instâncias contadas", str(orc["total_instancias"])],
                ["Preço", "sem fonte e data — ausente"],
                ["Total", AUSENTE_FONTE],
                ["BDI", AUSENTE_RT],
            ],
            "aviso": ("Quantidade vem do modelo; preço só com fonte e "
                      "data. Total sem fonte fica ausente, nunca zero."),
            "selo": SELO,
        },
    }


def fichas_modulos():
    """Fichas Apolo/Naiade/Flora/MEP (rodada 24): mesmo federado
    ampliado de modulos_par_a_par, valores derivados do modelo."""
    import modulos_par_a_par as mp
    v = mp.vistas_ampliadas(mp.modelo_caso_ampliado())
    return {
        "apolo": {
            "titulo": "Solar — Apolo",
            "tipo": "Painel na cobertura, hospedado na parede",
            "campos": [
                ["Painel — cobertura", "hospedado na parede"],
                ["Área do painel", f"{_fmt(v['apolo']['painel']['area_m2'])} m²"],
                ["Potência / geração", AUSENTE_RT],
                ["Inversor / proteção", AUSENTE_RT],
            ],
            "aviso": "Área da dimensão declarada; potência e geração são do RT/fabricante.",
            "selo": SELO,
        },
        "naiade": {
            "titulo": "Piscina — Naiade",
            "tipo": "Piscina no lote, nível térreo",
            "campos": [
                ["Espelho de água", f"{_fmt(v['naiade']['piscina']['area_espelho_m2'])} m²"],
                ["Volume derivado", f"{_fmt(v['naiade']['piscina']['volume_m3'])} m³"],
                ["Bomba / filtro", AUSENTE_RT],
                ["Estrutura / impermeabilização", AUSENTE_RT],
            ],
            "aviso": "Volume da geometria declarada; bomba e estrutura são do RT/fabricante.",
            "selo": SELO,
        },
        "flora": {
            "titulo": "Flora — plantio e sombra",
            "tipo": "Canteiro e árvore no mesmo lote",
            "campos": [
                ["Área do canteiro", f"{_fmt(v['flora']['canteiro']['area_m2'])} m²"],
                ["Área de copa derivada", f"{_fmt(v['flora']['canteiro']['area_copa_m2'])} m²"],
                ["Espécie / porte", AUSENTE_FONTE],
                ["Irrigação", AUSENTE_RT],
            ],
            "aviso": "Copa do raio declarado; espécie e porte são do RT/paisagista.",
            "selo": SELO,
        },
        "mep": {
            "titulo": "MEP — sistemas prediais",
            "tipo": "Luminária, caixa-d'água e drenagem no modelo",
            "campos": [
                ["Itens no modelo", str(v["mep"]["total_itens"])],
                ["Luminária — cozinha", "hospedada na parede"],
                ["Carga elétrica", AUSENTE_RT],
                ["Vazão / proteção / incêndio", AUSENTE_RT],
            ],
            "aviso": "Item posicionado não é sistema dimensionado: carga e proteção são do RT.",
            "selo": SELO,
        },
    }


def fichas_acabamentos():
    """Ficha Acabamentos (rodada 25): mesmo federado, valores
    derivados do modelo; material/especie/perda ausentes."""
    import acabamentos as ac
    m = ac.modelo_caso_acabamentos()
    v = ac.vista_acabamentos(m)
    q = {i["item"]: i for i in
         ac.vista_orcamento_acabamentos(m)["quantitativo"]}
    cer = q["revestimento-ceramico-parede"]
    return {"acabamentos": {
        "titulo": "Acabamentos — parede",
        "tipo": "Cerâmica, nicho, ripado, rodapé e pintura na parede",
        "campos": [
            ["Cerâmica — área da faixa",
             f"{_fmt(cer['quantidade'])} m² · {cer['pecas_sem_perda']} peças"],
            ["Ripado — área / ripas",
             f"{_fmt(q['painel-ripado']['quantidade'])} m² · "
             f"{q['painel-ripado']['ripas']} ripas"],
            ["Rodapé — comprimento bruto",
             f"{_fmt(q['rodape-parede']['quantidade'])} m"],
            ["Pintura — área restante",
             f"{_fmt(q['pintura-parede']['quantidade'])} m²"],
            ["Material / espécie da madeira", AUSENTE_FONTE],
            ["Perda / recorte / vãos", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Área e peças da medida declarada; material, "
                  "espécie, perda e preço são do RT/fabricante."),
        "selo": SELO}}


def fichas_piso_teto():
    """Ficha Piso e teto (rodada 26): mesmo federado, valores
    derivados do modelo; material/classe/perda ausentes."""
    import piso_teto as pt
    m = pt.modelo_caso_piso_teto()
    v = pt.vista_piso_teto(m)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    piso, forro = por["piso-cozinha"], por["forro-cozinha"]
    return {"piso-teto": {
        "titulo": "Piso e teto — cozinha",
        "tipo": "Piso, soleira, forro e sanca no ambiente",
        "campos": [
            ["Piso — área / peças",
             f"{_fmt(piso['area_m2'])} m² · "
             f"{piso['pecas_sem_perda']} peças"],
            ["Forro — área / placas",
             f"{_fmt(forro['area_m2'])} m² · "
             f"{forro['placas_sem_perda']} placas"],
            ["Pé-direito livre (forro)",
             f"{_fmt(forro['pe_direito_livre_m'])} m"],
            ["Sanca — perímetro bruto",
             f"{_fmt(por['sanca-cozinha']['perimetro_bruto_m'])} m"],
            ["Material / classe do piso", AUSENTE_FONTE],
            ["Perda / recorte / estrutura do forro", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Área, peças e placas da medida declarada; "
                  "material, classe, perda e preço são do "
                  "RT/fabricante."),
        "selo": SELO}}


def fichas_esquadrias():
    """Ficha Esquadrias (rodada 27): mesmo federado, valores
    derivados do modelo; material/vidro/limites ausentes."""
    import esquadrias as es
    m = es.modelo_caso_esquadrias()
    v = es.vista_esquadrias(m)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    porta, janela = por["porta-cozinha"], por["janela-cozinha"]
    return {"esquadrias": {
        "titulo": "Esquadrias — parede",
        "tipo": "Porta, janela, peitoril e tela na parede",
        "campos": [
            ["Porta — vão / área",
             f"{_fmt(porta['vao_largura_m'])} × "
             f"{_fmt(porta['vao_altura_m'])} m · "
             f"{_fmt(porta['area_vao_m2'])} m²"],
            ["Janela — vão / área",
             f"{_fmt(janela['vao_largura_m'])} × "
             f"{_fmt(janela['vao_altura_m'])} m · "
             f"{_fmt(janela['area_vao_m2'])} m²"],
            ["Peitoril da janela", f"{_fmt(janela['peitoril_m'])} m"],
            ["Parede líquida (sem vãos)",
             f"{_fmt(v['area_parede_liquida_m2'])} m²"],
            ["Janela / piso do ambiente",
             f"{_fmt(v['janela_sobre_piso_pct'])}% · limite "
             + AUSENTE_RT],
            ["Material / vidro / ferragens", AUSENTE_FONTE],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Vão, área líquida e razão janela/piso da medida "
                  "declarada; material, vidro, desempenho, limites "
                  "e preço são do RT/fabricante."),
        "selo": SELO}}


def fichas_cobertura():
    """Ficha Cobertura (rodada 28): mesmo federado, valores
    derivados do modelo; material/rendimento/estrutura ausentes."""
    import cobertura as cb
    m = cb.modelo_caso_cobertura()
    v = cb.vista_cobertura(m)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    tel = por["telhado-cozinha"]
    return {"cobertura": {
        "titulo": "Cobertura — telhado",
        "tipo": "Duas águas, cumeeira, calha, condutor e rufo",
        "campos": [
            ["Projeção (com beiral)",
             f"{_fmt(v['projecao_m'][0])} × "
             f"{_fmt(v['projecao_m'][1])} m · "
             f"{_fmt(v['area_projecao_m2'])} m²"],
            ["Área inclinada das telhas",
             f"{_fmt(v['area_inclinada_m2'])} m² · inclinação "
             f"{_fmt(tel['inclinacao_pct'], 0)}% declarada"],
            ["Cota base / cumeeira",
             f"{_fmt(v['cota_base_m'])} m / "
             f"{_fmt(v['cota_cumeeira_m'])} m"],
            ["Calha / rufo",
             f"{_fmt(por['calha-cozinha']['comprimento_m'])} m / "
             f"{_fmt(por['rufo-cozinha']['comprimento_m'])} m"],
            ["Material / rendimento das telhas", AUSENTE_FONTE],
            ["Estrutura / vento / vazão", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Projeção, área inclinada e cotas da medida "
                  "declarada; material, rendimento, estrutura, "
                  "vento, vazão e preço são do RT/fabricante."),
        "selo": SELO}}


def fichas_fundacao():
    """Ficha Fundacao (rodada 29): mesmo federado, valores
    derivados do modelo; solo/carga/dimensionamento ausentes."""
    import fundacao as fd
    m = fd.modelo_caso_fundacao()
    v = fd.vista_fundacao(m)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    sap = por["sapata-cozinha"]
    return {"fundacao": {
        "titulo": "Fundação — estrutura",
        "tipo": "Sapatas, baldrame, pilares e vigas posicionados",
        "campos": [
            ["Sapatas — unidades / base",
             f"{sap['unidades']} un · "
             f"{_fmt(v['area_base_total_m2'])} m²"],
            ["Baldrame — perímetro",
             f"{_fmt(v['perimetro_baldrame_m'])} m"],
            ["Pilares / viga — altura e vão",
             f"{_fmt(v['altura_pilar_m'])} m / "
             f"{_fmt(v['vao_viga_m'])} m"],
            ["Cota de fundo da sapata",
             f"{_fmt(v['cota_fundo_sapata_m'])} m · profundidade "
             "declarada"],
            ["Solo / carga / dimensionamento", AUSENTE_RT],
            ["Armadura / concreto / aço", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Posição, perímetro, vãos e cotas da medida "
                  "declarada; solo, carga, dimensionamento, "
                  "armadura e preço são do RT/geotecnia."),
        "selo": SELO}}


def fichas_laje():
    """Ficha Laje (rodada 30): mesmo federado, valores derivados
    do modelo; carga/dimensionamento/flecha ausentes."""
    import laje as lj
    m = lj.modelo_caso_laje()
    v = lj.vista_laje(m)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    la = por["laje-cozinha"]
    return {"laje": {
        "titulo": "Laje — estrutura",
        "tipo": "Treliçada, vigotas e escoramento posicionados",
        "campos": [
            ["Área / espessura declarada",
             f"{_fmt(v['area_laje_m2'])} m² · "
             f"{_fmt(la['espessura_m'])} m"],
            ["Vigotas — unidades / total",
             f"{v['vigotas_unidades']} un · "
             f"{_fmt(v['vigotas_comprimento_total_m'])} m"],
            ["Cota topo / fundo da laje",
             f"{_fmt(v['cota_topo_laje_m'])} m / "
             f"{_fmt(v['cota_fundo_laje_m'])} m"],
            ["Folga laje–forro / escoras",
             f"{_fmt(v['folga_laje_forro_m'])} m · "
             f"{v['escoras_unidades']} un"],
            ["Carga / dimensionamento / flecha", AUSENTE_RT],
            ["Armadura / concreto / aço", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Área, vãos, cotas e folga da medida declarada; "
                  "carga, dimensionamento, armadura, flecha e "
                  "preço são do RT."),
        "selo": SELO}}


def fichas_escada():
    """Ficha Escada (rodada 31): mesmo federado, valores derivados
    do modelo; conformidade/corrimao/carga ausentes."""
    import escada as esc
    m = esc.modelo_caso_escada()
    v = esc.vista_escada(m)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    la = por["escada-interna-casa"]
    return {"escada": {
        "titulo": "Escada interna — circulação",
        "tipo": "Lance reto, degraus, corrimão e guarda posicionados",
        "campos": [
            ["Desnível térreo–cobertura / espelhos",
             f"{_fmt(v['desnivel_m'])} m · {v['n_espelhos']} espelhos"],
            ["Degraus / espelho derivado",
             f"{v['degraus']} un · {_fmt(v['espelho_derivado_m'], 3)} m"],
            ["Projeção / área do lance",
             f"{_fmt(v['projecao_horizontal_m'])} m · "
             f"{_fmt(v['area_projecao_m2'])} m²"],
            ["Pisada / largura declaradas",
             f"{_fmt(la['pisada_declarada_m'])} m · "
             f"{_fmt(la['largura_lance_declarada_m'])} m"],
            ["Conformidade / corrimão e guarda", AUSENTE_RT],
            ["Carga / estrutura / abertura na laje", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Desnível, degraus, projeção e inclinação da "
                  "medida declarada; conformidade, corrimão/guarda, "
                  "carga, abertura na laje e preço são do RT."),
        "selo": SELO}}


def fichas_rampa():
    """Ficha Rampa (rodada 32): mesmo federado, valores derivados
    do modelo; conformidade/corrimao/carga ausentes."""
    import rampa as ram
    m = ram.modelo_caso_rampa()
    v = ram.vista_rampa(m)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    la = por["rampa-acesso-casa"]
    return {"rampa": {
        "titulo": "Rampa de acesso — acessibilidade",
        "tipo": "Lances, patamar, corrimão, guarda e piso tátil posicionados",
        "campos": [
            ["Desnível partida–térreo / lances",
             f"{_fmt(v['desnivel_m'])} m · {v['lances']} lances"],
            ["Desenvolvimento / área da rampa",
             f"{_fmt(v['desenvolvimento_horizontal_m'])} m · "
             f"{_fmt(v['area_projecao_m2'])} m²"],
            ["Inclinação / largura declaradas",
             f"{_fmt(la['inclinacao_declarada'] * 100, 0)}% · "
             f"{_fmt(la['largura_declarada_m'])} m"],
            ["Patamar intermediário",
             f"{v['patamares_intermediarios']} un · "
             f"{_fmt(la['comprimento_patamar_declarado_m'])} m"],
            ["Conformidade / corrimão e guarda", AUSENTE_RT],
            ["Piso tátil / carga / rota acessível", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Desnível, lances, patamar, desenvolvimento e "
                  "área da medida declarada; conformidade, "
                  "corrimão/guarda, piso tátil, carga e preço "
                  "são do RT."),
        "selo": SELO}}


def fichas_pranchas():
    """Ficha Pranchas (rodada 33): calculo do projeto-tipo e folhas
    EST/HID/ELE do mesmo modelo; veredito e limites ausentes."""
    import calculo as cal
    import sistemas as sis
    m = cal.modelo_caso_calculo()
    r = cal.memoria(m)["resultados"]
    rs = sis.memoria(sis.modelo_caso_sistemas())["resultados"]
    return {"pranchas": {
        "titulo": "Cálculo e pranchas — projeto-tipo",
        "tipo": "Estrutural, hidráulica e elétrica dimensionadas, mesmo modelo",
        "campos": [
            ["Momento da viga / aço requerido",
             f"{_fmt(r['momento_viga_knm'])} kN·m · "
             f"{_fmt(r['as_viga_cm2'])} cm²"],
            ["Normal do pilar / sapata",
             f"{_fmt(r['nd_pilar_kn'])} kN · "
             f"{_fmt(r['qk_sapata_kpa'], 1)} kPa"],
            ["Folhas / escala declarada",
             "EST-01/02 · HID-01/02 · ELE-01/02 · 1:20"],
            ["Hidráulica — ramal / residual",
             f"D {_fmt(rs['diametro_ramal_requerido_mm'], 1)} mm · "
             f"{_fmt(rs['pressao_residual_mca'])} mca"],
            ["Elétrica — corrente / seção requerida",
             f"{_fmt(rs['corrente_tomada_a'])} A · "
             f"{_fmt(rs['secao_requerida_mm2'])} mm²"],
            ["Limites / solo / bitola / proteção", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Memória conferível das premissas declaradas do caso; "
                  "limites, solo, carga real e veredito são do RT "
                  "com ART/RRT."),
        "selo": SELO}}


def fichas_vento_torre():
    """Ficha Vento e torre (rodada 35): acoes horizontais declaradas
    e torre quente parametrica do mesmo modelo; limites, aparelho
    real, circuito e preco ausentes declarados."""
    import torre_quente as tq
    import vento as ve
    m = tq.modelo_caso_torre()
    rv = ve.memoria(m)["resultados"]
    rt = tq.memoria(m)["resultados"]
    return {"vento-torre": {
        "titulo": "Vento e torre quente — projeto-tipo",
        "tipo": "Ações horizontais e marcenaria, mesmo modelo",
        "campos": [
            ["Vento — força / tombamento",
             f"{_fmt(rv['forca_fachada_kn'])} kN · "
             f"{_fmt(rv['momento_tombamento_knm'])} kN·m"],
            ["Excentricidade / sucção líquida",
             f"{_fmt(rv['excentricidade_m'])} m · "
             f"{_fmt(rv['levantamento_liquido_kn'])} kN"],
            ["Torre quente / máscara calculada",
             f"800×2100×600 mm · {rt['mascara_calculada_mm']:.0f} mm"],
            ["Folga do aparelho declarada",
             "lateral 20 · superior 30 · traseira 40 mm"],
            ["Peças / chapas / fita de borda",
             f"{rt['total_pecas']} peças · {rt['chapas_total']} chapas · "
             f"{_fmt(rt['fita_borda_m'], 1)} m"],
            ["Folhas / escala declarada", "EST-03 · MAR-01 · 1:20"],
            ["Limites / ancoragem / aparelho real", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Premissas declaradas do caso fictício; velocidade "
                  "do local, ancoragem, aparelho real, circuito do "
                  "forno e veredito são do RT com ART/RRT."),
        "selo": SELO}}


def fichas_contraventamento_sala():
    """Ficha rodada 36: contraventamento e cozinha sala inteira do
    mesmo modelo; secao/ligacoes, medida de campo e preco ausentes."""
    import contraventamento as cv
    import cozinha_sala as cs
    m = cs.modelo_caso_sala()
    rc = cv.memoria(m)["resultados"]
    rs = cs.memoria(m)["resultados"]
    return {"contraventamento-sala": {
        "titulo": "Contraventamento e cozinha inteira — projeto-tipo",
        "tipo": "Caminho horizontal e marcenaria, mesmo modelo",
        "campos": [
            ["Cortante / por linha declarada",
             f"{_fmt(rc['cortante_base_kn'])} kN · "
             f"{_fmt(rc['cortante_por_linha_kn'])} kN/linha"],
            ["Diagonal / axial ativa",
             f"{_fmt(rc['diagonal_m'])} m · "
             f"{_fmt(rc['axial_diagonal_kn'])} kN"],
            ["Fluxo diafragma / desloc. estimado",
             f"{_fmt(rc['fluxo_diafragma_kn_m'])} kN/m · "
             f"{_fmt(rc['deslocamento_estimado_mm'])} mm"],
            ["Cozinha inteira / peças",
             f"7 módulos · {rs['total_pecas']} peças · "
             f"{rs['total_chapas']} chapas"],
            ["Vão até a parede (cota viva)",
             f"{rs['vao_inferiores_mm']:.0f} mm · alerta "
             f"{rs['alerta_vao_mm']:.0f} mm"],
            ["Nicho / rodapé de alvenaria",
             f"500×{rs['nicho']['altura_mm']:.0f}×"
             f"{rs['nicho']['profundidade_mm']:.0f} mm · "
             f"{_fmt(rs['rodape_alvenaria']['volume_m3'], 4)} m³"],
            ["Folhas / escala declarada", "EST-04 · MAR-02 · 1:20"],
            ["Seção / ligações / medida de campo", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Premissas declaradas do caso fictício; resistência, "
                  "ligações, medida de campo, aparelho/circuito e "
                  "veredito são do RT com ART/RRT."),
        "selo": SELO}}


def fichas_carga_vertical():
    """Ficha rodada 37: cobertura/escada/rampa no caminho de carga
    vertical do mesmo modelo; resistencia/secao/sapata e preco
    ausentes declarados."""
    import carga_vertical as cg
    m = cg.modelo_caso_carga()
    r = cg.memoria(m)["resultados"]
    cob, esc, ram = r["cobertura"], r["escada"], r["rampa"]
    return {"carga-vertical": {
        "titulo": "Carga vertical — cobertura, escada e rampa",
        "tipo": "Caminho de carga vertical, mesmo modelo",
        "campos": [
            ["Cobertura / apoio declarado",
             f"{_fmt(cob['carga_total_kn'])} kN · "
             f"{_fmt(cob['carga_linear_apoio_kn_m'])} kN/m"],
            ["Caibros declarados / momento",
             f"{cob['caibros_por_agua']}/água · "
             f"{_fmt(cob['momento_caibro_knm'])} kN·m"],
            ["Escada / momento do lance",
             f"{_fmt(esc['carga_total_kn'])} kN · "
             f"{_fmt(esc['momento_maximo_knm'])} kN·m"],
            ["Rampa / momento do lance",
             f"{_fmt(ram['carga_total_kn'])} kN · "
             f"{_fmt(ram['momento_lance_knm'])} kN·m"],
            ["Reação total na fundação",
             f"{_fmt(r['total_fundacao_kn'])} kN"],
            ["Folhas / escala declarada", "EST-05 · 1:20"],
            ["Resistência / seção / sapata", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Premissas declaradas do caso fictício; "
                  "resistência, seção, armadura, ligações, solo, "
                  "sapata e veredito são do RT com ART/RRT."),
        "selo": SELO}}


def fichas_resistencia_secoes():
    """Ficha rodada 38: demanda pronta, secao/resistencia/solo
    so com declaracao do RT com fonte; sem ela, ausencia."""
    import resistencia_secoes as rs
    m = rs.modelo_caso_resistencia()
    dem = rs.demandas(m)
    return {"resistencia-secoes": {
        "titulo": "Resistência e seções — RT declarado",
        "tipo": "Verificação de seções, mesmo modelo",
        "campos": [
            ["Momento caibro / escada",
             f"{_fmt(dem['caibro']['momento_knm'])} kN·m · "
             f"{_fmt(dem['escada']['momento_knm'])} kN·m"],
            ["Momento rampa / axial diagonal",
             f"{_fmt(dem['rampa']['momento_knm'])} kN·m · "
             f"{_fmt(dem['diagonal']['axial_kn'])} kN"],
            ["Reação total na fundação",
             f"{_fmt(dem['fundacao']['reacao_total_kn'])} kN"],
            ["Folhas / escala declarada", "EST-06 · 1:20"],
            ["Seção / resistência / solo", AUSENTE_RT],
            ["Armadura / flambagem / ligações", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Demanda do modelo pronta; seção, material, "
                  "resistência, solo e veredito só com declaração "
                  "do RT com fonte e ART/RRT."),
        "selo": SELO}}


def fichas_armadura():
    """Ficha rodada 39: demanda pronta, armadura/quadro de
    barras so com declaracao do RT com fonte; sem ela, ausencia."""
    import armadura as arm
    m = arm.modelo_caso_armadura()
    dem = arm.demandas(m)
    return {"armadura-rt": {
        "titulo": "Armadura e detalhamento — RT declarado",
        "tipo": "Quadro de barras, mesmo modelo",
        "campos": [
            ["Momento escada / rampa",
             f"{_fmt(dem['escada']['momento_knm'])} kN·m · "
             f"{_fmt(dem['rampa']['momento_knm'])} kN·m"],
            ["Reação total na fundação",
             f"{_fmt(dem['fundacao']['reacao_total_kn'])} kN"],
            ["Posições do quadro", "P1 escada · P2 rampa · P3 fundação"],
            ["Folhas / escala declarada", "EST-07 · 1:20"],
            ["Bitola / quantidade / cobrimento", AUSENTE_RT],
            ["As requerido / ancoragem / estribos", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Demanda do modelo pronta; bitola, quantidade, "
                  "comprimento, cobrimento e veredito só com "
                  "declaração do RT com fonte e ART/RRT."),
        "selo": SELO}}


def fichas_fundacao_solo():
    """Ficha rodada 40: demanda pronta, fundacao/solo so com
    declaracao do RT/geotecnia com fonte; sem ela, ausencia."""
    import fundacao_solo as fs
    m = fs.modelo_caso_fundacao_solo()
    dem = fs.demanda(m)
    return {"fundacao-solo-rt": {
        "titulo": "Fundação e solo — RT declarado",
        "tipo": "Sapata e solo, mesmo modelo",
        "campos": [
            ["Reação total na fundação",
             f"{_fmt(dem['reacao_total_kn'])} kN"],
            ["Folhas / escala declarada", "EST-08 · 1:20"],
            ["Tipo / dimensões da sapata", AUSENTE_RT],
            ["Tensão admissível / sondagem", AUSENTE_RT],
            ["Pressão de contato / razão q/q_adm", AUSENTE_RT],
            ["Recalque / punção / capacidade", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Demanda do modelo pronta; tipo, dimensões, "
                  "profundidade, tensão admissível e veredito "
                  "só com declaração do RT/geotecnia com fonte "
                  "e ART/RRT."),
        "selo": SELO}}


def fichas_pranchas_executivas():
    """Ficha rodada 41: fachadas derivadas dos niveis, detalhes de
    dobra so com declaracao do RT e indice das 16 folhas; pacote
    anteprojeto, executivo bloqueado sem assinatura RT/ART-RRT."""
    import pranchas_executivas as pe
    m = pe.modelo_caso_executivas()
    f = pe.fachadas(m)
    return {"pranchas-executivas": {
        "titulo": "Pranchas executivas — fachadas e dobra",
        "tipo": "Índice de folhas, mesmo modelo",
        "campos": [
            ["Fachada frontal / área",
             f"{_fmt(f['frontal']['largura_m'])} × "
             f"{_fmt(f['frontal']['altura_m'])} m · "
             f"{_fmt(f['frontal']['area_m2'])} m²"],
            ["Fachada lateral / área total",
             f"{_fmt(f['lateral']['largura_m'])} m · "
             f"{_fmt(f['area_total_m2'])} m²"],
            ["Folhas no índice / escala",
             "16 folhas · ARQ-01 · EST-09 · 1:20"],
            ["Estado do pacote",
             "anteprojeto — executivo só com RT + ART/RRT"],
            ["Aberturas / revestimento", AUSENTE_RT],
            ["Dobra / raio / gancho P1–P3", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Fachada derivada dos níveis do modelo; "
                  "aberturas, revestimento, dobra e veredito "
                  "só com declaração do RT com fonte e ART/RRT."),
        "selo": SELO}}


def fichas_calculo_rt():
    """Ficha rodada 42: quadro demanda x declaracao consolidado,
    ancoragem/estribos so com declaracao do RT e indice R42 das
    17 folhas; pacote anteprojeto, executivo bloqueado sem
    assinatura RT/ART-RRT."""
    import calculo_rt as cr
    m = cr.modelo_caso_calculo_rt()
    q = cr.quadro_demanda(m)
    return {"calculo-rt": {
        "titulo": "Cálculo RT — demanda e ancoragem",
        "tipo": "Quadro de cálculo, mesmo modelo",
        "campos": [
            ["P1 escada / P2 rampa",
             f"{_fmt(q['escada']['momento_knm'])} kN·m · "
             f"{_fmt(q['rampa']['momento_knm'])} kN·m"],
            ["P3 fundação / reação total",
             f"{_fmt(q['fundacao']['reacao_total_kn'])} kN"],
            ["Folhas no índice / escala",
             "17 folhas · EST-10 · 1:20"],
            ["Estado do pacote",
             "anteprojeto — executivo só com RT + ART/RRT"],
            ["Ancoragem / emenda P1–P3", AUSENTE_RT],
            ["Estribos / cisalhamento", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Demanda do modelo pronta no quadro; "
                  "ancoragem, emenda, estribos e veredito "
                  "só com declaração do RT com fonte e ART/RRT."),
        "selo": SELO}}


def fichas_calculo_disciplinas():
    """Ficha rodada 43: quadro geral de calculo por disciplinas,
    comercial/real so com declaracao do RT e indice R43 das 20
    folhas; pacote anteprojeto, executivo bloqueado sem
    assinatura RT/ART-RRT."""
    import calculo_disciplinas as cd
    m = cd.modelo_caso_disciplinas()
    det = cd.comercial_declarado(m)
    ramal = det["diametro_comercial_ramal_mm"]
    secao = det["secao_comercial_circuito_mm2"]
    return {"calculo-disciplinas": {
        "titulo": "Cálculo completo — disciplinas RT",
        "tipo": "Quadro geral de cálculo, mesmo modelo",
        "campos": [
            ["Linhas de demanda / disciplinas",
             "16 linhas · Estrutural · Hidráulica · Elétrica · "
             "Arquitetura"],
            ["Ramal requerido / reservatório",
             f"{_fmt(ramal['requerido'])} mm · 1.200 L"],
            ["Corrente / seção requerida",
             f"16,58 A · {_fmt(secao['requerido'], 3)} mm²"],
            ["Folhas no índice / escala",
             "20 folhas · CAL-01 · HID-03 · ELE-03 · 1:20"],
            ["Estado do pacote",
             "anteprojeto — executivo só com RT + ART/RRT"],
            ["Diâmetros / volume comerciais", AUSENTE_RT],
            ["Seção comercial / proteção", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Demanda do modelo pronta no quadro geral; "
                  "dimensionamento comercial, proteção e veredito "
                  "só com declaração do RT com fonte e ART/RRT."),
        "selo": SELO}}


def fichas_combinacoes_rt():
    """Ficha rodada 44: combinacoes e vaos RT declarados sobre a
    demanda estrutural do quadro geral e indice R44 das 22
    folhas; pacote anteprojeto, executivo bloqueado sem
    assinatura RT/ART-RRT."""
    import calculo_combinacoes as cc
    m = cc.modelo_caso_combinacoes()
    acoes = cc.acoes_do_modelo(m)
    return {"combinacoes-rt": {
        "titulo": "Combinações e vãos — RT declarado",
        "tipo": "Cálculo estrutural, mesmo modelo",
        "campos": [
            ["Ações estruturais / demanda",
             "7 ações · viga 18,14 kN·m · pilar 24,08 kN"],
            ["Escada P1 / rampa P2 / fundação P3",
             "10,92 kN·m · 10,55 kN·m · 93,32 kN"],
            ["Folhas no índice / escala",
             "22 folhas · EST-11 · CAL-02 · 1:20"],
            ["Estado do pacote",
             "anteprojeto — executivo só com RT + ART/RRT"],
            ["Coeficientes de combinação", AUSENTE_RT],
            ["Vãos adicionais / premissas", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Demanda do modelo pronta; coeficientes, vãos, "
                  "limites de serviço e veredito só com "
                  "declaração do RT com fonte e ART/RRT."),
        "selo": SELO}}


def fichas_calculo_completo_rt():
    """Ficha rodada 45: calculo completo RT consolidado por
    disciplinas e indice R45 das 27 folhas; pacote anteprojeto,
    executivo bloqueado sem assinatura RT/ART-RRT."""
    import calculo_completo as cx
    m = cx.modelo_caso_completo()
    cons = cx.consolidado_disciplinas(m)
    return {"calculo-completo-rt": {
        "titulo": "Cálculo completo RT — consolidado",
        "tipo": "Quadro completo por disciplina, mesmo modelo",
        "campos": [
            ["Disciplinas / linhas de demanda",
             "Estrutural · Hidráulica · Elétrica · Arquitetura · 16 linhas"],
            ["Campos do RT declarados",
             f"{cons['campos_rt_declarados']}/{cons['campos_rt_total']} · contagem, não conformidade"],
            ["Folhas no índice / escala",
             "27 folhas · EST-12 · HID-04 · ELE-04 · ARQ-02 · CAL-03 · 1:20"],
            ["Estado do pacote",
             "anteprojeto — executivo só com RT + ART/RRT"],
            ["Limites de serviço", AUSENTE_RT],
            ["Comercial / coeficientes", AUSENTE_RT],
            ["Preço", AUSENTE_FONTE],
        ],
        "aviso": ("Demanda do modelo pronta no consolidado; "
                  "limites, comercial, coeficientes e veredito só "
                  "com declaração do RT com fonte e ART/RRT."),
        "selo": SELO}}


def fichas_orcamento_mensal():
    """Ficha rodada 46: base mensal de precos importada e
    quantitativo precificado parcial, indice R46 das 29 folhas;
    pacote anteprojeto, executivo bloqueado sem assinatura
    RT/ART-RRT. Nome da base fora da tela (bastidor)."""
    import sinapi_mensal as sm
    m = sm.modelo_caso_sinapi()
    orc = sm.orcamento(m)
    return {"orcamento-mensal": {
        "titulo": "Orçamento mensal — base importada",
        "tipo": "Quantitativo do modelo, preço com fonte e data",
        "campos": [
            ["Itens do quantitativo",
             "5 itens · cerâmica 5,40 m² · pintura 1,32 m²"],
            ["Itens precificados",
             f"{orc['precificados']}/{orc['total_itens']} · contagem, não orçamento fechado"],
            ["Folhas no índice / escala",
             "29 folhas · ORC-01 · ORC-02 · 1:20"],
            ["Estado do pacote",
             "anteprojeto — executivo só com RT + ART/RRT"],
            ["Base mensal importada", AUSENTE_FONTE],
            ["Vínculo item-código", AUSENTE_RT],
            ["BDI / preço / total", AUSENTE_FONTE],
        ],
        "aviso": ("Quantidade vem do modelo; preço só de base "
                  "mensal importada com fonte, mês e UF e vínculo "
                  "declarado. Total ausente, nunca zero."),
        "selo": SELO}}


def fichas_modelo_aberto():
    """Ficha rodada 47: exportacao em formato aberto + leitura
    de volta no viewer proprio, indice R47 das 31 folhas;
    pacote anteprojeto, executivo bloqueado sem assinatura
    RT/ART-RRT. Nome do formato fora da tela (bastidor)."""
    import ifc_viewer as iv
    m = iv.modelo_caso_ifc()
    v = iv.viewer(m)
    rt = iv.round_trip(m)
    return {"modelo-aberto": {
        "titulo": "Modelo aberto — exportação e leitura",
        "tipo": "Mesmo modelo federado, arquivo aberto conferido",
        "campos": [
            ["Elementos no arquivo",
             f"{v['elementos']} elementos · {v['total_entidades']} registros"],
            ["Identidade preservada",
             f"{rt['guids_no_ifc_do_modelo']}/{rt['guids_modelo']} elementos reconhecidos na leitura"],
            ["Folhas no índice / escala",
             "31 folhas · IFC-01 · IFC-02 · 1:20"],
            ["Estado do pacote",
             "anteprojeto — executivo só com RT + ART/RRT"],
            ["Leitura em programa externo", AUSENTE_FONTE],
            ["Espessura da parede / sólido", AUSENTE_RT],
            ["Campos do RT declarados", "0/21 · contagem, não conformidade"],
        ],
        "aviso": ("O arquivo aberto sai do mesmo modelo e é lido "
                  "de volta aqui; leitura em programa externo, "
                  "espessura e veredito só com declaração do RT "
                  "e ART/RRT."),
        "selo": SELO}}


def fichas_navegacao():
    """Ficha rodada 48: barra de disciplinas agrupada (6 grupos,
    32 abas, um grupo visivel por vez), busca e teclado, indice
    R48 das 33 folhas; limite de legibilidade e teste com
    usuario real ausentes declarados (campo do RT/dono)."""
    import navegacao as nv
    r = nv.resumo()
    maior = max(r["grupos"], key=lambda g: g["total"])
    texto = next(c for c in r["contrastes"]
                 if c["nome"] == "texto principal")
    return {"navegacao": {
        "titulo": "Navegação — disciplinas agrupadas",
        "tipo": "Mesmo modelo federado, um grupo por vez",
        "campos": [
            ["Grupos / abas",
             f"{r['total_grupos']} grupos · {r['total_abas']} abas"],
            ["Maior grupo",
             f"{maior['rotulo']} · {maior['total']} abas visíveis"],
            ["Barra sem rolagem",
             f"{r['abas_visiveis_antes']} → máx. "
             f"{r['abas_visiveis_agora_max']} abas por vez"],
            ["Busca e teclado",
             "nome sem acento · setas, Home e End"],
            ["Folhas no índice / escala",
             "33 folhas · INT-01 · INT-02 · 1:20"],
            ["Contraste do texto (calculado)",
             f"{texto['razao']:.2f}".replace(".", ",")
             + " · limite " + AUSENTE_RT],
            ["Teste com usuário real", AUSENTE_FONTE],
            ["Campos do RT declarados",
             "0/21 · contagem, não conformidade"],
        ],
        "aviso": ("Agrupar não muda o modelo: cada aba lê o "
                  "mesmo federado. Limite de legibilidade, "
                  "teste com usuário e veredito só com "
                  "declaração do RT e ART/RRT."),
        "selo": SELO}}


def fichas_entrega():
    """Ficha rodada 49: entrega comercial — SBOM, instalacao
    limpa de um comando, intake do RT (21 campos) e
    pre-checagem do arquivo aberto; licenca, cobranca, campos
    do RT e abertura em terceiro ausentes declarados."""
    import entrega as en
    r = en.resumo(en.modelo_caso_entrega())
    return {"entrega": {
        "titulo": "Entrega — pacote do projeto",
        "tipo": "Mesmo modelo federado, pronto para instalar",
        "campos": [
            ["Versão / abas",
             f"{r['versao']} · {r['abas']} abas em "
             f"{len(r['grupos'])} grupos"],
            ["Componentes inventariados",
             f"{r['sbom_componentes']} arquivos com impressão "
             "digital"],
            ["Dependências externas",
             "0 · só a biblioteca padrão"],
            ["Segredos no pacote",
             f"{r['segredos_achados']} achados na varredura"],
            ["Instalação",
             "um comando, sem rede, cópia isolada provada"],
            ["Folhas no índice / escala",
             "35 folhas · ENT-01 · ENT-02 · 1:20"],
            ["Campos do RT declarados",
             "0/21 · formulário pronto, contagem não é "
             "conformidade"],
            ["Licença / cobrança / terceiro",
             AUSENTE_FONTE],
        ],
        "aviso": ("O pacote instala e abre o mesmo projeto; "
                  "licença, cobrança, declaração do RT e "
                  "leitura em programa externo só com decisão "
                  "do dono, do RT e ART/RRT."),
        "selo": SELO}}


def fichas_pacote_pdf():
    """Ficha rodada 50: pacote PDF das pranchas — PDF A3
    vetorial unico (capa/indice + 37 folhas), indice R50 com
    pagina e hash; assinatura digital, conferencia impressa,
    licenca e cobranca ausentes declarados."""
    import pacote_pdf as pp
    r = pp.resumo(pp.modelo_caso_pacote_pdf())
    pdf = r["pdf"]
    return {"pacote-pdf": {
        "titulo": "Pacote PDF — pranchas do projeto",
        "tipo": "Mesmo modelo federado, folhas para imprimir",
        "campos": [
            ["Versão / abas",
             f"{r['versao']} · {r['abas']} abas em "
             f"{len(r['grupos'])} grupos"],
            ["Folhas no índice / escala",
             "37 folhas · PDF-01 · PDF-02 · 1:20"],
            ["Arquivo PDF",
             f"{pdf['paginas']} páginas A3 · capa e índice "
             "mais as folhas"],
            ["Impressão",
             "A3 em 100% para a escala declarada valer"],
            ["Comando",
             "um comando, sem rede, só biblioteca padrão"],
            ["Assinatura digital / conferência",
             AUSENTE_FONTE],
            ["Licença / cobrança",
             AUSENTE_FONTE],
            ["Campos do RT declarados",
             "0/21 · contagem não é conformidade"],
        ],
        "aviso": ("O PDF reúne as folhas do mesmo projeto; "
                  "assinatura digital, conferência impressa, "
                  "licença, cobrança e veredito só com decisão "
                  "do dono, do RT e ART/RRT."),
        "selo": SELO}}


def fichas_primeiro_projeto():
    """Ficha rodada 51: primeiro projeto guiado (intake na
    regua de Lavras, recusa sem clamp, 5 etapas) + indice
    R51 de 39 folhas; certidao, cliente real, check/merge,
    licenca e cobranca ausentes declarados."""
    import onboarding as onb
    r = onb.resumo(onb.modelo_caso_onboarding())
    return {"primeiro-projeto": {
        "titulo": "Primeiro projeto — começo guiado",
        "tipo": "Mesmo modelo federado, lote 10 × 20 m",
        "campos": [
            ["Versão / abas",
             f"{r['versao']} · {r['abas']} abas em "
             f"{len(r['grupos'])} grupos"],
            ["Folhas no índice / escala",
             "39 folhas · ONB-01 · ONB-02 · 1:20"],
            ["Começo guiado",
             "5 etapas: terreno, uso, modelo, folhas, RT"],
            ["Regra do lote",
             "10 × 20 m só unifamiliar/popular; outro uso "
             "pede lote maior, sem encolher"],
            ["Comando",
             "um comando cria a pasta do projeto, sem rede"],
            ["Certidão / cliente real", AUSENTE_FONTE],
            ["Licença / cobrança", AUSENTE_FONTE],
            ["Campos do RT declarados",
             "0/21 · contagem não é conformidade"],
        ],
        "aviso": ("O começo guiado organiza o primeiro "
                  "projeto no mesmo modelo; certidão, "
                  "cliente real, licença, cobrança e "
                  "veredito só com decisão do dono, do RT "
                  "e ART/RRT."),
        "selo": SELO}}


def fichas_ensaio_ifc():
    """Ficha rodada 52: ensaio de prontidao do arquivo aberto
    para visualizador de terceiro (criterios com numero, falha
    geometrica nomeada) + indice R52 de 41 folhas; abertura
    externa, licenca e cobranca ausentes declarados."""
    import ensaio_ifc as ei
    r = ei.resumo(ei.modelo_caso_ensaio())
    return {"ensaio-ifc": {
        "titulo": "Ensaio IFC — prontidão do arquivo aberto",
        "tipo": "Mesmo modelo federado, lote 10 × 20 m",
        "campos": [
            ["Versão / abas",
             f"{r['versao']} · {r['abas']} abas em "
             f"{len(r['grupos'])} grupos"],
            ["Folhas no índice / escala",
             "41 folhas · ENS-01 · ENS-02 · 1:20"],
            ["Critérios do ensaio",
             f"{r['criterios_passam']} passam · contagem "
             "não é certificado"],
            ["Forma dos elementos",
             "0 sólidos para 71 elementos · falha nomeada"],
            ["Abertura em visualizador externo",
             AUSENTE_FONTE],
            ["Licença / cobrança", AUSENTE_FONTE],
            ["Campos do RT declarados",
             "0/21 · contagem não é conformidade"],
        ],
        "aviso": ("O ensaio lê o arquivo aberto e nomeia o "
                  "que falta para abrir fora; abertura "
                  "externa, licença, cobrança e veredito só "
                  "com registro do dono, do RT e ART/RRT."),
        "selo": SELO}}


def fichas_ifc_solidos():
    """Ficha rodada 53: geometria solida e tipos IFC4 (solido
    so de dimensao declarada, ausencia nomeada) + indice R53
    de 43 folhas; visualizador grafico, licenca e cobranca
    ausentes declarados."""
    import ifc_solidos as gs
    r = gs.resumo(gs.modelo_caso_solidos())
    return {"ifc-solidos": {
        "titulo": "IFC sólidos — forma dos elementos",
        "tipo": "Mesmo modelo federado, lote 10 × 20 m",
        "campos": [
            ["Versão / abas",
             f"{r['versao']} · {r['abas']} abas em "
             f"{len(r['grupos'])} grupos"],
            ["Folhas no índice / escala",
             "43 folhas · GEO-01 · GEO-02 · 1:20"],
            ["Critérios do ensaio",
             f"{r['criterios_passam']} passam · contagem "
             "não é certificado"],
            ["Forma dos elementos",
             f"{r['solidos_extrudados']} sólidos em "
             f"{r['elementos_com_solido']} elementos · "
             f"{r['elementos_tipados']} tipados"],
            ["Volume dos sólidos",
             "26,54 m³ conferido no arquivo aberto"],
            ["Visualizador gráfico externo", AUSENTE_FONTE],
            ["Licença / cobrança", AUSENTE_FONTE],
            ["Campos do RT declarados",
             "0/21 · contagem não é conformidade"],
        ],
        "aviso": ("Sólido só onde a dimensão já existe no "
                  "modelo; espessura, seção, posição, "
                  "licença, cobrança e veredito só com "
                  "declaração do RT e ART/RRT."),
        "selo": SELO}}
