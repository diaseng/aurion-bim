#!/usr/bin/env python3
"""Vagas numeradas + vias/rebaixamento cotados — Aurion BIM, atrás da tela.

Fecha os itens PAS-05/PAS-06 do checklist DAP Lavras (27/12): o modelo
golden não declarava vagas, via nem rebaixamento de guia.

FONTES (consultadas 27/12/2026; confirmar no texto consolidado/certidão):
- LC 425/2021, Código de Obras de Lavras (SAPL/Câmara): o PAS exige
  "indicação das vias e rebaixamento de guia de passeio, devidamente
  cotadas" e "demarcação das vagas de garagens e estacionamentos, com as
  dimensões e respectivas numerações".
- LC 156/2008 (zoneamento), Seção IV, arts. 39-40 + Anexos IV/V/VI, texto
  consultado em cópia do documento da Assessoria Jurídica da Prefeitura
  (hospedagem secundária; vigência/consolidação a confirmar na certidão):
  * Art. 39 caput: edificações dispõem de estacionamento nas dimensões
    mínimas dos Anexos IV/V/VI. **§1º: não se aplicam ao residencial
    unifamiliar** — o golden é isento da exigência; vaga nele é premissa
    de projeto/mercado, não obrigação localizada.
  * Anexo IV: residencial uni/multi = 1 vaga/unidade (qualquer via);
    não residencial = 1/50 m² de área líquida (ligação regional/arterial,
    zona central, coletora) ou 1/100 m² (local); misto = soma das partes.
    O Anexo IV não traz "ou fração" no trecho localizado: fração contada
    como vaga inteira é PREMISSA declarada deste módulo (fail-closed).
  * Anexo V (parâmetros especiais) — só linhas legíveis sem ambiguidade
    foram transcritas: shopping center 1/25 m² ou fração; mercado/
    supermercado/hipermercado 1/35 m² ou fração; campus universitário/
    escola superior/curso pré-vestibular 1/10 m² ou fração. Demais linhas
    (hospital, estádio, sacolões, hotéis, carga/descarga) NÃO transcritas:
    tabela com OCR ambíguo — ausência declarada, RT confirma no oficial.
  * Anexo VI: faixa de acumulação por área de estacionamento
    (≤1000 m²: 5 m×1; 1001-2000: 10×1; 2001-5000: 20×1; 5001-10000:
    15×2; >10000: 25×2). Art. 39 §2º: pista de acumulação interna p/
    não residencial/misto com >60 vagas, estacionamento público e
    edifício-garagem.
  * Art. 40: rampa de acesso ≤0,50 m e perpendicular ao alinhamento;
    acesso em esquina ≥5 m do meio-fio da via transversal; rebaixamento
    máximo 4,80 m p/ cada 10 m de testada (leitura proporcional declarada
    p/ testada ≠ múltiplo de 10); distância mínima entre dois acessos
    5,20 m; vaga mínima 2,30×4,50 m; corredor de circulação mínimo
    3,00/3,50/5,00 m p/ vagas a 30°/45°/90°. Ângulo fora dessa tabela:
    sem parâmetro localizado — não avaliar, bloqueia.
  * LC 377/2018 (altera a LC 156/2008), art. 40 VIII: vaga bloqueada só
    computa se (a) não residencial com manobrista constando em planta ou
    (b) residencial com bloqueante e bloqueada da mesma unidade.
- LC 156/2008 Anexo III (LC 377/2018), regra pétrea: 200 m²/10 m só
  residencial popular/unifamiliar; multifamiliar/misto/econômico local
  300 m²/12 m; hotelaria 1.000 m²/20 m. Lote-base 10x20.

Honestidade por desenho:
- Geometria é conferida no retângulo do lote: vaga dentro do lote, sem
  invadir a projeção declarada da edificação nem outra vaga. O golden
  reprova de propósito: vaga perpendicular de 5,00 m não cabe no recuo
  frontal-premissa de 3,00 m sem invadir a projeção 8x12 — o ensaio
  nomeia o conflito em vez de desenhar vaga que não existe.
- Via sem classificação declarada (golden sem endereço): não residencial
  fica "sem classificação — não avaliar" e bloqueia; nunca se presume
  via local p/ exigir menos.
- RT vazio 0/21, caixa prefeitura vazia NÃO APROVADO, SINAPI 0/147 sem
  preço. Software é ferramenta; veredito é do RT e da autoridade.
"""
import hashlib, json, math

MINIMOS = {
    "residencial_unifamiliar": (200, 10), "residencial_popular": (200, 10),
    "multifamiliar": (300, 12), "misto": (300, 12),
    "economico_local": (300, 12), "hotelaria": (1000, 20),
}
VIAS = {"ligacao_regional", "arterial", "zona_central", "coletora", "local"}
VIAS_50 = {"ligacao_regional", "arterial", "zona_central", "coletora"}
ESPECIAIS = {  # Anexo V, só linhas legíveis (m² de área líquida por vaga)
    "shopping_center": 25, "mercado_supermercado_hipermercado": 35,
    "campus_escola_superior_prevestibular": 10,
}
CORREDOR = {30: 3.00, 45: 3.50, 90: 5.00}  # art. 40 VII
VAGA_MIN = (2.30, 4.50)                     # art. 40 VI
REBAIX_POR_10M = 4.80                       # art. 40 IV


def golden_case():
    """Golden 10x20 das pranchas/DAP + vaga/via declaradas como premissa."""
    return {
        "titulo": "Residência unifamiliar — golden case de teste (sem cliente)",
        "uso": "residencial_unifamiliar", "municipio": "Lavras/MG",
        "lote": {"frente_m": 10.0, "fundo_m": 20.0},
        "edificacao": {"largura_m": 8.0, "profundidade_m": 12.0, "pavimentos": 1,
                       "recuo_frontal_m": 3.0, "recuo_lateral_esq_m": 1.0},
        "unidades_residenciais": 1, "area_liquida_nao_residencial_m2": 0.0,
        "atividade_especial": None,
        # Premissas de ensaio declaradas (golden sem endereço real):
        "via": {"classificacao": "local", "esquina": False,
                "fonte": "premissa de ensaio declarada — via real aguarda "
                         "certidão/levantamento do lote concreto"},
        "vagas": [
            {"numero": "V-01", "largura_m": 2.50, "comprimento_m": 5.00,
             "angulo_graus": 90, "x_m": 0.50, "y_m": 0.0,
             "unidade": "unica", "bloqueada_por": None},
        ],
        "acessos": [
            {"rebaixamento_m": 3.00, "rampa_m": 0.50, "perpendicular": True,
             "distancia_esquina_m": None, "posicao_testada_m": 1.75},
        ],
        "corredor_circulacao_m": None,  # acesso direto da via (premissa)
        "manobrista_declarado_em_planta": False,
        "rt": {"nome": "", "registro_crea_cau": "", "art_rrt": "",
               "assinatura": "", "assinados": "0/21"},
        "prefeitura": {"protocolo": "", "dap": "", "aprovacao": "",
                       "status": "aguardando protocolo/aprovação — NÃO APROVADO"},
        "projetista": "Cleber Dias (projetista — não é o RT)",
        "data": "27/12/2026", "revisao": "R00",
    }


def hash_modelo(m):
    canon = json.dumps(m, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode()).hexdigest()


def _ret(v):
    """Retângulo da vaga no lote (x da divisa esquerda, y do alinhamento)."""
    if v["angulo_graus"] == 90:
        return (v["x_m"], v["y_m"], v["x_m"] + v["largura_m"],
                v["y_m"] + v["comprimento_m"])
    return None  # geometria só p/ 90°; outro ângulo = não conferida aqui


def _sobreposicao(a, b):
    dx = min(a[2], b[2]) - max(a[0], b[0])
    dy = min(a[3], b[3]) - max(a[1], b[1])
    return round(dx * dy, 4) if dx > 0 and dy > 0 else 0.0


def recusas(m):
    """Erros duros (sem clamp). Vazia = modelo internamente coerente."""
    e = []
    if m.get("uso") not in MINIMOS:
        return [f"uso desconhecido: {m.get('uso')!r} (sem mínimo na tabela declarada)"]
    amin, fmin = MINIMOS[m["uso"]]
    lote = m["lote"]["frente_m"] * m["lote"]["fundo_m"]
    if lote < amin or m["lote"]["frente_m"] < fmin:
        e.append(f"lote {lote:.0f} m²/frente {m['lote']['frente_m']:.0f} m abaixo do "
                 f"mínimo {amin} m²/{fmin} m p/ {m['uso']} (LC 156/2008 Anexo III) "
                 "— remembrar ou trocar o uso")
    if not isinstance(m.get("unidades_residenciais"), int) or \
            m["unidades_residenciais"] < 0:
        e.append("unidades_residenciais deve ser inteiro >= 0 declarado")
    if (m.get("area_liquida_nao_residencial_m2") or 0) < 0:
        e.append("área líquida não residencial negativa")
    if m.get("atividade_especial") not in (None, *ESPECIAIS):
        e.append(f"atividade especial {m.get('atividade_especial')!r} sem linha "
                 "transcrita do Anexo V — RT confirma no texto oficial")
    via = (m.get("via") or {}).get("classificacao")
    if via is not None and via not in VIAS:
        e.append(f"classificação de via {via!r} desconhecida (Anexo VIII/certidao)")
    numeros = [v.get("numero") for v in m.get("vagas", [])]
    if len(set(numeros)) != len(numeros) or any(not n for n in numeros):
        e.append("vaga sem numeração ou número duplicado (PAS-06 exige numerar)")
    for v in m.get("vagas", []):
        rot = f"vaga {v.get('numero')!r}"
        if not (v.get("largura_m") or 0) > 0 or not (v.get("comprimento_m") or 0) > 0:
            e.append(f"{rot}: largura/comprimento devem ser > 0 (sem clamp)")
        if v.get("x_m") is None or v.get("y_m") is None:
            e.append(f"{rot}: posição no lote não declarada — geometria não confere")
        if any(k in v for k in ("preco", "preco_sinapi", "custo")):
            e.append(f"{rot}: preço no pacote recusado (SINAPI confirmado 0/147; "
                     "candidato não precifica)")
    for a in m.get("acessos", []):
        if not (a.get("rebaixamento_m") or 0) > 0:
            e.append("acesso: rebaixamento deve ser > 0 cotado (PAS-05)")
        if a["rebaixamento_m"] > m["lote"]["frente_m"]:
            e.append("acesso: rebaixamento maior que a testada do lote")
    if any(m["rt"][k] for k in ("nome", "registro_crea_cau", "art_rrt", "assinatura")):
        e.append("RT preenchido no modelo: só o profissional habilitado assina (0/21)")
    if any(m["prefeitura"][k] for k in ("protocolo", "dap", "aprovacao")):
        e.append("campo da prefeitura preenchido sem ato real da autoridade")
    if "NÃO APROVADO" not in m["prefeitura"]["status"]:
        e.append("status deve declarar NÃO APROVADO até o DAP real")
    return e


def vagas_exigidas(m):
    """Anexo IV/V + art. 39. Retorna (exigidas|None, notas). None = não avaliar."""
    notas = []
    if m["uso"] in ("residencial_unifamiliar", "residencial_popular"):
        notas.append("residencial unifamiliar/popular: art. 39 §1º da LC 156/2008 "
                     "dispensa as exigências do caput (Anexos IV/V/VI) — vaga "
                     "declarada é premissa de projeto, não obrigação localizada; "
                     "Anexo IV traria 1 vaga/unidade se o caput se aplicasse")
        return 0, notas
    exigidas = 0
    if m["uso"] in ("multifamiliar", "misto"):
        exigidas += m["unidades_residenciais"]  # 1/unidade, qualquer via
        notas.append(f"parte residencial: {m['unidades_residenciais']} unidade(s) "
                     "x 1 vaga (Anexo IV)")
    area_nr = m.get("area_liquida_nao_residencial_m2") or 0
    if m["uso"] in ("misto", "economico_local", "hotelaria") or area_nr > 0:
        if m.get("atividade_especial"):
            por = ESPECIAIS[m["atividade_especial"]]
            n = math.ceil(area_nr / por) if area_nr else 0
            exigidas += n
            notas.append(f"atividade especial {m['atividade_especial']}: 1 vaga/"
                         f"{por} m² ou fração (Anexo V) = {n}")
        elif area_nr > 0:
            via = (m.get("via") or {}).get("classificacao")
            if via is None:
                notas.append("via sem classificação declarada: divisor do Anexo IV "
                             "(50 ou 100 m²) não pode ser escolhido — não avaliar")
                return None, notas
            por = 50 if via in VIAS_50 else 100
            n = math.ceil(area_nr / por)
            exigidas += n
            notas.append(f"parte não residencial: {area_nr:.2f} m² líquidos / "
                         f"{por} m² (via {via}, Anexo IV) = {n} "
                         "(fração como vaga inteira = premissa declarada; "
                         "Anexo IV não traz 'ou fração' no trecho localizado)")
    return exigidas, notas


def avaliar(m):
    """Quadro PAS-05/06: exigidas x computáveis x geometria x acessos."""
    exigidas, notas = vagas_exigidas(m)
    ed = m["edificacao"]
    proj = (ed["recuo_lateral_esq_m"], ed["recuo_frontal_m"],
            ed["recuo_lateral_esq_m"] + ed["largura_m"],
            ed["recuo_frontal_m"] + ed["profundidade_m"])
    linhas, computaveis = [], 0
    rets = {}
    for v in m.get("vagas", []):
        problemas = []
        if v["largura_m"] < VAGA_MIN[0] or v["comprimento_m"] < VAGA_MIN[1]:
            problemas.append(f"abaixo do mínimo art. 40 VI "
                             f"({VAGA_MIN[0]:.2f}x{VAGA_MIN[1]:.2f} m)")
        ang = v.get("angulo_graus")
        if ang not in CORREDOR:
            problemas.append(f"ângulo {ang}° sem parâmetro de corredor localizado "
                             "(art. 40 VII só 30/45/90°) — não avaliar")
        elif m.get("corredor_circulacao_m") is not None and \
                m["corredor_circulacao_m"] < CORREDOR[ang]:
            problemas.append(f"corredor {m['corredor_circulacao_m']:.2f} m < "
                             f"{CORREDOR[ang]:.2f} m p/ {ang}° (art. 40 VII)")
        ret = _ret(v)
        if ret is None:
            problemas.append("geometria no lote só conferida p/ vaga a 90° neste "
                             "módulo — posição a conferir pelo RT")
        else:
            rets[v["numero"]] = ret
            if ret[0] < 0 or ret[1] < 0 or ret[2] > m["lote"]["frente_m"] or \
                    ret[3] > m["lote"]["fundo_m"]:
                problemas.append("vaga sai do retângulo do lote declarado")
            ov = _sobreposicao(ret, proj)
            if ov > 0:
                problemas.append(f"invade a projeção declarada da edificação em "
                                 f"{ov:.2f} m² (comprimento {v['comprimento_m']:.2f} m "
                                 f"> recuo frontal-premissa {ed['recuo_frontal_m']:.2f} m "
                                 "na posição declarada)")
        bloqueante = v.get("bloqueada_por")
        if bloqueante:
            outra = next((x for x in m["vagas"] if x["numero"] == bloqueante), None)
            residencial = m["uso"] in ("residencial_unifamiliar",
                                       "residencial_popular", "multifamiliar")
            if residencial and outra and outra.get("unidade") == v.get("unidade"):
                notas.append(f"vaga {v['numero']} bloqueada pela {bloqueante}, mesma "
                             "unidade: computa (LC 377/2018, art. 40 VIII-b)")
            elif not residencial and m.get("manobrista_declarado_em_planta"):
                notas.append(f"vaga {v['numero']} bloqueada c/ manobrista declarado "
                             "em planta: computa (art. 40 VIII-a)")
            else:
                problemas.append("vaga bloqueada sem condição do art. 40 VIII "
                                 "(mesma unidade residencial ou manobrista em "
                                 "planta) — não computa")
        computa = not problemas
        computaveis += 1 if computa else 0
        linhas.append({"numero": v["numero"],
                       "dimensoes_m": f"{v['largura_m']:.2f}x{v['comprimento_m']:.2f}",
                       "angulo_graus": ang, "computa": computa,
                       "problemas": problemas})
    nums = list(rets)
    for i, a in enumerate(nums):
        for b in nums[i + 1:]:
            ov = _sobreposicao(rets[a], rets[b])
            if ov > 0:
                for l in linhas:
                    if l["numero"] in (a, b):
                        l["problemas"].append(f"sobrepõe a vaga "
                                              f"{b if l['numero'] == a else a} "
                                              f"em {ov:.2f} m²")
                        if l["computa"]:
                            l["computa"] = False
                            computaveis -= 1
    # Acessos / rebaixamento (PAS-05 + art. 40 I/II/IV/V)
    acessos, problemas_acesso = [], []
    teto_rebaix = REBAIX_POR_10M * m["lote"]["frente_m"] / 10.0
    total_rebaix = sum(a["rebaixamento_m"] for a in m.get("acessos", []))
    if total_rebaix > teto_rebaix + 1e-9:
        problemas_acesso.append(
            f"rebaixamento total {total_rebaix:.2f} m > teto {teto_rebaix:.2f} m "
            f"(4,80 m/10 m de testada, art. 40 IV; leitura proporcional declarada)")
    for a in m.get("acessos", []):
        if (a.get("rampa_m") or 0) > 0.50:
            problemas_acesso.append(f"rampa {a['rampa_m']:.2f} m > 0,50 m (art. 40 I)")
        if a.get("perpendicular") is not True:
            problemas_acesso.append("rampa não declarada perpendicular ao "
                                    "alinhamento (art. 40 I)")
        if (m.get("via") or {}).get("esquina"):
            d = a.get("distancia_esquina_m")
            if d is None or d < 5.0:
                problemas_acesso.append("lote de esquina: acesso a menos de 5 m do "
                                        "meio-fio transversal ou distância não "
                                        "declarada (art. 40 II)")
        acessos.append({"rebaixamento_m": a["rebaixamento_m"],
                        "rampa_m": a.get("rampa_m"),
                        "posicao_testada_m": a.get("posicao_testada_m")})
    pos = sorted(a["posicao_testada_m"] for a in m.get("acessos", [])
                 if a.get("posicao_testada_m") is not None)
    for x, y in zip(pos, pos[1:]):
        if y - x < 5.20:
            problemas_acesso.append(f"acessos a {y - x:.2f} m um do outro < 5,20 m "
                                    "(art. 40 V)")
    if m.get("vagas") and not m.get("acessos"):
        problemas_acesso.append("vaga declarada sem acesso/rebaixamento cotado "
                                "(PAS-05)")
    # Faixa de acumulação (Anexo VI + art. 39 §2º)
    area_estac = round(sum(v["largura_m"] * v["comprimento_m"]
                           for v in m.get("vagas", [])), 2)
    faixa = next((f for lim, f in [(1000, (5, 1)), (2000, (10, 1)),
                                   (5000, (20, 1)), (10000, (15, 2)),
                                   (float("inf"), (25, 2))]
                  if area_estac <= lim), None)
    exige_pista = (exigidas or 0) > 60 and m["uso"] in ("misto", "economico_local",
                                                        "hotelaria")
    return {"exigidas": exigidas, "declaradas": len(m.get("vagas", [])),
            "computaveis": computaveis, "linhas": linhas, "notas": notas,
            "acessos": acessos, "problemas_acesso": problemas_acesso,
            "teto_rebaixamento_m": round(teto_rebaix, 2),
            "total_rebaixamento_m": round(total_rebaix, 2),
            "area_estacionamento_declarada_m2": area_estac,
            "faixa_acumulacao_anexo_vi": {"comprimento_m": faixa[0],
                                          "n_faixas": faixa[1]},
            "pista_acumulacao_exigida_art39_p2": exige_pista}


def veredito(m):
    """Fail-closed: recusa, déficit, geometria ou acesso = bloqueante."""
    rec, a = recusas(m), avaliar(m)
    bloqueantes = []
    if a["exigidas"] is None:
        bloqueantes.append("vagas exigidas: sem classificação de via — não avaliar")
    elif a["computaveis"] < a["exigidas"]:
        bloqueantes.append(f"vagas computáveis {a['computaveis']} < exigidas "
                           f"{a['exigidas']} (Anexo IV/V)")
    for l in a["linhas"]:
        bloqueantes += [f"vaga {l['numero']}: {p}" for p in l["problemas"]]
    bloqueantes += a["problemas_acesso"]
    ok = not rec and not bloqueantes
    return {
        "itens_checklist": "PAS-05 vias/rebaixamento cotados + PAS-06 vagas "
                           "numeradas (LC 425/2021; LC 156/2008 arts. 39-40, "
                           "Anexos IV/V/VI)",
        "veredito": ("VAGAS/VIAS FECHAM CONTRA A NORMA CITADA E AS PREMISSAS "
                     "DECLARADAS (RT/certidao conferem; não é aprovação)"
                     if ok else
                     "VAGAS/VIAS NÃO FECHAM AINDA — ver bloqueantes"),
        "bloqueantes": bloqueantes, "recusas_modelo": rec,
        "exigidas": a["exigidas"], "computaveis": a["computaveis"],
        "declaradas": a["declaradas"],
        "status_prefeitura": m["prefeitura"]["status"],
        "rt_assinados": m["rt"]["assinados"],
        "hash_modelo_sha256": hash_modelo(m),
        "nota": "Software é ferramenta; veredito é do RT habilitado e da autoridade "
                "competente. Texto da LC 156/2008 consultado em cópia hospedada "
                "em fonte secundária — confirmar consolidado e certidão.",
    }


def quadro_markdown(m):
    v, a = veredito(m), avaliar(m)
    out = ["# Vagas numeradas + vias/rebaixamento — ensaio (NÃO APROVADO)", "",
           f"**{m['titulo']}** · {m['municipio']} · {m['data']} · revisão {m['revisao']}",
           f"Hash do modelo (SHA-256): `{v['hash_modelo_sha256']}`",
           f"Status: {m['prefeitura']['status']} · RT assinados: {m['rt']['assinados']}",
           f"Veredito: **{v['veredito']}**", "",
           f"Vagas exigidas (Anexo IV/V + art. 39): "
           f"{'não avaliar' if a['exigidas'] is None else a['exigidas']} · "
           f"declaradas numeradas: {a['declaradas']} · computáveis: {a['computaveis']}",
           f"Rebaixamento total cotado: {a['total_rebaixamento_m']:.2f} m · teto "
           f"art. 40 IV: {a['teto_rebaixamento_m']:.2f} m · área de estacionamento "
           f"declarada: {a['area_estacionamento_declarada_m2']:.2f} m² · faixa de "
           f"acumulação Anexo VI: {a['faixa_acumulacao_anexo_vi']['comprimento_m']} m "
           f"x {a['faixa_acumulacao_anexo_vi']['n_faixas']} faixa(s) · pista art. 39 "
           f"§2º exigida: {'sim' if a['pista_acumulacao_exigida_art39_p2'] else 'não'}",
           "", "| Vaga | Dimensões (m) | Ângulo | Computa | Problemas |",
           "|---|---|---:|---|---|"]
    for l in a["linhas"]:
        out.append(f"| {l['numero']} | {l['dimensoes_m']} | {l['angulo_graus']}° | "
                   f"{'sim' if l['computa'] else 'NÃO'} | "
                   f"{'; '.join(l['problemas']) or '—'} |")
    out += ["", "## Notas, fontes e ausências declaradas"]
    out += [f"- {n}." for n in a["notas"]]
    out += [f"- Acesso: {p}." for p in a["problemas_acesso"]]
    if v["recusas_modelo"]:
        out += ["", "## Recusas do modelo"] + [f"- {r}" for r in v["recusas_modelo"]]
    out += ["",
            "- LC 425/2021 (PAS) exige vias/rebaixamento cotados e vagas "
            "demarcadas com dimensões e numeração; quantidade/dimensões vêm da "
            "LC 156/2008 arts. 39-40 e Anexos IV/V/VI (cópia consultada em "
            "27/12/2026, hospedagem secundária — confirmar consolidado/certidao).",
            "- Anexo V transcrito só nas linhas legíveis (shopping, mercado/"
            "supermercado, campus/escola superior); demais atividades e carga/"
            "descarga aguardam texto oficial legível — ausência declarada.",
            "- Sem preço neste pacote: SINAPI confirmado segue 0/147 e candidato "
            "não precifica.",
            "- Software é ferramenta; veredito é do profissional habilitado/RT e da "
            "autoridade competente. Nada aqui é aprovação da prefeitura."]
    return "\n".join(out) + "\n"
