#!/usr/bin/env python3
"""Topos aprofundado (rodada 20; nome proposto, dono confirma):
terreno em declive, KML do usuario, curvas de nivel das cotas
declaradas, secoes, talude em bancadas, estrada por trechos,
escada de declive com patamares, plato corte/aterro em grade,
valeta de drenagem, muro de arrimo como familia federada e vista
aerea em desenho proprio exportavel.

Limites: coordenada de KML nao prova divisa nem cota legal; curva
interpolada das cotas declaradas nao e levantamento; estabilidade
de talude e contencao sao do RT/geotecnia. Google Earth so
referencia e link oficial, nenhuma imagem/textura embutida e nada
comercial sai de captura do Google. OSM ODbL com atribuicao.
Fotogrametria: base sao os sensores do celular e a trena (regra
petrea 19-20/12/2026); sem captura declarada, ausencia.
"""
from __future__ import annotations
import math
import xml.etree.ElementTree as ET
from comum import ATRIBUICAO_OSM, N, SELO, _aus, _max, _min, _pos, _r

MOD = "topos_terreno"

def _local(tag):
    return tag.rsplit("}", 1)[-1]

def kml_importar(texto_kml):
    """Le Placemark com Polygon/LineString/Point/MultiGeometry e
    ExtendedData de KML trazido pelo usuario. Sem rede, sem Google.
    Acusa KML invalido, coordenada fora de faixa e anel nao fechado."""
    try:
        raiz = ET.fromstring(texto_kml)
    except ET.ParseError as e:
        raise ValueError(f"KML invalido: {e}")
    feicoes, avisos = [], []
    for pm in raiz.iter():
        if _local(pm.tag) != "Placemark":
            continue
        nome, dados = "", {}
        for el in pm.iter():
            t = _local(el.tag)
            if t == "name" and el.text and not nome:
                nome = el.text.strip()
            if t == "Data" and el.get("name"):
                for v in el:
                    if _local(v.tag) == "value":
                        dados[el.get("name")] = (v.text or "").strip()
        for geom in pm.iter():
            tipo = _local(geom.tag)
            if tipo not in ("Polygon", "LineString", "Point"):
                continue
            for el in geom.iter():
                if _local(el.tag) != "coordinates" or not el.text:
                    continue
                pts = []
                for tok in el.text.split():
                    p = tok.split(",")
                    if len(p) < 2:
                        raise ValueError(f"coordenada KML malformada: {tok}")
                    lon, lat = float(p[0]), float(p[1])
                    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                        raise ValueError(f"coordenada fora de faixa: {tok}")
                    alt = float(p[2]) if len(p) > 2 and p[2] else None
                    pts.append((lon, lat, alt))
                fechado = None
                if tipo == "Polygon":
                    fechado = len(pts) >= 4 and pts[0][:2] == pts[-1][:2]
                    if not fechado:
                        avisos.append(f"{nome or tipo}: anel nao fechado "
                                      "no arquivo, nao foi fechado no papel")
                feicoes.append({"nome": nome, "tipo": tipo,
                                "pontos_lonlatalt": pts,
                                "anel_fechado": fechado, "dados": dados})
    return _r(MOD, "kml_importar", N["topos"],
              ["arquivo KML do usuario lido localmente; coordenada nao "
               "prova divisa nem cota legal"],
              len(feicoes), "feicoes",
              detalhes={"feicoes": [{"nome": f["nome"], "tipo": f["tipo"],
                                     "n_pontos": len(f["pontos_lonlatalt"]),
                                     "anel_fechado": f["anel_fechado"],
                                     "dados": f["dados"]}
                                    for f in feicoes],
                        "avisos": avisos, "_pontos": feicoes})

def _proj(anel_lonlat, lat_ref):
    kx = 111320 * math.cos(math.radians(lat_ref)); ky = 110540
    return [(lon * kx, lat * ky) for lon, lat in anel_lonlat]

def area_perimetro(anel_lonlat, lat_ref_graus):
    pts = _proj(anel_lonlat, lat_ref_graus)
    soma = sum(x1 * y2 - x2 * y1
               for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))
    per = sum(math.hypot(x2 - x1, y2 - y1)
              for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))
    return _r(MOD, "area_perimetro", N["topos"],
              ["projecao local declarada sobre o anel trazido; area "
               "legal e do levantamento/RT"],
              round(abs(soma) / 2, 3), "m2",
              detalhes={"perimetro_m": round(per, 3),
                        "orientacao": "antihoraria" if soma > 0 else "horaria"})

def declividade(desnivel_m, distancia_horizontal_m, maxima_rt=None):
    _pos("distancia", distancia_horizontal_m)
    v = round(desnivel_m / distancia_horizontal_m, 4)
    return _max(MOD, "declividade", N["topos"], v, "fracao (m/m)",
                maxima_rt,
                ["declividade = desnivel/distancia declarados; limite "
                 "de uso e campo do RT"],
                {"porcentagem": round(v * 100, 2),
                 "graus": round(math.degrees(math.atan(v)), 3)})

def curvas_nivel(pontos_cotados, equidistancia_m=None, grade=21):
    """Curvas das cotas declaradas por interpolacao IDW declarada
    sobre grade; e leitura do dado trazido, nao levantamento.
    pontos_cotados: [(x_m, y_m, cota_m)]. Sem equidistancia do RT,
    ausencia declarada."""
    if equidistancia_m is None:
        return _aus(MOD, "curvas_nivel", N["topos"],
                    "equidistancia das curvas (RT/topografo)", "curvas")
    if len(pontos_cotados) < 3:
        raise ValueError("curvas pedem ao menos 3 pontos cotados")
    cotas = [p[2] for p in pontos_cotados]
    lo = math.ceil(min(cotas) / equidistancia_m) * equidistancia_m
    if lo <= min(cotas):
        lo += equidistancia_m
    niveis = []
    c = lo
    while c < max(cotas):
        niveis.append(round(c, 3)); c += equidistancia_m
    xs = [p[0] for p in pontos_cotados]; ys = [p[1] for p in pontos_cotados]
    def cota_idw(x, y):
        num = den = 0.0
        for px, py, pc in pontos_cotados:
            d2 = (x - px) ** 2 + (y - py) ** 2
            if d2 < 1e-9:
                return pc
            w = 1.0 / d2; num += w * pc; den += w
        return num / den
    celulas_por_curva = {n: 0 for n in niveis}
    for i in range(grade - 1):
        for j in range(grade - 1):
            x0 = min(xs) + (max(xs) - min(xs)) * i / (grade - 1)
            x1 = min(xs) + (max(xs) - min(xs)) * (i + 1) / (grade - 1)
            y0 = min(ys) + (max(ys) - min(ys)) * j / (grade - 1)
            y1 = min(ys) + (max(ys) - min(ys)) * (j + 1) / (grade - 1)
            vals = [cota_idw(x0, y0), cota_idw(x1, y0),
                    cota_idw(x1, y1), cota_idw(x0, y1)]
            for n in niveis:
                if min(vals) <= n <= max(vals):
                    celulas_por_curva[n] += 1
    return _r(MOD, "curvas_nivel", N["topos"],
              ["interpolacao IDW declarada das cotas trazidas; curva "
               "nao substitui levantamento do RT/topografo"],
              len(niveis), "curvas",
              detalhes={"niveis_m": niveis,
                        "celulas_cruzadas_por_curva": celulas_por_curva,
                        "equidistancia_m": equidistancia_m,
                        "grade": grade})

def secao_perfil(pontos_xy_cota):
    """Perfil longitudinal dos pontos declarados: distancia
    acumulada, declividade por trecho e trecho mais ingreme."""
    trechos, acum = [], 0.0
    for (x1, y1, c1), (x2, y2, c2) in zip(pontos_xy_cota,
                                          pontos_xy_cota[1:]):
        d = math.hypot(x2 - x1, y2 - y1); acum += d
        trechos.append({"distancia_m": round(d, 3),
                        "acumulada_m": round(acum, 3),
                        "desnivel_m": round(c2 - c1, 3),
                        "declividade": round((c2 - c1) / d, 4) if d else None})
    pior = max(trechos, key=lambda t: abs(t["declividade"] or 0))
    return _r(MOD, "secao_perfil", N["topos"],
              ["perfil dos pontos declarados; secao executiva e do RT"],
              round(acum, 3), "m de perfil",
              detalhes={"trechos": trechos,
                        "trecho_mais_ingreme": pior})

def talude_bancadas(desnivel_m, relacao_hv_rt=None, altura_bancada_rt=None,
                    largura_berma_rt=None):
    """Talude em bancadas: projecao total e bermas pela relacao H:V
    e altura de bancada do RT. Estabilidade nunca do desenho."""
    if relacao_hv_rt is None or altura_bancada_rt is None:
        return _aus(MOD, "talude_bancadas", N["talude"],
                    "relacao H:V e altura de bancada (RT/geotecnia)",
                    "bancadas", valor=desnivel_m)
    n = math.ceil(desnivel_m / altura_bancada_rt)
    berma = largura_berma_rt or 0.0
    projecao = desnivel_m * relacao_hv_rt + max(0, n - 1) * berma
    return _r(MOD, "talude_bancadas", N["talude"],
              ["geometria declarada; estabilidade, drenagem e "
               "contencao sao campo do RT/geotecnia"],
              n, "bancadas",
              detalhes={"projecao_horizontal_m": round(projecao, 3),
                        "altura_real_bancada_m": round(desnivel_m / n, 3),
                        "bermas": n - 1, "largura_berma_m": berma,
                        "berma_ausente": largura_berma_rt is None})

def talude_relacao_hv(desnivel_m, projecao_horizontal_m,
                      minima_h_por_v_rt=None):
    _pos("desnivel", desnivel_m)
    return _min(MOD, "talude_relacao_hv", N["talude"],
                round(projecao_horizontal_m / desnivel_m, 4), "H por 1V",
                minima_h_por_v_rt,
                ["geometria declarada; estabilidade e do RT/geotecnia"])

def estrada_trechos(trechos, largura_m, inclinacao_maxima_rt=None):
    """Estrada interna por trechos [(comprimento_m, desnivel_m)]:
    area, declividade de cada trecho e trechos acima do limite do
    RT nomeados, nunca suavizados no papel."""
    area = sum(c for c, _ in trechos) * largura_m
    det_trechos = [{"comprimento_m": c, "desnivel_m": d,
                    "declividade": round(d / c, 4),
                    "acima_do_limite_rt": (inclinacao_maxima_rt is not None
                                           and abs(d / c) > inclinacao_maxima_rt)}
                   for c, d in trechos]
    acima = [i for i, t in enumerate(det_trechos) if t["acima_do_limite_rt"]]
    det = {"trechos": det_trechos, "trechos_acima_do_limite": acima,
           "comprimento_total_m": round(sum(c for c, _ in trechos), 3)}
    if inclinacao_maxima_rt is None:
        return _aus(MOD, "estrada_trechos", N["topos"],
                    "inclinacao maxima da via (RT/municipio)", "m2",
                    valor=round(area, 3), detalhes=det)
    return _r(MOD, "estrada_trechos", N["topos"],
              ["via interna declarada; diretriz viaria e campo do "
               "RT/municipio; trecho ingreme fica nomeado"],
              round(area, 3), "m2", limite=inclinacao_maxima_rt,
              estado="acima_do_limite_rt" if acima else "dentro_do_limite_rt",
              limite_fonte="campo do RT (ficticio no caso)", detalhes=det)

def escada_declive(desnivel_m, espelho_alvo_rt=None, piso_m_rt=None,
                   degraus_por_lance_rt=None, largura_m=None):
    """Escada de terreno: degraus, lances, patamares e comprimento
    horizontal total. Guarda, drenagem e piso tatil sao do RT."""
    if espelho_alvo_rt is None or piso_m_rt is None:
        return _aus(MOD, "escada_declive", N["acess"] + "; " + N["topos"],
                    "espelho alvo e piso (RT)", "degraus", valor=desnivel_m)
    degraus = math.ceil(desnivel_m / espelho_alvo_rt)
    por_lance = degraus_por_lance_rt or degraus
    lances = math.ceil(degraus / por_lance)
    patamares = lances - 1
    comprimento = degraus * piso_m_rt + patamares * (largura_m or 1.0)
    return _r(MOD, "escada_declive", N["acess"] + "; " + N["topos"],
              ["degraus = teto(desnivel/espelho do RT); patamar de "
               "largura declarada; guarda e drenagem sao do RT"],
              degraus, "degraus",
              detalhes={"espelho_real_m": round(desnivel_m / degraus, 4),
                        "lances": lances, "patamares": patamares,
                        "comprimento_horizontal_m": round(comprimento, 3),
                        "conforto_2e_mais_p_m": round(
                            2 * desnivel_m / degraus + piso_m_rt, 4)})

def plato_corte_aterro(grade_cotas, cota_plato_m, celula_m):
    """Corte/aterro em grade declarada: cada celula entra como
    prisma (cota media dos 4 cantos - plato). Empolamento, destino
    e compactacao sao campo do RT."""
    corte = aterro = 0.0
    linhas, colunas = len(grade_cotas), len(grade_cotas[0])
    for i in range(linhas - 1):
        for j in range(colunas - 1):
            media = (grade_cotas[i][j] + grade_cotas[i + 1][j]
                     + grade_cotas[i][j + 1] + grade_cotas[i + 1][j + 1]) / 4
            vol = (media - cota_plato_m) * celula_m * celula_m
            if vol > 0:
                corte += vol
            else:
                aterro += -vol
    return _r(MOD, "plato_corte_aterro", N["topos"],
              ["prismas da grade declarada; secoes executivas, "
               "empolamento e destino sao campo do RT"],
              round(corte, 3), "m3 de corte",
              detalhes={"aterro_m3": round(aterro, 3),
                        "saldo_m3": round(corte - aterro, 3),
                        "celulas": (linhas - 1) * (colunas - 1)})

def valeta_drenagem(area_contribuicao_m2, intensidade_mm_h=None,
                    intensidade_fonte=None, coeficiente_rt=None):
    """Metodo racional Q = C*i*A; intensidade so com fonte e data
    declaradas, coeficiente campo do RT."""
    if intensidade_mm_h is None or not intensidade_fonte or coeficiente_rt is None:
        return _aus(MOD, "valeta_drenagem", N["drenagem"],
                    "intensidade de chuva com fonte e coeficiente (RT)",
                    "L/s", valor=area_contribuicao_m2)
    q_ls = coeficiente_rt * intensidade_mm_h * area_contribuicao_m2 / 3600
    return _r(MOD, "valeta_drenagem", N["drenagem"],
              ["metodo racional declarado; dimensionamento da valeta "
               "e campo do RT"],
              round(q_ls, 3), "L/s",
              detalhes={"intensidade_fonte": intensidade_fonte})

def muro_arrimo_familia(comprimento_m, altura_m, espessura_m_rt=None):
    """Muro de arrimo como familia federada: quantidade de parede
    para o Saturno; espessura, fundacao e drenagem sao do RT."""
    area = comprimento_m * altura_m
    det = {"area_parede_m2": round(area, 3),
           "volume_m3": (round(area * espessura_m_rt, 3)
                         if espessura_m_rt else None),
           "quantidade_para_saturno": f"{round(area, 3)} m2 de muro",
           "preco": "ausencia_declarada sem fonte e data"}
    if espessura_m_rt is None:
        return _aus(MOD, "muro_arrimo_familia", N["talude"],
                    "espessura e fundacao do muro (RT/geotecnia)", "m2",
                    valor=round(area, 3), detalhes=det)
    return _r(MOD, "muro_arrimo_familia", N["talude"],
              ["quantidade declarada; calculo e campo do RT/geotecnia"],
              round(area, 3), "m2", detalhes=det)

def ficha_fotogrametria(captura_declarada=None):
    if not captura_declarada:
        return _aus(MOD, "ficha_fotogrametria", N["topos"],
                    "captura declarada (aparelho, sensores, trena, "
                    "pontos de controle)", "ficha")
    return _r(MOD, "ficha_fotogrametria", N["topos"],
              ["base sao os sensores do celular e a trena; modelo sem "
               "ponto de controle nao e levantamento"],
              captura_declarada.get("n_fotos", 0), "fotos declaradas",
              detalhes=dict(captura_declarada))

def link_google_earth(lat, lon):
    return _r(MOD, "link_google_earth", N["topos"],
              ["referencia/link oficial; textura ou captura do Google "
               "nao entra em peca comercial"],
              f"https://earth.google.com/web/@{lat},{lon},1000a,1000d,35y,0h,0t,0r",
              "link oficial")

def vista_aerea_svg(anel_xy_m, curvas_xy=None, estrada_xy=None,
                    escada_xy=None, elementos=None,
                    titulo="Vista aerea do terreno"):
    """Desenho proprio exportavel dos dados declarados: divisa,
    curvas, estrada, escada e elementos. Nenhuma imagem do Google."""
    xs = [p[0] for p in anel_xy_m]; ys = [p[1] for p in anel_xy_m]
    w = max(xs) - min(xs) or 1; h = max(ys) - min(ys) or 1
    esc = 600 / max(w, h)
    def px(x, y):
        return (50 + (x - min(xs)) * esc, 50 + (max(ys) - y) * esc)
    pontos = " ".join(f"{px(x, y)[0]:.1f},{px(x, y)[1]:.1f}"
                      for x, y in anel_xy_m)
    partes = [f'<polygon points="{pontos}" fill="#dfe5d2" '
              'stroke="#173528" stroke-width="3"/>']
    for curva in curvas_xy or []:
        pts = " ".join(f"{px(x, y)[0]:.1f},{px(x, y)[1]:.1f}"
                       for x, y in curva["pontos"])
        partes.append(f'<polyline points="{pts}" fill="none" '
                      'stroke="#8a7a52" stroke-width="1.5"/>'
                      f'<text x="{px(*curva["pontos"][0])[0]:.0f}" '
                      f'y="{px(*curva["pontos"][0])[1] - 4:.0f}" '
                      f'font-size="11">{curva["rotulo"]}</text>')
    for linha, cor, rotulo in ((estrada_xy, "#6b5a43", "Estrada"),
                               (escada_xy, "#a34d2d", "Escada do declive")):
        if linha:
            pts = " ".join(f"{px(x, y)[0]:.1f},{px(x, y)[1]:.1f}"
                           for x, y in linha)
            partes.append(f'<polyline points="{pts}" fill="none" '
                          f'stroke="{cor}" stroke-width="7" '
                          'stroke-linecap="round" opacity="0.75"/>'
                          f'<text x="{px(*linha[0])[0] + 8:.0f}" '
                          f'y="{px(*linha[0])[1]:.0f}" '
                          f'font-size="12">{rotulo}</text>')
    for e in elementos or []:
        cx, cy = px(e["x"], e["y"])
        cor = {"arvore": "#2e6b4f", "casa": "#8a5a33",
               "agua": "#3a6ea5"}.get(e["tipo"], "#555")
        partes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="10" '
                      f'fill="{cor}"/><text x="{cx + 13:.1f}" '
                      f'y="{cy + 4:.1f}" font-size="13">{e["rotulo"]}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 620">'
            '<rect width="720" height="620" fill="#f4efe3"/>'
            f'<text x="50" y="32" font-size="19" fill="#173528">'
            f'{titulo} (desenho proprio, anteprojeto)</text>'
            + "".join(partes) +
            f'<text x="50" y="596" font-size="12" fill="#33413a">'
            f'Dados declarados do projeto e do arquivo do usuario. '
            f'Mapa: {ATRIBUICAO_OSM}. Google Earth so referencia/link '
            f'oficial, sem imagem embutida. Executivo so com RT e '
            f'ART/RRT.</text></svg>')

FUNCOES_TOPOS = [kml_importar, area_perimetro, declividade,
                 curvas_nivel, secao_perfil, talude_bancadas,
                 talude_relacao_hv, estrada_trechos, escada_declive,
                 plato_corte_aterro, valeta_drenagem,
                 muro_arrimo_familia, ficha_fotogrametria,
                 link_google_earth]
