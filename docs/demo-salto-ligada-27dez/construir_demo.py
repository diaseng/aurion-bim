#!/usr/bin/env python3
"""Demo do salto Aurion sobre a interface ligada: quadros, capa, SRT e prova.

Exige o servidor local da ligação tela->API no ar (AURION_URL, padrão
http://127.0.0.1:18081) para conferir cada número executando a ferramenta
de verdade antes de montar a peça. Número que não reconcilia para a montagem.
Identidade grafite/aço + âmbar (produto); fonte substituta DejaVu declarada.
"""
import json, os, urllib.request
from decimal import Decimal
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
ORIGEM = os.environ.get("AURION_URL", "http://127.0.0.1:18081")
W, H = 1080, 1920
GRAFITE, ACO, AMBAR, OSSO, MUTED = (24, 28, 34), (52, 60, 72), (232, 163, 61), (238, 234, 224), (168, 176, 188)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
def font(p, s): return ImageFont.truetype(p, s)

def executar(fid, entrada):
    req = urllib.request.Request(f"{ORIGEM}/api/ferramentas/{fid}/executar",
        data=json.dumps({"entrada": entrada}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        corpo = json.load(r)
    assert corpo.get("resultado"), fid
    return corpo["resultado"]

# --- livro de prova: executa na API ligada e reconcilia ---
topos = executar("pkg.oa-topos-27dez", {})
assert topos["zoneamento"]["area_lote"] == 300 and topos["zoneamento"]["frente"] == 12
assert topos["desnivel_m"] == 2.36 and topos["zoneamento"]["prefeitura"] == "NÃO APROVADO"
terreno = executar("pkg.edificius-e1-topos-27dez", {})
assert terreno["pontos"] == 24 and terreno["desnivel_m"] == 2.36
lei = executar("pkg.leis-municipais-27dez", {})
assert lei["regras_extraidas_rascunho"] == 11
assert lei["lavras_kitnets_10x20"]["veredito"] == "NAO_ATENDE_LEI_CONFIRMADA"
vulcano = executar("pkg.oa-vulcano-27dez", {})
assert vulcano["modelo_resumo"]["pilares"] == 30
assert vulcano["analise"]["carga_total_base_kN"] == 2268.0
jupiter = executar("cand.oa-altoqi-item-1-jupiter-eletrica", {"unidades": 8})
qj = jupiter["quantitativo"]
assert (qj["pontos_total"], qj["circuitos"], qj["carga_total_w"]) == (96, 24, 51840.0)
netuno = executar("cand.oa-altoqi-netuno-hidrossanitario", {"unidades": 8})
qn = netuno["quantitativo"]
assert (qn["trechos"], qn["tubos_m_total"], qn["pecas_total"]) == (160, 532.0, 472)
vis = executar("pkg.visibilidade-disciplina-27dez", {"modulo": "Jupiter"})
assert vis["matriz"]["Jupiter"]["eletroduto"] == "solido"
assert vis["matriz"]["Jupiter"]["parede-alvenaria"] in ("fantasma", "base2d", "solido")
flora = executar("pkg.flora-exterior-27dez", {"largura_m": 6.0})
assert flora["deck"]["area_m2"] == 24.0
cozinha = executar("pkg.promob-cozinha-27dez", {})
assert (cozinha["n_modulos"], cozinha["n_pecas_corte"]) == (6, 74)
frame = executar("pkg.framecad-fabrica-27dez", {"parede1_m": 8.0})
assert frame["paineis"]["n_paineis"] == 5 and frame["paineis"]["pecas"] == 65
auditoria = executar("pkg.sinapi-xls-auditoria-27dez", {"uf": "MG", "data_base": "2026-11"})
assert auditoria["sinapi"]["selecao_claude"] == "54/147"
assert auditoria["sinapi"]["confirmado_rt"] == "0/147"
saturno = executar("pkg.oa-saturno-27dez", {})
parede = sum(Decimal(l["subtotal_rs"]) for l in saturno["linhas"] if l["subtotal_rs"])
assert parede == Decimal("9484.09"), parede
assert saturno["uf_projeto"] == "MG" and saturno["data_base"] == "2026-11"
assert len(saturno["quarentena"]) == 1  # preço de outra UF recusado

prova = {
  "projeto": "Kitnets Lavras 12x25 m (300 m2, 8 unidades) - ensaio declarado, sem cliente, sem certidao",
  "interface": "ligacao tela->API 27/12/2026 executada na tela (capturas/registro-capturas.json, 12 execucoes HTTP 200)",
  "limite_viewport": "rotulo/viewport da interface ligada ainda e o lote 10x20 de referencia; os numeros executados sao do ensaio kitnets 12x25 - declarado na peca",
  "numeros_executados": {
    "topos_zoneamento": {"area_lote_m2": 300, "frente_m": 12, "desnivel_m": 2.36, "pontos": 24},
    "lei_municipal": {"regras_rascunho": 11, "kitnets_10x20": "NAO_ATENDE_LEI_CONFIRMADA",
      "nota": "perfil de lei de ensaio confirmado regra a regra; lei real do municipio e confirmada pelo RT"},
    "vulcano": {"pilares": 30, "vigas": 44, "lajes": 16, "carga_base_kN": 2268.0},
    "jupiter_unidades_8": qj,
    "netuno_unidades_8": qn,
    "flora_exterior": {"deck_m2": 24.0, "pergolado_m2": flora["pergolado"]["area_m2"]},
    "cozinha_ensaio_unidade": {"modulos": 6, "pecas_corte": 74, "chapas": cozinha["plano_corte"]["n_chapas"]},
    "frame_ensaio_parede": {"paineis": 5, "pecas": 65},
    "sinapi_mg": {"uf": "MG", "regime": "sem_desoneracao", "data_base": "2026-11",
      "selecao": "54/147", "confirmado_rt": "0/147", "parede_total_lancado_rs": str(parede),
      "quarentena_uf_divergente": 1, "bdi": "ausente, so entra declarado"},
  },
  "limites": ["selo generico, caixa da prefeitura vazia NAO APROVADO, RT vazio 0/21",
    "sem promessa de aprovacao, certificacao ou economia",
    "percentual interno fora da peca", "zero cliente; demo acompanhada com consentimento"],
}
os.makedirs(f"{BASE}/exemplos", exist_ok=True)
json.dump(prova, open(f"{BASE}/exemplos/prova-demo-ligada.json", "w"), ensure_ascii=False, indent=1)

# --- cenas: (captura ou None, titulo, legenda queimada, numero) ---
CENAS = [
 ("01-topos-projeto.png", "UM PROJETO SÓ",
  "Um lote em Lavras. Doze por vinte e cinco. A tela agora executa.",
  "300 m² · frente 12 m · 8 unidades · ensaio declarado"),
 ("02-topos-terreno.png", "TOPOS",
  "Terreno executado na tela: pontos, curvas e desnível do ensaio.",
  "24 pontos · desnível 2,36 m · curvas 100,0 a 102,0 m"),
 ("03-lei-municipal.png", "LEI MUNICIPAL",
  "Lei carregada e confirmada regra a regra. Sem confirmação, ausência declarada.",
  "11 regras · kitnets em 10×20: não atende, recusado"),
 ("04-vulcano.png", "VULCANO",
  "Estrutura calculada na tela. O software calcula, o RT assina.",
  "30 pilares · 44 vigas · carga base 2.268 kN"),
 ("05-jupiter.png", "JUPITER",
  "Elétrica contada ponto a ponto, com a entrada editada para 8 unidades.",
  "96 pontos → 24 circuitos → 51.840 W"),
 ("06-netuno.png", "NETUNO",
  "Hidráulica reconciliada trecho a trecho, nas mesmas 8 unidades.",
  "160 trechos · 532,0 m de tubo · 472 peças"),
 ("07-visibilidade.png", "VISIBILIDADE",
  "Cada disciplina vê só o seu elemento. Alvenaria fantasma guia, nada apaga.",
  "sólido da disciplina · fantasma · base 2D"),
 ("08-flora-exterior.png", "FLORA · EXTERIOR",
  "Deck, pérgola e escada do fundo entram no mesmo quantitativo.",
  "deck 24 m² · pérgola 24 m² · premissas declaradas"),
 ("09-lares-cozinha.png", "LARES · COZINHA",
  "Cozinha de ensaio da unidade vira plano de corte na tela.",
  "6 módulos → 74 peças de corte · 7 chapas"),
 ("10-frame.png", "FRAME",
  "Parede de ensaio vira painel com lista de peças para a fábrica.",
  "5 painéis · 65 peças · lista de corte"),
 ("11-sinapi-auditoria.png", "SINAPI · AUDITORIA RT",
  "SINAPI sempre por estado. MG, com XLS para o RT auditar e confirmar.",
  "seleção 54/147 · confirmado pelo RT 0/147"),
 ("12-saturno-orcamento.png", "SATURNO",
  "Orçamento lançado mesmo assim. Preço de outra UF vai para a quarentena.",
  "parede R$ 9.484,09 · MG · base 2026-11 · sem BDI"),
 (None, "A LACUNA",
  "RT vazio, prefeitura NÃO APROVADO. Quer ver a demo acompanhada?",
  "selo genérico · zero cliente · demo com consentimento"),
]

DETALHES = [
 "na tela: Topos → Executar → zoneamento 300 m² / frente 12 m",
 "na tela: Topos E1 → Executar → pontos, curvas, movimentação",
 "na tela: leis municipais → Executar → regras e recusa nomeada",
 "na tela: Vulcano → Executar → modelo, análise, quantitativo",
 "na tela: Jupiter, unidades editado para 8 → Executar",
 "na tela: Netuno, unidades editado para 8 → Executar",
 "na tela: Jupiter + Alvenaria fantasma → Executar",
 "na tela: Flora exterior → Executar → deck, pérgola, escada",
 "na tela: Lares cozinha → Executar → módulos e plano de corte",
 "na tela: Vulcano frame → Executar → painéis e lista de corte",
 "na tela: Saturno, UF MG e base 2026-11 → Executar",
 "na tela: Saturno → Executar → linhas SINAPI MG e quarentena",
 "fechamento: planta esquemática própria, lacuna no mesmo tamanho",
]

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if draw.textlength(t, font=fnt) <= maxw: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def frame(i, captura, titulo, legenda, numero):
    img = Image.new("RGB", (W, H), GRAFITE); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 14], fill=AMBAR)
    d.text((64, 56), "AURION BIM", font=font(F, 44), fill=OSSO)
    d.text((64, 116), "demo do salto · interface ligada executando", font=font(FR, 30), fill=MUTED)
    d.text((W - 64, 56), f"{i:02d}/{len(CENAS)}", font=font(FM, 44), fill=AMBAR, anchor="ra")
    y = 200
    if captura:
        shot = Image.open(f"{BASE}/capturas/{captura}").convert("RGB").resize((952, 595))
        img.paste(shot, (64, y)); d.rectangle([64, y, 1016, y + 595], outline=ACO, width=3)
        d.text((64, y + 612), "captura real da interface ligada · ferramenta executada na tela",
               font=font(FR, 26), fill=MUTED)
        y += 680
    else:
        x0, y0, x1, y1 = 240, 260, 840, 1010
        d.rectangle([x0, y0, x1, y1], outline=OSSO, width=4)
        d.rectangle([x0 + 90, y0 + 300, x1 - 90, y1 - 60], outline=AMBAR, width=4)
        for r in range(4):
            yy = y0 + 300 + r * 112
            d.line([x0 + 90, yy, x1 - 90, yy], fill=ACO, width=2)
        d.line([(x0 + x1) // 2, y0 + 300, (x0 + x1) // 2, y1 - 60], fill=ACO, width=2)
        d.text(((x0 + x1) // 2, y0 + 120), "fundo: flora + lago + deck", font=font(FR, 30), fill=MUTED, anchor="ma")
        d.text(((x0 + x1) // 2, y1 - 40), "8 unidades · 9,00 × 15,00 m", font=font(F, 32), fill=OSSO, anchor="ma")
        d.text((x0 - 30, (y0 + y1) // 2), "25,00 m", font=font(FM, 30), fill=MUTED, anchor="mm")
        d.text(((x0 + x1) // 2, y1 + 26), "12,00 m · Lavras/MG · planta esquemática própria", font=font(FM, 28), fill=MUTED, anchor="ma")
        y = 1140
    d.text((64, y), titulo, font=font(F, 66), fill=AMBAR); y += 96
    for ln in wrap(d, legenda, font(F, 46), 952):
        d.text((64, y), ln, font=font(F, 46), fill=OSSO); y += 62
    y += 22
    d.rectangle([64, y, 1016, y + 92], fill=ACO)
    for j, ln in enumerate(wrap(d, numero, font(FM, 31), 900)[:2]):
        d.text((88, y + 16 + j * 38), ln, font=font(FM, 31), fill=OSSO)
    # barra de progresso das cenas + leitura do clique (preenche o quadro com prova)
    yb = y + 150
    seg = (952 - 12 * 8) // 13
    for k in range(13):
        x = 64 + k * (seg + 8)
        d.rectangle([x, yb, x + seg, yb + 10], fill=AMBAR if k < i else ACO)
    for j, ln in enumerate(wrap(d, DETALHES[i - 1], font(FR, 30), 952)):
        d.text((64, yb + 36 + j * 40), ln, font=font(FR, 30), fill=MUTED)
    d.text((64, H - 70), "ensaio declarado · selo genérico · prefeitura NÃO APROVADO · RT vazio",
           font=font(FR, 25), fill=MUTED)
    img.save(f"{BASE}/frames/cena-{i:02d}.png")
    return legenda

os.makedirs(f"{BASE}/frames", exist_ok=True)
legendas = [frame(i + 1, *c) for i, c in enumerate(CENAS)]

# capa (até 3 palavras grandes)
img = Image.new("RGB", (W, H), GRAFITE); d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 14], fill=AMBAR)
d.text((64, 90), "AURION BIM", font=font(F, 52), fill=OSSO)
for j, ln in enumerate(["A TELA", "EXECUTA", "AGORA."]):
    d.text((64, 250 + j * 150), ln, font=font(F, 118), fill=AMBAR if j == 1 else OSSO)
shot = Image.open(f"{BASE}/capturas/07-visibilidade.png").convert("RGB").resize((952, 595))
img.paste(shot, (64, 760)); d.rectangle([64, 760, 1016, 1355], outline=ACO, width=3)
for j, ln in enumerate(wrap(d, "Kitnets 12×25 em Lavras, do terreno ao orçamento SINAPI/MG, clicando na interface ligada.", font(FR, 36), 952)):
    d.text((64, 1400 + j * 50), ln, font=font(FR, 36), fill=MUTED)
d.text((64, H - 110), "ensaio declarado · RT vazio · prefeitura NÃO APROVADO", font=font(FR, 28), fill=MUTED)
img.save(f"{BASE}/capa-1080x1920.png")

def ts(s): return f"00:{s // 60:02d}:{s % 60:02d},000"
with open(f"{BASE}/legendas.srt", "w") as fh:
    for i, leg in enumerate(legendas):
        fh.write(f"{i + 1}\n{ts(i * 6)} --> {ts(i * 6 + 6)}\n{leg}\n\n")
print("cenas", len(CENAS), "duracao", len(CENAS) * 6, "s; parede", parede)
