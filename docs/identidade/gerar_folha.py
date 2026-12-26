#!/usr/bin/env python3
"""Folha da identidade vigente do produto (aprovada pelo dono em
26/12/2026): logos, Minerva e paleta numa pagina so. Nao e tela do
produto; sem push nesta rodada."""
from pathlib import Path

AQUI = Path(__file__).parent
MODULOS = ["vesta", "vulcano", "jupiter", "netuno", "mep", "flora",
           "naiade", "apolo", "topos", "stadium", "saturno",
           "minerva", "mercurio", "lares", "muros", "normas",
           "saas", "trainer", "otimizacao-3d", "render-ia"]
PALETA = [("grafite-barra", "#2b3138"), ("grafite-texto", "#23282e"),
          ("painel", "#f7f8f9"), ("azul-aco", "#1f5fa6"),
          ("petroleo", "#2e6f73"), ("verde-tecnico", "#3f7a5e"),
          ("ambar", "#b45309"), ("violeta", "#5b5ea6"),
          ("aviso", "#9a5b13")]

cartas = "".join(
    f'<figure><img src="logos/{m}.svg" alt="{m}">'
    f"<figcaption>{m}</figcaption></figure>" for m in MODULOS)
estados = "".join(
    f'<figure class="grande"><img src="minerva/minerva-{e}.svg" '
    f'alt="Minerva {e}"><figcaption>Minerva — {e}</figcaption></figure>'
    for e in ("aguardando", "aprova", "rejeita"))
amostras = "".join(
    f'<div class="amostra"><span style="background:{hexa}"></span>'
    f"{nome}<br><code>{hexa}</code></div>" for nome, hexa in PALETA)

HTML = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Aurion BIM — identidade do produto (vigente)</title><style>
body{{margin:0;padding:28px 36px;background:#eceef1;color:#23282e;
font-family:"Segoe UI",Inter,Roboto,Arial,sans-serif}}
h1{{font-size:19px;margin:0 0 4px}}
.sub{{color:#5b6572;margin:0 0 20px;font-size:13px}}
h2{{font-size:12px;text-transform:uppercase;letter-spacing:.08em;
color:#5b6572;margin:22px 0 10px}}
.grade{{display:grid;grid-template-columns:repeat(10,1fr);gap:10px}}
figure{{margin:0;background:#fbfcfd;border:1px solid #ccd2d9;
border-radius:4px;padding:12px 6px 8px;text-align:center}}
figure img{{width:52px;height:52px}}
figure.grande img{{width:84px;height:84px}}
figcaption{{font-size:11.5px;color:#46525f;margin-top:6px}}
.linha{{display:flex;gap:10px}}
.linha figure{{flex:0 0 150px}}
.paleta{{display:flex;gap:10px;flex-wrap:wrap}}
.amostra{{background:#fbfcfd;border:1px solid #ccd2d9;border-radius:4px;
padding:8px 10px;font-size:11.5px;color:#46525f}}
.amostra span{{display:block;width:64px;height:30px;border-radius:3px;
border:1px solid #ccd2d9;margin-bottom:6px}}
code{{color:#5b6572}}
</style></head><body>
<h1>Aurion BIM — identidade do produto (vigente)</h1>
<p class="sub">Aprovada pelo dono em 26/12/2026. Gestos dos módulos
mantidos, paleta grafite/aço separada da identidade pessoal de
conteúdo/Instagram.</p>
<h2>Logos dos módulos (20)</h2><div class="grade">{cartas}</div>
<h2>Minerva — avatar da IA, três estados</h2><div class="linha">{estados}</div>
<h2>Paleta vigente</h2><div class="paleta">{amostras}</div>
</body></html>"""

if __name__ == "__main__":
    destino = AQUI / "folha-identidade.html"
    destino.write_text(HTML, encoding="utf-8")
    print("folha gravada:", destino, len(HTML), "bytes")
