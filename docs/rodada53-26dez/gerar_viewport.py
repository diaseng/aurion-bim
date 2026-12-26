#!/usr/bin/env python3
"""Viewport de projeto profissional do Aurion BIM.

Identidade propria de ferramenta CAD/BIM: paleta neutra de
grafite/aco, tipografia de sistema, navegador do projeto a
esquerda, planta tecnica no centro com elemento selecionado,
propriedades a direita e Minerva contida no painel. Sem identidade
pessoal de rede social e sem bastidor na tela.

Mesma planta do caso ficticio anterior (lote 10x20 m em declive,
casa no plato, cozinha em L, estrada, escada, arvore, talude),
redesenhada como desenho tecnico; rodada 22 soma os icones de
modulo nas abas e arbusto/banco instanciados no lote com copa do
caso tracejada. Rodada 23: identidade do produto vigente (aprovada
pelo dono em 26/12/2026) e abas de disciplina ligadas ao mesmo
modelo federado (disciplinas.py) — Estrutura, Instalacoes, Terreno
e Orcamento leem a mesma parede/niveis/instancias, com overlay na
planta e ficha propria; editar a cota da cobertura propaga para
parede, estrutura e orcamento sem trocar identidade.
"""
import json
from pathlib import Path

from propriedades import (fichas, fichas_acabamentos,
                          fichas_disciplinas, fichas_modulos,
                          fichas_cobertura, fichas_esquadrias, fichas_fundacao, fichas_laje,
                          fichas_escada, fichas_rampa, fichas_pranchas,
                          fichas_vento_torre, fichas_contraventamento_sala,
                          fichas_carga_vertical, fichas_resistencia_secoes,
                          fichas_armadura, fichas_fundacao_solo,
                          fichas_pranchas_executivas, fichas_calculo_rt,
                          fichas_calculo_disciplinas, fichas_combinacoes_rt,
                          fichas_calculo_completo_rt, fichas_orcamento_mensal,
                          fichas_modelo_aberto, fichas_navegacao,
                          fichas_entrega, fichas_pacote_pdf,
                          fichas_primeiro_projeto, fichas_ensaio_ifc,
                          fichas_ifc_solidos,
                          fichas_piso_teto)

FICHAS = fichas()
for f in FICHAS.values():
    f.pop("selo", None)
DISCIPLINAS = {**fichas_disciplinas(), **fichas_modulos(),
               **fichas_acabamentos(),
               **fichas_piso_teto(), **fichas_esquadrias(),
               **fichas_cobertura(), **fichas_fundacao(), **fichas_laje(),
               **fichas_escada(), **fichas_rampa(), **fichas_pranchas(),
               **fichas_vento_torre(),
               **fichas_contraventamento_sala(),
               **fichas_carga_vertical(), **fichas_resistencia_secoes(),
               **fichas_armadura(),
               **fichas_fundacao_solo(),
               **fichas_pranchas_executivas(), **fichas_calculo_rt(),
               **fichas_calculo_disciplinas(),
               **fichas_combinacoes_rt(),
               **fichas_calculo_completo_rt(),
               **fichas_orcamento_mensal(), **fichas_modelo_aberto(),
               **fichas_navegacao(), **fichas_entrega(),
               **fichas_pacote_pdf(),
               **fichas_primeiro_projeto(), **fichas_ensaio_ifc(),
               **fichas_ifc_solidos()}
for f in DISCIPLINAS.values():
    f.pop("selo", None)

# curvas de nivel (cotas declaradas do caso)
curvas = ""
for y, cota in [(170, "3,00"), (290, "2,00"), (410, "1,00")]:
    curvas += (f'<path d="M200 {y} C 280 {y - 14}, 360 {y + 14}, 440 {y}" '
               f'fill="none" stroke="#9aa6b2" stroke-width="1" '
               f'stroke-dasharray="5 3"/>'
               f'<text x="448" y="{y + 4}" class="rotulo-suave">{cota}</text>')

degraus = "".join(
    f'<line x1="398" y1="{262 + i * 10}" x2="428" y2="{262 + i * 10}" '
    f'stroke="#7c8794" stroke-width="1.4"/>' for i in range(13))

MINERVA = """<svg class="minerva" viewBox="0 0 48 48" role="img"
aria-label="Minerva, assistente do Aurion">
<line x1="24" y1="6" x2="24" y2="12" stroke="#46525f" stroke-width="2.4"
stroke-linecap="round"/><circle cx="24" cy="5" r="2.6" fill="#1f5fa6"/>
<rect x="9" y="12" width="30" height="26" rx="7" fill="#eef1f5"
stroke="#46525f" stroke-width="2.2"/>
<circle cx="18" cy="23" r="2.6" fill="#23282e"/>
<circle cx="30" cy="23" r="2.6" fill="#23282e"/>
<path d="M24 34.5c-3.4-2.6-5-4.3-5-6.2 0-1.5 1.1-2.6 2.5-2.6 1 0 1.9.5 2.5 1.4
.6-.9 1.5-1.4 2.5-1.4 1.4 0 2.5 1.1 2.5 2.6 0 1.9-1.6 3.6-5 6.2z" fill="#b45309"/>
<path d="M13 15l-3-4M35 15l3-4" stroke="#46525f" stroke-width="2.2"
stroke-linecap="round"/></svg>"""

HTML = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Aurion BIM — Casa unifamiliar, lote 10 × 20 m</title><style>
*{{box-sizing:border-box}}
html,body{{height:100%}}
body{{margin:0;display:flex;flex-direction:column;overflow:hidden;
font-family:"Segoe UI",Inter,Roboto,"Helvetica Neue",Arial,sans-serif;
background:#eceef1;color:#23282e;font-size:13px}}
button{{font:inherit;cursor:pointer}}
/* barra de titulo */
.titulo{{height:42px;flex:0 0 42px;display:flex;align-items:center;gap:12px;
padding:0 14px;background:#2b3138;color:#eef1f5}}
.marca{{display:flex;align-items:center;gap:9px;font-weight:600;
letter-spacing:.02em}}
.marca svg{{width:22px;height:22px}}
.projeto{{color:#c3ccd6;border-left:1px solid #4a535e;padding-left:12px}}
.titulo .espaco{{flex:1}}
.selo{{font-size:11.5px;color:#dbe7f3;border:1px solid #5b7ea6;
border-radius:3px;padding:3px 8px;white-space:nowrap}}
.titulo button{{background:#3a424c;color:#eef1f5;border:1px solid #525d69;
border-radius:3px;padding:5px 12px}}
.titulo button:hover{{background:#454f5a}}
/* faixa de comandos */
.comandos{{flex:0 0 auto;background:#f7f8f9;border-bottom:1px solid #ccd2d9;
padding:0 14px}}
.grupos{{display:flex;align-items:center;gap:2px;padding-top:6px}}
.grupos button{{border:1px solid transparent;border-bottom:none;
background:none;padding:5px 12px;font-size:12px;color:#46525f;
white-space:nowrap;border-radius:4px 4px 0 0}}
.grupos button.ativa{{background:#e3e8ee;border-color:#ccd2d9;
color:#23282e;font-weight:600}}
.grupos .espaco{{flex:1}}
.grupos input{{font:inherit;font-size:12px;padding:4px 8px;width:190px;
border:1px solid #ccd2d9;border-radius:3px;background:#fff;color:#23282e}}
.abas{{display:flex;gap:0;padding-top:2px;flex-wrap:nowrap}}
.abas [hidden]{{display:none}}
.abas button{{display:flex;align-items:center;gap:5px;flex:0 0 auto;
border:1px solid transparent;border-bottom:none;background:none;
padding:6px 10px;font-size:12px;color:#46525f;white-space:nowrap;border-radius:4px 4px 0 0}}
.abas svg{{width:14px;height:14px;fill:none;stroke:#46525f;
stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}}
.abas button.ativa{{background:#fff;border-color:#ccd2d9;color:#23282e;
font-weight:600}}
.ferramentas{{display:flex;gap:4px;align-items:stretch;background:#fff;
border:1px solid #ccd2d9;border-bottom:none;padding:6px 8px}}
.ferramentas button{{display:flex;flex-direction:column;align-items:center;
gap:3px;min-width:64px;padding:5px 6px;background:none;
border:1px solid transparent;border-radius:4px;color:#333b44;font-size:11.5px}}
.ferramentas button:hover{{background:#eef1f5;border-color:#ccd2d9}}
.ferramentas button.ativa{{background:#dbe7f3;border-color:#9dbfdd}}
.ferramentas svg{{width:18px;height:18px;stroke:#46525f;fill:none;
stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.ferramentas .sep{{width:1px;background:#dde2e8;margin:2px 4px}}
/* area de trabalho */
main{{flex:1;display:grid;grid-template-columns:232px 1fr 302px;
min-height:0}}
.painel{{background:#f7f8f9;overflow:hidden}}
.painel.esq{{border-right:1px solid #ccd2d9}}
.painel.dir{{border-left:1px solid #ccd2d9;display:flex;
flex-direction:column}}
.painel h2{{font-size:11px;text-transform:uppercase;letter-spacing:.08em;
color:#5b6572;margin:0;padding:12px 14px 8px;font-weight:600}}
.arvore{{list-style:none;margin:0;padding:0 6px 10px}}
.arvore li{{padding:4px 8px;border-radius:3px;color:#333b44;
white-space:nowrap}}
.arvore li.grupo{{font-weight:600;color:#23282e;margin-top:8px}}
.arvore li.item{{padding-left:24px;cursor:pointer}}
.arvore li.item:hover{{background:#e7ebef}}
.arvore li.sel{{background:#dbe7f3;color:#174a7d;font-weight:600}}
.arvore .cota{{color:#7c8794;font-size:11.5px}}
/* viewport */
.viewport{{display:flex;flex-direction:column;min-width:0;background:#dfe3e8}}
.vista-aba{{flex:0 0 auto;display:flex;gap:2px;padding:6px 10px 0}}
.vista-aba span{{background:#fbfcfd;border:1px solid #ccd2d9;border-bottom:none;
border-radius:4px 4px 0 0;padding:5px 14px;font-weight:600}}
.vista-aba span.fechada{{background:#eceef1;color:#5b6572;font-weight:400}}
.quadro{{flex:1;margin:0 10px 10px;background:#fbfcfd;
border:1px solid #ccd2d9;position:relative;min-height:0}}
svg.planta{{position:absolute;inset:0;margin:auto;max-width:100%;
max-height:100%;width:auto;height:auto}}
svg.planta text{{font-family:"Segoe UI",Inter,Roboto,Arial,sans-serif;
fill:#333b44}}
.rotulo{{font-size:12.5px;font-weight:600}}
.rotulo-suave{{font-size:11px;fill:#7c8794}}
.cota-txt{{font-size:11.5px;fill:#46525f}}
.selecionavel{{cursor:pointer}}
.selecionavel:hover .realce{{stroke:#9dbfdd}}
.realce{{fill:none;stroke:transparent;stroke-width:1.6}}
g.selecionado .realce{{stroke:#1f5fa6;stroke-dasharray:6 3}}
.alca{{fill:#fff;stroke:#1f5fa6;stroke-width:1.4;display:none}}
g.selecionado .alca{{display:block}}
.overlay{{display:none}}
.overlay.visivel{{display:block}}
/* propriedades */
.prop-cab{{padding:2px 14px 10px;border-bottom:1px solid #dde2e8}}
.prop-cab b{{font-size:15px;display:block}}
.prop-cab span{{color:#5b6572;font-size:12px}}
table.prop{{width:100%;border-collapse:collapse}}
table.prop td{{padding:5px 14px;border-bottom:1px solid #e7ebef;
vertical-align:top}}
table.prop td:first-child{{color:#5b6572;width:44%}}
table.prop td.ausente{{color:#9a5b13}}
.editar{{padding:10px 14px;border-bottom:1px solid #dde2e8}}
.editar label{{display:block;color:#5b6572;margin-bottom:6px}}
.editar input{{width:110px;font:inherit;padding:5px 8px;
border:1px solid #b9c2cc;border-radius:3px}}
.editar p{{margin:6px 0 0;color:#7c8794;font-size:11.5px}}
.aviso{{margin:10px 14px;padding:9px 11px;background:#fdf3e3;
border:1px solid #ecd9b8;border-radius:4px;color:#6b4a12;font-size:12.5px}}
.minerva-cartao{{margin:auto 14px 14px;padding:10px 12px;background:#fff;
border:1px solid #dde2e8;border-radius:4px;display:flex;gap:10px;
align-items:flex-start}}
.minerva{{width:34px;height:34px;flex:0 0 34px}}
.minerva-cartao b{{display:block;font-size:12.5px}}
.minerva-cartao span{{color:#5b6572;font-size:12px}}
/* barra de estado */
.estado{{flex:0 0 26px;display:flex;align-items:center;gap:18px;
padding:0 14px;background:#f7f8f9;border-top:1px solid #ccd2d9;
color:#5b6572;font-size:11.5px;white-space:nowrap;overflow:hidden}}
.estado b{{color:#333b44;font-weight:600}}
</style></head><body>

<header class="titulo">
  <div class="marca"><svg viewBox="0 0 24 24" aria-hidden="true">
  <path d="M12 3 21 20h-4.2L12 10.6 7.2 20H3z" fill="#8fb6dd"/>
  <rect x="8.6" y="15.4" width="6.8" height="1.9" fill="#eef1f5"/></svg>
  Aurion BIM</div>
  <div class="projeto">Casa unifamiliar — Lote 10 × 20 m (caso fictício)</div>
  <div class="espaco"></div>
  <div class="selo">Anteprojeto</div>
  <button type="button">Salvar</button>
  <button type="button">Exportar prancha</button>
</header>

<div class="comandos">
  <div class="grupos" role="tablist" aria-label="Grupos de disciplinas">
    <button type="button" role="tab" data-grupo-btn="projeto" aria-selected="true" class="ativa">Projeto</button>
    <button type="button" role="tab" data-grupo-btn="estrutura" aria-selected="false">Estrutura</button>
    <button type="button" role="tab" data-grupo-btn="instalacoes" aria-selected="false">Instalações</button>
    <button type="button" role="tab" data-grupo-btn="acabamentos" aria-selected="false">Acabamentos</button>
    <button type="button" role="tab" data-grupo-btn="calculo-rt" aria-selected="false">Cálculo RT</button>
    <button type="button" role="tab" data-grupo-btn="orcamento" aria-selected="false">Orçamento</button>
    <div class="espaco"></div>
    <input id="busca-disciplina" type="search"
      placeholder="Buscar disciplina" aria-label="Buscar disciplina">
  </div>
  <nav class="abas" aria-label="Disciplinas">
    <button class="ativa" type="button" data-aba="arquitetura" data-grupo="projeto"><svg viewBox="0 0 64 64"
      aria-hidden="true"><path d="M10 30L32 12l22 18M16 27v25h32V27"/></svg>
      Arquitetura</button>
    <button type="button" data-aba="estrutura" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M8 52h48M14 52l10-26h16l10 26M24 26l8 10 8-10"/></svg>
      Estrutura</button>
    <button type="button" data-aba="instalacoes" data-grupo="instalacoes"><svg viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="32" cy="32" r="22"/><path d="M36 14L24 36h9l-4 14 14-23h-10z"
      fill="#b45309" stroke="none"/></svg>Instalações</button>
    <button type="button" data-aba="terreno" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 50c10-16 20-24 30-24 6 0 10 3 14 8M10 56c12-12 24-18 36-18"/>
      </svg>Terreno</button>
    <button type="button" data-aba="orcamento" data-grupo="orcamento"><svg viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="30" cy="28" r="12"/><path d="M6 48c16 7 36 3 52-12"
      stroke="#5b5ea6"/></svg>Orçamento</button>
    <button type="button" data-aba="apolo" data-grupo="instalacoes"><svg viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="32" cy="32" r="11"/><path d="M32 8v8M32 48v8M8 32h8M48 32h8M15 15l6 6M43 43l6 6M49 15l-6 6M21 43l-6 6"
      stroke="#b45309"/></svg>Solar</button>
    <button type="button" data-aba="naiade" data-grupo="instalacoes"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M6 26c7-6 14-6 21 0s14 6 21 0 8-4 10-2M6 40c7-6 14-6 21 0s14 6 21 0 8-4 10-2"
      stroke="#2e6f73"/></svg>Piscina</button>
    <button type="button" data-aba="flora" data-grupo="acabamentos"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M32 56V30M32 30c-10 0-16-7-16-16 9 0 16 6 16 16zm0 0c10 0 16-7 16-16-9 0-16 6-16 16z"
      stroke="#3f7a5e"/></svg>Flora</button>
    <button type="button" data-aba="acabamentos" data-grupo="acabamentos"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M12 12h40v40H12zM12 25h40M12 38h40M25 12v13M38 25v13M25 38v14"
      stroke="#8a5a3b"/></svg>Acabamentos</button>
    <button type="button" data-aba="piso-teto" data-grupo="acabamentos"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M8 14h48M8 50h48M14 50l10-12h16l10 12M24 38V26h16v12"
      stroke="#46525f"/></svg>Piso e teto</button>
    <button type="button" data-aba="esquadrias" data-grupo="acabamentos"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M12 54V10h18v44M12 54h40M25 33h.1M36 14h18v24H36zM45 14v24"
      stroke="#46525f"/></svg>Esquadrias</button>
    <button type="button" data-aba="cobertura" data-grupo="acabamentos"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M6 34L32 14l26 20M14 30v22h36V30M32 14v38M6 34h52"
      stroke="#46525f"/></svg>Cobertura</button>
    <button type="button" data-aba="fundacao" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M12 14v22M52 14v22M12 36h40M6 48h20l-4-12H10zM38 48h20l-4-12H42z"
      stroke="#46525f"/></svg>Fundação</button>
    <button type="button" data-aba="laje" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M6 22h52M12 22v10M24 22v10M36 22v10M48 22v10M6 40h52M14 40v12M32 40v12M50 40v12"
      stroke="#46525f"/></svg>Laje</button>
    <button type="button" data-aba="escada" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M6 54h12V42h12V30h12V18h16M6 44L42 14h16"
      stroke="#46525f"/></svg>Escada</button>
    <button type="button" data-aba="rampa" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M6 54L44 26h14M6 54h52M14 54V46M30 54V38M44 54V26"
      stroke="#46525f"/></svg>Rampa</button>
    <button type="button" data-aba="pranchas" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 8h44v48H10zM10 44h44M18 16h28M18 24h20M18 32h24"
      stroke="#46525f"/></svg>Pranchas</button>
    <button type="button" data-aba="vento-torre" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M6 22h30a8 8 0 1 0-8-8M6 34h40a8 8 0 1 1-8 8M6 46h22"
      stroke="#1f5fa6"/></svg>Vento e torre</button>
    <button type="button" data-aba="contraventamento-sala" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 54V10h44v44zM10 54L54 10M10 10l44 44" stroke="#1f5fa6"/></svg>Contravent.</button>
    <button type="button" data-aba="carga-vertical" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M8 14h48M32 14v22M20 28l12 12 12-12M8 52h48" stroke="#1f5fa6"/></svg>Carga vert.</button>
    <button type="button" data-aba="resistencia-secoes" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M14 10h36v44H14zM14 32h36M32 10v44" stroke="#1f5fa6"/></svg>Seções RT</button>
    <button type="button" data-aba="armadura-rt" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 18h44M10 32h44M10 46h44M18 12v40M46 12v40" stroke="#1f5fa6"/></svg>Armadura</button>
    <button type="button" data-aba="fundacao-solo-rt" data-grupo="estrutura"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M32 8v22M14 30h36l6 14H8zM8 54h48" stroke="#1f5fa6"/></svg>Fund. solo</button>
    <button type="button" data-aba="pranchas-executivas" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 54V18l22-10 22 10v36M10 54h44M24 54V36h16v18"
      stroke="#1f5fa6"/></svg>Executivas</button>
    <button type="button" data-aba="calculo-rt" data-grupo="calculo-rt"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M14 8h36v48H14zM20 20h24M20 32h24M20 44h14"
      stroke="#1f5fa6"/></svg>Cálculo RT</button>
    <button type="button" data-aba="calculo-disciplinas" data-grupo="calculo-rt"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 14h44M10 28h44M10 42h28M22 8v48M42 8v48"
      stroke="#1f5fa6"/></svg>Disciplinas RT</button>
    <button type="button" data-aba="combinacoes-rt" data-grupo="calculo-rt"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M8 44h48M14 44V24M50 44V24M14 24q18 14 36 0"
      stroke="#1f5fa6"/></svg>Combinações RT</button>
    <button type="button" data-aba="calculo-completo-rt" data-grupo="calculo-rt"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 12h44v40H10zM10 25h44M10 38h44M25 12v40M40 12v40"/></svg>Cálculo completo</button>
    <button type="button" data-aba="orcamento-mensal" data-grupo="orcamento"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M12 10h40v44H12zM12 24h40M12 38h40M26 10v44M40 10v44"/></svg>Orç. mensal</button>
    <button type="button" data-aba="modelo-aberto" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M32 8l22 12v24L32 56 10 44V20zM10 20l22 12 22-12M32 32v24"/></svg>Modelo aberto</button>
    <button type="button" data-aba="mep" data-grupo="instalacoes"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M14 52V22h22v-8M36 36h14M14 36h14"/><circle cx="50" cy="36" r="4"/></svg>MEP</button>
    <button type="button" data-aba="navegacao" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 14h20M10 32h28M10 50h16M44 8l10 10-10 10M44 36l10 10-10 10"/></svg>Navegação</button>
    <button type="button" data-aba="entrega" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M10 22l22-10 22 10v26l-22 10L10 48zM10 22l22 10 22-10M32 32v26"/></svg>Entrega</button>
    <button type="button" data-aba="pacote-pdf" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M18 8h20l10 10v38H18zM38 8v10h10M24 30h16M24 38h16M24 46h10"/></svg>Pacote PDF</button>
    <button type="button" data-aba="primeiro-projeto" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M14 54V14l18-6v40M32 8l18 6v40M14 54h36M22 22h4M22 32h4M40 22h4M40 32h4"/></svg>Primeiro projeto</button>
    <button type="button" data-aba="ensaio-ifc" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M32 8l22 12v24L32 56 10 44V20zM20 32l8 8 16-18"/></svg>Ensaio IFC</button>
    <button type="button" data-aba="ifc-solidos" data-grupo="projeto"><svg viewBox="0 0 64 64" aria-hidden="true">
      <path d="M14 50V26l18-10 18 10v24l-18 10zM14 26l18 10 18-10M32 36v24"/></svg>IFC sólidos</button>
  </nav>
  <div class="ferramentas" role="toolbar" aria-label="Ferramentas">
    <button class="ativa" type="button"><svg viewBox="0 0 24 24">
      <path d="M6 3l13 9-7.5 1.5L8 21z"/></svg>Selecionar</button>
    <button type="button"><svg viewBox="0 0 24 24">
      <path d="M4 18V7l16-2v13zM4 12h16"/></svg>Parede</button>
    <button type="button"><svg viewBox="0 0 24 24">
      <path d="M5 21V4h11v17M5 21h16M13 12h.1"/></svg>Porta</button>
    <button type="button"><svg viewBox="0 0 24 24">
      <rect x="4" y="5" width="16" height="14"/><path d="M4 12h16M12 5v14"/>
      </svg>Janela</button>
    <div class="sep"></div>
    <button type="button"><svg viewBox="0 0 24 24">
      <path d="M4 18h16M12 18V7M7 11l5-4 5 4"/></svg>Nível</button>
    <button type="button"><svg viewBox="0 0 24 24">
      <path d="M4 15h16M4 11v8M20 11v8M8 13l-2 2 2 2M16 13l2 2-2 2"/>
      </svg>Cota</button>
    <button type="button"><svg viewBox="0 0 24 24">
      <path d="M5 4v16M5 12h14M15 8l4 4-4 4"/></svg>Corte</button>
    <button type="button"><svg viewBox="0 0 24 24">
      <rect x="4" y="9" width="16" height="11"/><path d="M4 14h16M9 9V5h6v4"/>
      </svg>Família</button>
  </div>
</div>

<main>
  <aside class="painel esq" aria-label="Navegador do projeto">
    <h2>Navegador do projeto</h2>
    <ul class="arvore">
      <li class="grupo">Vistas</li>
      <li class="item sel">Planta — Térreo</li>
      <li class="item">Planta — Cobertura</li>
      <li class="item">Corte AA</li>
      <li class="item">Fachada frontal</li>
      <li class="grupo">Níveis</li>
      <li class="item" data-sel="parede-cozinha">Térreo <span class="cota">0,00</span></li>
      <li class="item" data-sel="parede-cozinha">Cobertura <span class="cota">2,80</span></li>
      <li class="grupo">Terreno</li>
      <li class="item" data-sel="lote">Lote 10 × 20 m</li>
      <li class="item" data-sel="estrada-acesso">Estrada de acesso</li>
      <li class="item" data-sel="escada-declive">Escada do declive</li>
      <li class="item" data-sel="talude">Talude em bancadas</li>
      <li class="grupo">Famílias</li>
      <li class="item" data-sel="parede-cozinha">Cozinha em L</li>
      <li class="item" data-sel="arvore">Árvore — fundo do lote</li>
      <li class="item" data-sel="arbusto">Arbusto — quintal</li>
      <li class="item" data-sel="banco">Banco — quintal</li>
    </ul>
  </aside>

  <section class="viewport" aria-label="Viewport do projeto">
    <div class="vista-aba"><span>Planta — Térreo</span>
    <span class="fechada">Corte AA</span></div>
    <div class="quadro">
    <svg class="planta" viewBox="0 0 660 600" role="img"
    aria-label="Planta do lote 10 por 20 metros em declive, casa no platô, cozinha em L selecionada, estrada, escada e árvore">
      <defs><pattern id="grade" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M24 0H0v24" fill="none" stroke="#e6eaef" stroke-width="1"/>
      </pattern></defs>
      <rect x="0" y="0" width="660" height="600" fill="url(#grade)"/>

      <!-- cotas do lote -->
      <g stroke="#7c8794" stroke-width="1">
        <line x1="200" y1="34" x2="440" y2="34"/>
        <line x1="200" y1="28" x2="200" y2="44"/><line x1="440" y1="28" x2="440" y2="44"/>
        <line x1="172" y1="50" x2="172" y2="530"/>
        <line x1="166" y1="50" x2="186" y2="50"/><line x1="166" y1="530" x2="186" y2="530"/>
      </g>
      <text x="320" y="26" text-anchor="middle" class="cota-txt">10,00</text>
      <text x="160" y="290" text-anchor="middle" class="cota-txt"
        transform="rotate(-90 160 290)">20,00</text>

      <!-- norte -->
      <g transform="translate(612 52)">
        <circle r="17" fill="none" stroke="#b9c2cc"/>
        <path d="M0 -13 L5 6 L0 2 L-5 6 Z" fill="#46525f"/>
        <text y="32" text-anchor="middle" class="rotulo-suave">N</text>
      </g>

      <!-- lote e curvas -->
      <g class="selecionavel" data-sel="lote">
        <rect x="200" y="50" width="240" height="480" fill="#eef0f2"
          stroke="#333b44" stroke-width="2.4"/>
        <rect class="realce" x="194" y="44" width="252" height="492"/>
      </g>
      {curvas}
      <text x="206" y="66" class="rotulo-suave">fundo · cota 4,00</text>
      <text x="200" y="552" class="rotulo-suave">Rua · cota 0,00 — declive de 20%</text>

      <!-- estrada -->
      <g class="selecionavel" data-sel="estrada-acesso">
        <path d="M232 530 L232 330 Q232 282 272 266" fill="none"
          stroke="#c9d1da" stroke-width="17"/>
        <path d="M232 530 L232 330 Q232 282 272 266" fill="none"
          stroke="#7c8794" stroke-width="1" stroke-dasharray="7 5"/>
        <rect class="realce" x="218" y="258" width="66" height="278"/>
        <text x="222" y="452" class="rotulo-suave"
          transform="rotate(-90 222 452)">Estrada de acesso</text>
      </g>

      <!-- casa no plato -->
      <rect x="248" y="74" width="144" height="120" fill="#ffffff"
        stroke="#23282e" stroke-width="2.2"/>
      <line x1="248" y1="134" x2="392" y2="134" stroke="#b9c2cc"/>
      <text x="320" y="104" text-anchor="middle" class="rotulo">Casa</text>
      <text x="320" y="122" text-anchor="middle" class="rotulo-suave">platô</text>

      <!-- cozinha em L selecionada (parede ancorada) -->
      <g class="selecionavel selecionado" data-sel="parede-cozinha" id="sel-parede">
        <rect x="258" y="152" width="124" height="20" fill="#dbe7f3"
          stroke="#46525f"/>
        <rect x="258" y="152" width="20" height="34" fill="#dbe7f3"
          stroke="#46525f"/>
        <line x1="258" y1="150" x2="382" y2="150" stroke="#1f5fa6"
          stroke-width="3"/>
        <text x="288" y="166" class="rotulo-suave">pia · fogão · canto</text>
        <rect class="realce" x="250" y="142" width="140" height="52"/>
        <rect class="alca" x="246" y="138" width="8" height="8"/>
        <rect class="alca" x="386" y="138" width="8" height="8"/>
        <rect class="alca" x="246" y="190" width="8" height="8"/>
        <rect class="alca" x="386" y="190" width="8" height="8"/>
      </g>
      <text x="320" y="216" text-anchor="middle" class="rotulo-suave">
        Cozinha em L — parede selecionada</text>

      <!-- escada -->
      <g class="selecionavel" data-sel="escada-declive">
        <rect x="398" y="256" width="30" height="140" fill="#ffffff"
          stroke="#7c8794"/>
        {degraus}
        <rect class="realce" x="392" y="250" width="42" height="152"/>
      </g>
      <text x="448" y="318" class="rotulo">Escada do declive</text>
      <text x="448" y="336" class="rotulo-suave">24 degraus · 2 lances</text>

      <!-- arvore -->
      <g class="selecionavel" data-sel="arvore">
        <circle cx="414" cy="92" r="21" fill="#d7dee6" stroke="#7c8794"/>
        <circle cx="414" cy="92" r="3.4" fill="#46525f"/>
        <rect class="realce" x="388" y="66" width="52" height="52"/>
      </g>
      <text x="448" y="90" class="rotulo">Árvore</text>
      <text x="448" y="108" class="rotulo-suave">espécie sem fonte</text>

      <!-- copa do caso ficticio: sobrepoe a casa, nao escondida -->
      <circle cx="414" cy="92" r="43" fill="none" stroke="#b45309"
        stroke-width="1.2" stroke-dasharray="5 4"/>
      <text x="448" y="126" class="rotulo-suave">copa do caso sobrepõe a casa</text>

      <!-- arbusto e banco: familias instanciadas no lote -->
      <g class="selecionavel" data-sel="arbusto">
        <circle cx="282" cy="290" r="13" fill="#d7dee6" stroke="#7c8794"/>
        <circle cx="282" cy="290" r="2.6" fill="#46525f"/>
        <rect class="realce" x="264" y="272" width="36" height="36"/>
      </g>
      <text x="302" y="294" class="rotulo-suave">Arbusto</text>
      <g class="selecionavel" data-sel="banco">
        <rect x="302" y="306" width="36" height="12" fill="#ffffff"
          stroke="#7c8794"/>
        <line x1="302" y1="312" x2="338" y2="312" stroke="#b9c2cc"/>
        <rect class="realce" x="296" y="300" width="48" height="24"/>
      </g>
      <text x="344" y="316" class="rotulo-suave">Banco</text>

      <!-- talude -->
      <g class="selecionavel" data-sel="talude">
        <path d="M300 470 h110 M312 486 h98 M324 502 h86" stroke="#7c8794"
          stroke-width="1.6"/>
        <rect class="realce" x="294" y="460" width="122" height="52"/>
      </g>
      <text x="448" y="482" class="rotulo">Talude</text>
      <text x="448" y="500" class="rotulo-suave">3 bancadas com berma</text>

      <!-- overlays de disciplina: mesmo modelo, leitura por aba -->
      <g class="overlay" id="overlay-estrutura">
        <rect x="254" y="146" width="10" height="10" fill="#fff" stroke="#b45309" stroke-width="2"/>
        <line x1="258" y1="144" x2="382" y2="144" stroke="#b45309" stroke-width="2.4"/>
        <text x="252" y="138" class="rotulo-suave">pilar e viga na parede</text>
      </g>
      <g class="overlay" id="overlay-instalacoes">
        <circle cx="300" cy="162" r="5" fill="#fff" stroke="#b45309" stroke-width="2"/>
        <circle cx="268" cy="162" r="5" fill="#fff" stroke="#2e6f73" stroke-width="2"/>
        <text x="252" y="138" class="rotulo-suave">tomada e ponto de água</text>
      </g>
      <g class="overlay" id="overlay-apolo">
        <rect x="292" y="96" width="56" height="28" fill="#f3e2cf" stroke="#b45309" stroke-width="2"/>
        <line x1="306" y1="96" x2="306" y2="124" stroke="#b45309"/>
        <line x1="320" y1="96" x2="320" y2="124" stroke="#b45309"/>
        <line x1="334" y1="96" x2="334" y2="124" stroke="#b45309"/>
        <text x="252" y="90" class="rotulo-suave">painel solar na cobertura</text>
      </g>
      <g class="overlay" id="overlay-naiade">
        <rect x="262" y="356" width="84" height="56" fill="#dcebec" stroke="#2e6f73" stroke-width="2"/>
        <text x="262" y="350" class="rotulo-suave">piscina — espelho de água</text>
      </g>
      <g class="overlay" id="overlay-flora">
        <circle cx="282" cy="290" r="24" fill="none" stroke="#3f7a5e" stroke-width="1.6" stroke-dasharray="5 4"/>
        <text x="252" y="262" class="rotulo-suave">copa e canteiro</text>
      </g>
      <g class="overlay" id="overlay-mep">
        <circle cx="320" cy="162" r="5" fill="#fff" stroke="#b45309" stroke-width="2"/>
        <rect x="356" y="96" width="22" height="16" fill="#fff" stroke="#2e6f73" stroke-width="2"/>
        <text x="252" y="138" class="rotulo-suave">luminária e caixa-d'água</text>
      </g>
      <g class="overlay" id="overlay-acabamentos">
        <rect x="254" y="150" width="128" height="7" fill="#dcebec" stroke="#2e6f73" stroke-width="1.6"/>
        <line x1="270" y1="150" x2="270" y2="157" stroke="#2e6f73"/>
        <line x1="302" y1="150" x2="302" y2="157" stroke="#2e6f73"/>
        <line x1="334" y1="150" x2="334" y2="157" stroke="#2e6f73"/>
        <rect x="312" y="143" width="14" height="7" fill="#fff" stroke="#46525f" stroke-width="1.6"/>
        <line x1="254" y1="161" x2="382" y2="161" stroke="#8a5a3b" stroke-width="2.4"/>
        <text x="252" y="138" class="rotulo-suave">cerâmica, nicho, ripado e rodapé na parede</text>
      </g>
      <g class="overlay" id="overlay-piso-teto">
        <rect x="258" y="152" width="124" height="34" fill="#f3e2cf" fill-opacity="0.55" stroke="#8a5a3b" stroke-width="1.6"/>
        <line x1="289" y1="152" x2="289" y2="186" stroke="#8a5a3b"/>
        <line x1="320" y1="152" x2="320" y2="186" stroke="#8a5a3b"/>
        <line x1="351" y1="152" x2="351" y2="186" stroke="#8a5a3b"/>
        <line x1="258" y1="169" x2="382" y2="169" stroke="#8a5a3b"/>
        <rect x="262" y="156" width="116" height="26" fill="none" stroke="#46525f" stroke-dasharray="4 3"/>
        <text x="252" y="138" class="rotulo-suave">piso, soleira, forro e sanca na cozinha</text>
      </g>
      <g class="overlay" id="overlay-esquadrias">
        <rect x="266" y="146" width="32" height="8" fill="#fff" stroke="#46525f" stroke-width="1.8"/>
        <path d="M266 154a32 32 0 0 0 32 32" fill="none" stroke="#46525f" stroke-dasharray="4 3"/>
        <line x1="266" y1="154" x2="298" y2="186" stroke="#46525f"/>
        <rect x="320" y="146" width="54" height="8" fill="#dcebec" stroke="#2e6f73" stroke-width="1.8"/>
        <line x1="347" y1="146" x2="347" y2="154" stroke="#2e6f73"/>
        <text x="252" y="138" class="rotulo-suave">porta, janela, peitoril e tela na parede</text>
      </g>
      <g class="overlay" id="overlay-cobertura">
        <rect x="240" y="132" width="160" height="68" fill="#f3e2cf" fill-opacity="0.45" stroke="#8a5a3b" stroke-width="1.8"/>
        <line x1="240" y1="166" x2="400" y2="166" stroke="#8a5a3b" stroke-width="2.2"/>
        <line x1="240" y1="132" x2="400" y2="132" stroke="#2e6f73" stroke-width="2.4"/>
        <line x1="240" y1="200" x2="400" y2="200" stroke="#2e6f73" stroke-width="2.4"/>
        <text x="244" y="193" class="rotulo-suave">telhado duas águas, cumeeira e calhas</text>
      </g>
      <g class="overlay" id="overlay-fundacao">
        <rect x="258" y="152" width="124" height="34" fill="none" stroke="#46525f" stroke-width="1.8" stroke-dasharray="6 3"/>
        <rect x="250" y="144" width="16" height="16" fill="#fff" stroke="#b45309" stroke-width="2"/>
        <rect x="374" y="144" width="16" height="16" fill="#fff" stroke="#b45309" stroke-width="2"/>
        <rect x="250" y="178" width="16" height="16" fill="#fff" stroke="#b45309" stroke-width="2"/>
        <rect x="374" y="178" width="16" height="16" fill="#fff" stroke="#b45309" stroke-width="2"/>
        <text x="252" y="138" class="rotulo-suave">sapatas e baldrame sob a cozinha</text>
      </g>
      <g class="overlay" id="overlay-laje">
        <rect x="258" y="152" width="124" height="34" fill="#dbe7f3" fill-opacity="0.55" stroke="#46525f" stroke-width="1.8"/>
        <line x1="274" y1="152" x2="274" y2="186" stroke="#46525f"/>
        <line x1="289" y1="152" x2="289" y2="186" stroke="#46525f"/>
        <line x1="305" y1="152" x2="305" y2="186" stroke="#46525f"/>
        <line x1="320" y1="152" x2="320" y2="186" stroke="#46525f"/>
        <line x1="336" y1="152" x2="336" y2="186" stroke="#46525f"/>
        <line x1="351" y1="152" x2="351" y2="186" stroke="#46525f"/>
        <line x1="367" y1="152" x2="367" y2="186" stroke="#46525f"/>
        <text x="252" y="138" class="rotulo-suave">laje treliçada e vigotas sobre a cozinha</text>
      </g>
      <g class="overlay" id="overlay-escada">
        <rect x="262" y="158" width="112" height="22" fill="#e8eef4" fill-opacity="0.7" stroke="#46525f" stroke-width="1.8"/>
        <line x1="270" y1="158" x2="270" y2="180" stroke="#46525f"/>
        <line x1="278" y1="158" x2="278" y2="180" stroke="#46525f"/>
        <line x1="286" y1="158" x2="286" y2="180" stroke="#46525f"/>
        <line x1="294" y1="158" x2="294" y2="180" stroke="#46525f"/>
        <line x1="302" y1="158" x2="302" y2="180" stroke="#46525f"/>
        <line x1="310" y1="158" x2="310" y2="180" stroke="#46525f"/>
        <line x1="318" y1="158" x2="318" y2="180" stroke="#46525f"/>
        <line x1="326" y1="158" x2="326" y2="180" stroke="#46525f"/>
        <line x1="334" y1="158" x2="334" y2="180" stroke="#46525f"/>
        <line x1="342" y1="158" x2="342" y2="180" stroke="#46525f"/>
        <line x1="350" y1="158" x2="350" y2="180" stroke="#46525f"/>
        <line x1="358" y1="158" x2="358" y2="180" stroke="#46525f"/>
        <line x1="366" y1="158" x2="366" y2="180" stroke="#46525f"/>
        <line x1="374" y1="158" x2="374" y2="180" stroke="#46525f"/>
        <line x1="262" y1="169" x2="374" y2="169" stroke="#b45309" stroke-width="1.6"/>
        <path d="M366 164l8 5-8 5" fill="none" stroke="#b45309" stroke-width="1.6"/>
        <text x="252" y="138" class="rotulo-suave">escada interna, lance reto e degraus</text>
      </g>
      <g class="overlay" id="overlay-rampa">
        <rect x="256" y="232" width="46" height="20" fill="#e8eef4" fill-opacity="0.7" stroke="#46525f" stroke-width="1.8"/>
        <rect x="302" y="232" width="18" height="20" fill="#fff" stroke="#46525f" stroke-width="1.8"/>
        <rect x="320" y="232" width="46" height="20" fill="#e8eef4" fill-opacity="0.7" stroke="#46525f" stroke-width="1.8"/>
        <line x1="256" y1="236" x2="366" y2="236" stroke="#7c8794" stroke-width="1.4"/>
        <line x1="256" y1="248" x2="366" y2="248" stroke="#7c8794" stroke-width="1.4"/>
        <line x1="262" y1="242" x2="360" y2="242" stroke="#b45309" stroke-width="1.6" stroke-dasharray="5 3"/>
        <path d="M352 237l8 5-8 5" fill="none" stroke="#b45309" stroke-width="1.6"/>
        <text x="252" y="226" class="rotulo-suave">rampa de acesso, lances e patamar</text>
      </g>
      <g class="overlay" id="overlay-pranchas">
        <rect x="250" y="140" width="140" height="56" fill="#ffffff" fill-opacity="0.75" stroke="#23282e" stroke-width="1.8"/>
        <rect x="258" y="152" width="124" height="34" fill="none" stroke="#46525f" stroke-width="1.4"/>
        <line x1="258" y1="152" x2="382" y2="152" stroke="#b45309" stroke-width="2.2"/>
        <line x1="258" y1="186" x2="382" y2="186" stroke="#b45309" stroke-width="2.2"/>
        <rect x="253" y="147" width="10" height="10" fill="#23282e"/>
        <rect x="377" y="147" width="10" height="10" fill="#23282e"/>
        <rect x="253" y="181" width="10" height="10" fill="#23282e"/>
        <rect x="377" y="181" width="10" height="10" fill="#23282e"/>
        <rect x="348" y="188" width="34" height="8" fill="#fff" stroke="#46525f"/>
        <text x="252" y="207" class="rotulo-suave">folha estrutural, vigas e pilares do cálculo</text>
      </g>
      <g class="overlay" id="overlay-vento-torre">
        <g stroke="#1f5fa6" stroke-width="2">
          <line x1="205" y1="150" x2="244" y2="150"/>
          <line x1="205" y1="168" x2="244" y2="168"/>
          <line x1="205" y1="186" x2="244" y2="186"/>
        </g>
        <g fill="#1f5fa6">
          <path d="M250 150l-8-4v8z"/><path d="M250 168l-8-4v8z"/>
          <path d="M250 186l-8-4v8z"/>
        </g>
        <rect x="356" y="140" width="26" height="56" fill="#f3e2cf"
          stroke="#23282e" stroke-width="1.8"/>
        <line x1="356" y1="158" x2="382" y2="158" stroke="#b45309" stroke-width="1.6"/>
        <line x1="356" y1="178" x2="382" y2="178" stroke="#46525f"/>
        <text x="252" y="224" class="rotulo-suave">vento na fachada e torre quente na cozinha</text>
      </g>
      <g class="overlay" id="overlay-contraventamento-sala">
        <g stroke="#1f5fa6" stroke-width="2">
          <line x1="252" y1="196" x2="382" y2="140"/>
          <line x1="252" y1="140" x2="382" y2="196" stroke-dasharray="5 3"/>
        </g>
        <rect x="252" y="182" width="76" height="14" fill="#e8d5bd" stroke="#46525f"/>
        <rect x="356" y="140" width="26" height="56" fill="#f3e2cf" stroke="#23282e" stroke-width="1.8"/>
        <line x1="328" y1="196" x2="356" y2="196" stroke="#b45309" stroke-width="2.4"/>
        <text x="252" y="224" class="rotulo-suave">contraventamento em X, cozinha inteira e vão vivo de 700 mm</text>
      </g>
      <g class="overlay" id="overlay-carga-vertical">
        <g stroke="#1f5fa6" stroke-width="2">
          <line x1="285" y1="118" x2="285" y2="142"/>
          <line x1="350" y1="118" x2="350" y2="142"/>
          <line x1="252" y1="196" x2="382" y2="140"/>
        </g>
        <g fill="#1f5fa6">
          <path d="M285 148l-5-8h10z"/><path d="M350 148l-5-8h10z"/>
        </g>
        <polyline points="252,196 300,196 348,168 382,168" fill="none"
          stroke="#2e6f73" stroke-width="2"/>
        <text x="252" y="238" class="rotulo-suave">carga da cobertura, escada e rampa até a fundação · 93,32 kN</text>
      </g>
      <g class="overlay" id="overlay-resistencia-secoes">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <rect x="252" y="140" width="130" height="56"/>
          <line x1="252" y1="168" x2="382" y2="168" stroke-dasharray="5 3"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">demanda pronta · seção e resistência do RT · EST-06</text>
      </g>
      <g class="overlay" id="overlay-armadura-rt">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <rect x="252" y="140" width="130" height="56"/>
          <line x1="262" y1="152" x2="372" y2="152"/>
          <line x1="262" y1="168" x2="372" y2="168"/>
          <line x1="262" y1="184" x2="372" y2="184"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">quadro P1-P3 · bitola e cobrimento do RT · EST-07</text>
      </g>
      <g class="overlay" id="overlay-fundacao-solo-rt">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <rect x="252" y="140" width="130" height="56"/>
          <line x1="252" y1="182" x2="382" y2="182" stroke-dasharray="5 3"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">sapata e solo do RT · sondagem declarada · EST-08</text>
      </g>
      <g class="overlay" id="overlay-pranchas-executivas">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <rect x="252" y="140" width="130" height="56"/>
          <path d="M252 140l65-24 65 24"/>
          <rect x="300" y="162" width="34" height="34" stroke-dasharray="5 3"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">fachadas e dobra do RT · índice de 16 folhas · ARQ-01/EST-09</text>
      </g>
      <g class="overlay" id="overlay-calculo-rt">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <rect x="252" y="140" width="130" height="56"/>
          <line x1="262" y1="156" x2="372" y2="156"/>
          <line x1="262" y1="170" x2="372" y2="170"/>
          <line x1="262" y1="184" x2="340" y2="184"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">quadro de cálculo do RT · índice de 17 folhas · EST-10</text>
      </g>
      <g class="overlay" id="overlay-calculo-disciplinas">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <rect x="252" y="140" width="130" height="56"/>
          <line x1="252" y1="159" x2="382" y2="159"/>
          <line x1="252" y1="178" x2="382" y2="178"/>
          <line x1="295" y1="140" x2="295" y2="196"/>
          <line x1="339" y1="140" x2="339" y2="196"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">quadro geral das disciplinas · índice de 20 folhas · CAL-01</text>
      </g>
      <g class="overlay" id="overlay-combinacoes-rt">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <line x1="252" y1="196" x2="382" y2="196"/>
          <line x1="262" y1="196" x2="262" y2="160"/>
          <line x1="372" y1="196" x2="372" y2="160"/>
          <path d="M262 160 Q317 196 372 160"/>
          <line x1="252" y1="212" x2="382" y2="212"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">combinações e vãos do RT · índice de 22 folhas · EST-11</text>
      </g>
      <g class="overlay" id="overlay-calculo-completo-rt">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <rect x="252" y="140" width="130" height="56"/>
          <line x1="252" y1="154" x2="382" y2="154"/>
          <line x1="252" y1="168" x2="382" y2="168"/>
          <line x1="252" y1="182" x2="382" y2="182"/>
          <line x1="285" y1="140" x2="285" y2="196"/>
          <line x1="317" y1="140" x2="317" y2="196"/>
          <line x1="350" y1="140" x2="350" y2="196"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">consolidado completo das disciplinas · índice de 27 folhas · CAL-03</text>
      </g>
      <g class="overlay" id="overlay-orcamento-mensal">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <rect x="252" y="140" width="130" height="56"/>
          <line x1="252" y1="154" x2="382" y2="154"/>
          <line x1="252" y1="168" x2="382" y2="168"/>
          <line x1="252" y1="182" x2="382" y2="182"/>
          <line x1="295" y1="140" x2="295" y2="196"/>
          <line x1="339" y1="140" x2="339" y2="196"/>
        </g>
        <text x="252" y="238" class="rotulo-suave">base mensal importada · índice de 29 folhas · ORC-02</text>
      </g>
      <g class="overlay" id="overlay-modelo-aberto">
        <g fill="none" stroke="#1f5fa6" stroke-width="2">
          <path d="M317 128l52 26v52l-52 26-52-26v-52z"/>
          <path d="M265 154l52 26 52-26M317 180v52"/>
        </g>
        <text x="252" y="248" class="rotulo-suave">arquivo aberto lido de volta · índice de 31 folhas · IFC-02</text>
      </g>
      <g class="overlay" id="overlay-navegacao">
        <g fill="none" stroke="#46525f" stroke-width="1.6">
          <rect x="248" y="120" width="150" height="86" rx="4"/>
          <path d="M248 142h150M248 164h150M248 186h150M298 120v86M348 120v86"/>
        </g>
        <text x="232" y="228" class="rotulo-suave">disciplinas agrupadas · índice de 33 folhas · INT-01</text>
      </g>
      <g class="overlay" id="overlay-entrega">
        <g fill="none" stroke="#46525f" stroke-width="1.6">
          <path d="M317 116l58 26v58l-58 26-58-26v-58zM259 142l58 26 58-26M317 168v58"/>
        </g>
        <text x="226" y="244" class="rotulo-suave">pacote do projeto · índice de 35 folhas · ENT-01</text>
      </g>
      <g class="overlay" id="overlay-pacote-pdf">
        <g fill="none" stroke="#46525f" stroke-width="1.6">
          <path d="M282 104h52l24 24v92h-76zM334 104v24h24M296 150h48M296 170h48M296 190h32"/>
        </g>
        <text x="218" y="244" class="rotulo-suave">pranchas em PDF A3 · índice de 37 folhas · PDF-01</text>
      </g>
      <g class="overlay" id="overlay-ensaio-ifc">
        <g fill="none" stroke="#46525f" stroke-width="1.6">
          <path d="M470 360l60-34 60 34v68l-60 34-60-34zM470 360l60 34 60-34M530 394v68"/>
          <path d="M508 394l16 16 30-34"/>
        </g>
        <text x="214" y="244" class="rotulo-suave">ensaio do arquivo aberto · índice de 41 folhas · ENS-01</text>
      </g>
      <g class="overlay" id="overlay-ifc-solidos">
        <g fill="none" stroke="#46525f" stroke-width="1.6">
          <path d="M470 428v-68l60-34 60 34v68l-60 34zM470 360l60 34 60-34M530 394v68"/>
          <path d="M486 420h88M486 404h88"/>
        </g>
        <text x="214" y="244" class="rotulo-suave">sólidos e tipos do arquivo aberto · índice de 43 folhas · GEO-01</text>
      </g>
      <g class="overlay" id="overlay-primeiro-projeto">
        <g fill="none" stroke="#46525f" stroke-width="1.6">
          <path d="M470 360h120M470 360l12-12M590 360l-12-12M490 374v-28M530 374v-44M570 374v-60"/>
          <circle cx="490" cy="332" r="5"/><circle cx="530" cy="316" r="5"/><circle cx="570" cy="300" r="5"/>
        </g>
        <text x="214" y="244" class="rotulo-suave">começo guiado em 5 etapas · índice de 39 folhas · ONB-01</text>
      </g>
      <g class="overlay" id="overlay-orcamento">
        <text x="252" y="138" class="rotulo-suave">quantidades do modelo</text>
      </g>

      <!-- escala grafica -->
      <g transform="translate(478 552)">
        <rect width="48" height="6" fill="#333b44"/>
        <rect x="48" width="48" height="6" fill="#fff" stroke="#333b44"/>
        <text y="-5" class="rotulo-suave">0</text>
        <text x="42" y="-5" class="rotulo-suave">2 m</text>
        <text x="90" y="-5" class="rotulo-suave">4 m</text>
      </g>
    </svg>
    </div>
  </section>

  <aside class="painel dir" aria-label="Propriedades">
    <h2>Propriedades</h2>
    <div class="prop-cab"><b id="prop-titulo"></b><span id="prop-tipo"></span></div>
    <table class="prop"><tbody id="prop-corpo"></tbody></table>
    <div class="editar" id="editar-nivel">
      <label for="cota-cobertura">Editar cota da Cobertura (m)</label>
      <input id="cota-cobertura" type="number" step="0.10" min="2.10" value="2.80">
      <p>A altura da parede deriva dos níveis e a área recalcula na hora.</p>
    </div>
    <div class="aviso" id="prop-aviso"></div>
    <div class="minerva-cartao">{MINERVA}
      <div><b>Minerva</b>
      <span>Reviso o modelo com você e aponto o que pede decisão do RT.
      Nada muda sem a sua aprovação.</span></div>
    </div>
  </aside>
</main>

<footer class="estado">
  <span><b>Anteprojeto</b> · executivo só com responsável técnico e ART ou RRT</span>
  <span>Escala 1:100</span><span>Unidade: m</span>
  <span>Valores do caso fictício de conferência</span>
  <span>Mapa: © OpenStreetMap contributors (ODbL)</span>
</footer>

<script>
const FICHAS = {json.dumps(FICHAS, ensure_ascii=False)};
const DISCIPLINAS = {json.dumps(DISCIPLINAS, ensure_ascii=False)};
let cotaCobertura = 2.80;
const fmt = v => v.toFixed(2).replace(".", ",");
function mostrar(id) {{
  const f = FICHAS[id]; if (!f) return;
  document.getElementById("prop-titulo").textContent = f.titulo;
  document.getElementById("prop-tipo").textContent = f.tipo;
  document.getElementById("prop-aviso").textContent = f.aviso;
  const corpo = document.getElementById("prop-corpo");
  corpo.innerHTML = "";
  f.campos.forEach(([k, v]) => {{
    const tr = document.createElement("tr");
    const td1 = document.createElement("td"); td1.textContent = k;
    const td2 = document.createElement("td");
    td2.textContent = v.replace("{{altura}}", fmt(cotaCobertura))
      .replace("{{area}}", fmt(3.6 * cotaCobertura));
    td2.dataset.campo = k;
    if (v.includes("ausente")) td2.className = "ausente";
    tr.append(td1, td2); corpo.appendChild(tr);
  }});
  document.getElementById("editar-nivel").style.display =
    id === "parede-cozinha" ? "" : "none";
  document.querySelectorAll("g.selecionavel").forEach(g =>
    g.classList.toggle("selecionado", g.dataset.sel === id));
}}
document.querySelectorAll("[data-sel]").forEach(el =>
  el.addEventListener("click", ev => {{
    ev.stopPropagation(); mostrar(el.dataset.sel);
  }}));
document.getElementById("cota-cobertura").addEventListener("input", ev => {{
  const cota = parseFloat(ev.target.value);
  if (!(cota > 0)) return;
  cotaCobertura = cota;
  const altura = cota, area = 3.6 * cota;
  document.querySelectorAll("#prop-corpo td[data-campo]").forEach(td => {{
    if (td.dataset.campo === "Nível topo")
      td.textContent = "Cobertura · cota " + fmt(cota) + " m";
    if (td.dataset.campo.startsWith("Altura"))
      td.textContent = fmt(altura) + " m";
    if (td.dataset.campo === "Área")
      td.textContent = fmt(area) + " m²";
  }});
}});
function mostrarGrupo(grupo) {{
  document.querySelectorAll("[data-grupo-btn]").forEach(b => {{
    const ativa = b.dataset.grupoBtn === grupo;
    b.classList.toggle("ativa", ativa);
    b.setAttribute("aria-selected", ativa ? "true" : "false");
  }});
  document.querySelectorAll("[data-aba]").forEach(b =>
    b.hidden = b.dataset.grupo !== grupo);
}}
function mostrarDisciplina(aba) {{
  const botao = document.querySelector('[data-aba="' + aba + '"]');
  if (botao) mostrarGrupo(botao.dataset.grupo);
  document.querySelectorAll("[data-aba]").forEach(b => {{
    b.classList.toggle("ativa", b.dataset.aba === aba);
    b.setAttribute("aria-selected",
      b.dataset.aba === aba ? "true" : "false");
  }});
  document.querySelectorAll(".overlay").forEach(o =>
    o.classList.toggle("visivel", o.id === "overlay-" + aba));
  if (aba === "arquitetura") {{ mostrar("parede-cozinha"); return; }}
  const f = DISCIPLINAS[aba]; if (!f) return;
  document.getElementById("prop-titulo").textContent = f.titulo;
  document.getElementById("prop-tipo").textContent = f.tipo;
  document.getElementById("prop-aviso").textContent = f.aviso;
  const corpo = document.getElementById("prop-corpo");
  corpo.innerHTML = "";
  f.campos.forEach(([k, v]) => {{
    const tr = document.createElement("tr");
    const td1 = document.createElement("td"); td1.textContent = k;
    const td2 = document.createElement("td");
    td2.textContent = v.replace("{{altura}}", fmt(cotaCobertura))
      .replace("{{area}}", fmt(3.6 * cotaCobertura));
    td2.dataset.campo = k;
    if (td2.textContent.includes("ausente")) td2.className = "ausente";
    tr.append(td1, td2); corpo.appendChild(tr);
  }});
  document.getElementById("editar-nivel").style.display = "none";
}}
document.querySelectorAll("[data-aba]").forEach(b =>
  b.addEventListener("click", () => mostrarDisciplina(b.dataset.aba)));
document.querySelectorAll("[data-grupo-btn]").forEach(b =>
  b.addEventListener("click", () => {{
    mostrarGrupo(b.dataset.grupoBtn);
    const atual = document.querySelector("[data-aba].ativa");
    if (!atual || atual.dataset.grupo !== b.dataset.grupoBtn) {{
      const primeira = document.querySelector(
        '[data-aba][data-grupo="' + b.dataset.grupoBtn + '"]');
      if (primeira) mostrarDisciplina(primeira.dataset.aba);
    }}
  }}));
const semAcento = t => t.toLowerCase().normalize("NFD")
  .replace(/[\u0300-\u036f]/g, "");
document.getElementById("busca-disciplina")
  .addEventListener("keydown", ev => {{
    if (ev.key !== "Enter") return;
    const termo = semAcento(ev.target.value.trim());
    if (!termo) return;
    const alvo = [...document.querySelectorAll("[data-aba]")]
      .find(b => semAcento(b.textContent).includes(termo) ||
                 semAcento(b.dataset.aba).includes(termo));
    if (alvo) {{ mostrarDisciplina(alvo.dataset.aba); alvo.focus(); }}
  }});
document.querySelector(".abas").addEventListener("keydown", ev => {{
  if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(ev.key))
    return;
  const visiveis = [...document.querySelectorAll("[data-aba]")]
    .filter(b => !b.hidden);
  const i = visiveis.indexOf(document.activeElement);
  if (i < 0) return;
  ev.preventDefault();
  const j = ev.key === "Home" ? 0
    : ev.key === "End" ? visiveis.length - 1
    : (i + (ev.key === "ArrowRight" ? 1 : -1) + visiveis.length)
      % visiveis.length;
  visiveis[j].focus();
  mostrarDisciplina(visiveis[j].dataset.aba);
}});
mostrarGrupo("projeto");
mostrar("parede-cozinha");
</script>
</body></html>"""

if __name__ == "__main__":
    destino = Path(__file__).parent / "index.html"
    destino.write_text(HTML, encoding="utf-8")
    print("viewport gravada:", destino, len(HTML), "bytes")
