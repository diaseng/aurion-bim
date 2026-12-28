#!/usr/bin/env python3
"""Demo do salto Aurion: um projeto de ensaio, numeros recalculados + provas rotuladas."""
import json, math, os, textwrap
from decimal import Decimal, ROUND_HALF_UP
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
TELAS = os.path.expanduser("~/workspace/your_files/aurion-bim/telas-modulos-complementares-27dez")
W, H = 1080, 1920
GRAFITE, ACO, AMBAR, OSSO, MUTED = (24,28,34), (52,60,72), (232,163,61), (238,234,224), (168,176,188)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
def font(p, s): return ImageFont.truetype(p, s)
def brl(v): return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
def num(v, d=2): return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")

# --- cenario único recalculado (ensaio declarado) ---
lote = 12*25; projeção = 9*15; to = projeção/lote; area_total = projeção*2; ca = area_total/lote
livre = lote-projeção; deck, lago, canteiros = 24.0, 18.0, 36.0
permeável = canteiros + 0.5*deck  # coeficiente deck = premissa declarada 0,5
lago_vol = lago*1.1; lago_vazao = lago_vol/6  # profundidade media e renovacao: premissas
parede_m2 = Decimal("98.24"); preco = Decimal("96.54")
parede_total = (parede_m2*preco).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
bdi = Decimal("0.2624"); com_bdi = (parede_total*(1+bdi)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
assert lote == 300 and projeção == 135 and livre == 165
assert deck+lago+canteiros <= livre
assert parede_total == Decimal("9484.09") and com_bdi == Decimal("11972.72")

prova = {
 "projeto": "Kitnets Lavras 12x25 - ensaio declarado, sem cliente, sem certidão",
 "lote_m2": lote, "projeção_m2": projeção, "TO": to, "area_total_2pav_m2": area_total, "CA": ca,
 "area_livre_m2": livre, "deck_m2": deck, "lago_m2": lago, "canteiros_m2": canteiros,
 "permeável_m2_premissa": permeável, "permeável_pct": round(100*permeável/lote,2),
 "lago_volume_m3_premissa": lago_vol, "lago_renovacao_m3h_premissa": lago_vazao,
 "sinapi": {"uf":"MG","regime":"sem desoneracao","base":"2026-11","composicao":"103324",
   "preco_m2": str(preco), "parede_m2": str(parede_m2), "total_lançado": str(parede_total),
   "bdi_declarado_pct": "26.24", "total_com_bdi_declarado": str(com_bdi),
   "rt_confirmado": "0/147 selecao Muse por autonomia do dono; selo RT vazio"},
 "provas_mesmo_cenario_kitnets": {
   "jupiter": "96 pontos / 24 ambientes -> 24 circuitos -> 51.840 W reconciliados",
   "netuno": "24 ambientes -> 40 peças -> 96 pontos -> 160 trechos -> 532,0 m tubo, 472 peças",
   "vulcano": "30 pilares, 44 vigas, 16 lajes, carga base 2.268 kN, concreto 53,52 m3, aco 8.380,851 kg",
   "documentacao": "9 pranchas A1 1:100, 148 elementos documentados, 0 sem prancha, mesmo GUID",
   "topos": "desnível 2,36 m, curvas 100,0-102,0 m, 4 vagas, premissa declarada, RT confirma"},
 "provas_outros_ensaios_rotuladas": {
   "cozinha_promob": "6 modulos -> 74 peças de corte, fita 55,7675 m, 7 chapas (ensaio cozinha)",
   "deck_deckbuild": "deck 6x4 m -> 16 barrotes, 12 postes/sapatas, 72 kN (ensaio deck)",
   "lsf_mcalclsf": "parede 6,0x2,8 m -> 26 peças, 71,2074 m, 131,734 kg (ensaio parede)",
   "lago_poolstudio": "espelho 72,5 m2, volume 63,6432 m3, borda infinita 11,04 L/s (ensaio lago)"},
 "limites": ["interface congelada em early adopter; tela->API ao descongelar",
   "selo genérico, caixa prefeitura vazia NÃO APROVADO, RT vazio",
   "sem promessa de aprovacao, certificacao ou economia"]}
json.dump(prova, open(f"{BASE}/exemplos/prova-projeto-único.json","w"), ensure_ascii=False, indent=1)

# --- cenas: (tela real ou None, contador, titulo, legenda queimada, numero) ---
CENAS = [
 (None,"01/12","UM PROJETO SO","Um lote em Lavras. Doze por vinte e cinco.","300 m² · 8 unidades · ensaio declarado"),
 ("08-topos.png","02/12","TOPOS","Terreno, curvas de nível e a lei do município no mesmo modelo.","projeção 135 m² · TO 45% · CA 0,90"),
 ("08-topos.png","03/12","LEI MUNICIPAL","Multifamiliar pede 300 m² e 12 m de frente. O lote atende a régua.","LC 156/2008 Anexo III · certidão: ausência declarada"),
 ("01-vulcano.png","04/12","VULCANO","Estrutura com a sondagem do RT. O software calcula, o RT assina.","30 pilares · carga base 2.268 kN"),
 ("02-jupiter.png","05/12","JUPITER","Elétrica contada ponto a ponto, circuito a circuito.","96 pontos -> 24 circuitos -> 51.840 W"),
 ("03-netuno.png","06/12","NETUNO","Hidráulica com trecho, peça e pressao reconciliados.","160 trechos · 532,0 m de tubo · 472 peças"),
 ("04-mep.png","07/12","MEP","Incêndio, rota de fuga e clash com as outras disciplinas.","cada disciplina ve so o seu elemento"),
 ("07-apolo.png","08/12","APOLO","Solar com norte verdadeiro, magnético ou de projeto.","painel orientado pelo norte declarado"),
 ("05-flora.png","09/12","FLORA","Canteiro por contorno livre. Area selecionada, várias espécies.","canteiros 36 m² · permeável 48 m² (premissa)"),
 ("06-naiade.png","10/12","NAIADE + DECK","Lago, deck e cozinha planejada entram no mesmo quantitativo.","lago 18 m² · volume 19,8 m³ (premissa)"),
 (None,"11/12","SATURNO","SINAPI sempre por estado. MG, com auditoria do RT e orçamento lançado.",f"parede {brl(float(parede_total))} · com BDI declarado {brl(float(com_bdi))}"),
 (None,"12/12","A LACUNA","Interface congelada. Tela e motor se ligam ao descongelar.","RT vazio · prefeitura NÃO APROVADO · demo acompanhada"),
]

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur+" "+w_).strip()
        if draw.textlength(t, font=fnt) <= maxw: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def frame(i, tela, contador, titulo, legenda, numero):
    img = Image.new("RGB", (W,H), GRAFITE); d = ImageDraw.Draw(img)
    d.rectangle([0,0,W,14], fill=AMBAR)
    d.text((64,56), "AURION BIM", font=font(F,44), fill=OSSO)
    d.text((64,116), "demo do salto · projeto único de ensaio", font=font(FR,30), fill=MUTED)
    d.text((W-64,56), contador, font=font(FM,44), fill=AMBAR, anchor="ra")
    y = 210
    if tela:
        shot = Image.open(f"{TELAS}/{tela}").convert("RGB")
        shot = shot.crop((230,90,1210,860)).resize((952,748))
        img.paste(shot, (64,y)); d.rectangle([64,y,1016,y+748], outline=ACO, width=3)
        d.text((64,y+762), "captura real da tela do projeto · interface congelada",
               font=font(FR,26), fill=MUTED)
        y += 830
    else:
        # planta esquematica propria do lote 12x25
        x0,y0,x1,y1 = 240,260,840,1010
        d.rectangle([x0,y0,x1,y1], outline=OSSO, width=4)
        d.rectangle([x0+90,y0+300,x1-90,y1-60], outline=AMBAR, width=4)
        for r in range(4):
            yy = y0+300+r*112
            d.line([x0+90,yy,x1-90,yy], fill=ACO, width=2)
        d.line([(x0+x1)//2,y0+300,(x0+x1)//2,y1-60], fill=ACO, width=2)
        d.text(((x0+x1)//2,y0+120), "fundo: flora + lago + deck", font=font(FR,30), fill=MUTED, anchor="ma")
        d.text(((x0+x1)//2,y1-40), "8 unidades · 9,00 x 15,00 m", font=font(F,32), fill=OSSO, anchor="ma")
        d.text((x0-30,(y0+y1)//2), "25,00 m", font=font(FM,30), fill=MUTED, anchor="mm")
        d.text(((x0+x1)//2,y1+26), "12,00 m · Lavras/MG", font=font(FM,30), fill=MUTED, anchor="ma")
        y = 1120
    d.text((64,y), titulo, font=font(F,72), fill=AMBAR); y += 104
    for ln in wrap(d, legenda, font(F,46), 952):
        d.text((64,y), ln, font=font(F,46), fill=OSSO); y += 62
    y += 18
    d.rectangle([64,y,1016,y+86], fill=ACO)
    d.text((88,y+43), numero, font=font(FM,32), fill=OSSO, anchor="lm")
    d.text((64,H-70), "ensaio declarado · selo genérico · prefeitura NÃO APROVADO · RT vazio",
           font=font(FR,25), fill=MUTED)
    img.save(f"{BASE}/frames/cena-{i:02d}.png")
    return legenda

legendas = [frame(i+1,*c) for i,c in enumerate(CENAS)]
# capa
img = Image.new("RGB",(W,H),GRAFITE); d = ImageDraw.Draw(img)
d.rectangle([0,0,W,14], fill=AMBAR)
d.text((64,120),"AURION BIM",font=font(F,52),fill=OSSO)
for j,ln in enumerate(["UM PROJETO.","TODAS AS","DISCIPLINAS."]):
    d.text((64,420+j*150),ln,font=font(F,118),fill=AMBAR if j==1 else OSSO)
for j,ln in enumerate(wrap(d,"Lote 12x25 em Lavras, do terreno ao orçamento SINAPI/MG.",font(FR,38),952)): d.text((64,980+j*52),ln,font=font(FR,38),fill=MUTED)
d.text((64,H-120),"ensaio declarado · RT vazio · prefeitura NÃO APROVADO",font=font(FR,28),fill=MUTED)
img.save(f"{BASE}/capa-1080x1920.png")
# srt 6s por cena
def ts(s): return f"00:{s//60:02d}:{s%60:02d},000"
with open(f"{BASE}/legendas.srt","w") as fh:
    for i,leg in enumerate(legendas):
        fh.write(f"{i+1}\n{ts(i*6)} --> {ts(i*6+6)}\n{leg}\n\n")
print("cenas", len(CENAS), "duracao", len(CENAS)*6, "s; parede", parede_total, "com BDI", com_bdi)
