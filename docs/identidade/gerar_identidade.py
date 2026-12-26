#!/usr/bin/env python3
"""Identidade vigente do produto (aprovada pelo dono em 26/12/2026,
proposta da rodada 22) — gera logos dos modulos e avatar da Minerva
em grafite/aco com acentos por disciplina e coracao aceso ambar.
Gestos herdados da rodada 14; identidade pessoal de conteudo/
Instagram (Cartografia do Passo) fora. Sem push nesta rodada:
PR#1 segue draft aguardando check. Grade 64, traco 4 ponta
redonda, sem imagem embutida/degrade/sombra. Rodar de novo
reproduz os mesmos arquivos, byte a byte."""
from __future__ import annotations

import hashlib
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent
TINTA = "#23282e"      # grafite de trabalho (texto/desenho)
AZUL = "#1f5fa6"       # azul-aco: selecao, arquitetura
PETROLEO = "#2e6f73"   # instalacoes (agua/clima)
VERDE_TEC = "#3f7a5e"  # terreno/flora como dado, dessaturado
AMBAR = "#b45309"      # energia e coracao aceso, contido
VIOLETA = "#5b5ea6"    # orcamento/intercambio, acinzentado
CLARO = "#eef1f5"      # tinta sobre fundo escuro
VERDE = VERDE_TEC
ROXO = VIOLETA
AMARELO = AMBAR
OSSO = CLARO


def svg(corpo, titulo):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
        f'role="img" aria-label="{titulo}">\n'
        f"<title>{titulo}</title>\n"
        f'<g fill="none" stroke="{TINTA}" stroke-width="4" '
        'stroke-linecap="round" stroke-linejoin="round">\n'
        f"{corpo}\n</g>\n</svg>\n")


def chama(x, y, escala, cor):
    return (f'<path d="M{x} {y}c{3*escala} {-5*escala} {6*escala} '
            f'{-6*escala} {6*escala} {-11*escala}c{4*escala} '
            f'{4*escala} {6*escala} {7*escala} {6*escala} '
            f'{11*escala}c0 {5*escala} {-3*escala} {8*escala} '
            f'{-6*escala} {8*escala}s{-6*escala} {-3*escala} '
            f'{-6*escala} {-8*escala}z" fill="{cor}" stroke="none"/>')


def coracao(cx, cy, s, cor):
    return (f'<path d="M{cx} {cy+7*s}C{cx-9*s} {cy} {cx-7*s} '
            f'{cy-7*s} {cx-3.5*s} {cy-7*s}c{2*s} 0 {3.5*s} {1.2*s} '
            f'{3.5*s} {3*s}c0 {-1.8*s} {1.5*s} {-3*s} {3.5*s} {-3*s}'
            f'c{3.5*s} 0 {5.5*s} {7*s} {-3.5*s} {14*s}z" '
            f'fill="{cor}" stroke="none"/>')


# nome: (título, desenho) — metáfora do mapa de módulos, um gesto só
LOGOS = {
    "vesta": ("Vesta, arquitetura",
              '<path d="M10 30L32 12l22 18"/><path d="M16 27v25h32V27"/>'
              + chama(26, 40, 1, AMARELO)),
    "vulcano": ("Vulcano, estrutura",
                '<path d="M8 52h48"/><path d="M14 52l10-26h16l10 26"/>'
                '<path d="M24 26l8 10 8-10"/>'
                + chama(26, 12, 0.9, AMARELO)),
    "jupiter": ("Jupiter, elétrica",
                '<circle cx="32" cy="32" r="22"/>'
                f'<path d="M36 14L24 36h9l-4 14 14-23h-10z" '
                f'fill="{AMARELO}" stroke="none"/>'),
    "netuno": ("Netuno, hidráulica",
               '<path d="M18 10v14a14 14 0 0 0 28 0V10"/>'
               '<path d="M32 38v14"/><path d="M18 10l-4-4M18 10l4-4'
               'M46 10l-4-4M46 10l4-4"/>'
               f'<path d="M10 56c6-4 12-4 18 0s12 4 18 0 8-3 8-3" '
               f'stroke="{PETROLEO}"/>'),
    "mep": ("MEP, incêndio e climatização",
            '<path d="M32 8l18 6v16c0 13-8 21-18 26C22 51 14 43 14 '
            '30V14z"/>' + chama(26, 34, 1, AMARELO)),
    "flora": ("Flora, jardinagem",
              '<path d="M32 54V34"/>'
              f'<path d="M32 34C32 22 24 14 12 14c0 12 8 20 20 20z" '
              f'fill="{VERDE_TEC}" stroke="none"/>'
              '<path d="M32 30c0-10 7-17 18-17 0 11-7 17-18 17z"/>'),
    "naiade": ("Naiade, piscinas e lagos",
               f'<path d="M8 26c8-6 16-6 24 0s16 6 24 0" '
               f'stroke="{PETROLEO}"/>'
               '<path d="M8 40c8-6 16-6 24 0s16 6 24 0"/>'
               '<path d="M14 52h36"/>'),
    "apolo": ("Apolo, solar",
              f'<circle cx="32" cy="32" r="11" fill="{AMARELO}" '
              'stroke="none"/>'
              '<path d="M32 8v7M32 49v7M8 32h7M49 32h7M15 15l5 5'
              'M44 44l5 5M49 15l-5 5M20 44l-5 5"/>'),
    "topos": ("Topos, terreno",
              '<path d="M10 50c10-16 20-24 30-24 6 0 10 3 14 8"/>'
              '<path d="M10 56c12-12 24-18 36-18"/>'
              f'<circle cx="46" cy="16" r="5" fill="{VERDE_TEC}" '
              'stroke="none"/>'),
    "stadium": ("Stadium, esporte",
                '<rect x="8" y="16" width="48" height="32" rx="16"/>'
                '<circle cx="32" cy="32" r="7"/>'
                '<path d="M14 24a10 10 0 0 1 0 16M50 24a10 10 0 0 0 0 16"/>'),
    "saturno": ("Saturno, quantidades e orçamento",
                '<circle cx="30" cy="28" r="12"/>'
                f'<path d="M6 48c16 7 36 3 52-12" stroke="{ROXO}"/>'
                f'<circle cx="50" cy="14" r="3.5" fill="{ROXO}" '
                'stroke="none"/>'),
    "minerva": ("Minerva, inteligência do Aurion",
                '<path d="M18 20l-3-7M46 20l3-7"/>'
                '<rect x="14" y="20" width="36" height="30" rx="10"/>'
                '<circle cx="25" cy="33" r="2.6" fill="' + TINTA +
                '" stroke="none"/>'
                '<circle cx="39" cy="33" r="2.6" fill="' + TINTA +
                '" stroke="none"/>' + coracao(32, 43, 0.55, AMARELO)),
    "mercurio": ("Mercurio, intercâmbio de arquivos",
                 '<circle cx="32" cy="38" r="14"/>'
                 '<path d="M22 16c8-5 20-5 28 2M26 24c6-3 13-3 19 1"/>'
                 f'<path d="M32 30v16M25 39l7 7 7-7" stroke="{ROXO}"/>'),
    "lares": ("Lares, moradia",
              '<path d="M12 32L32 14l20 18"/><path d="M18 29v23h28V29"/>'
              + coracao(32, 38, 0.8, VERDE)),
    "muros": ("Muros, fechamentos",
              '<rect x="10" y="18" width="44" height="30"/>'
              '<path d="M10 33h44M25 18v15M40 33v15M40 18v15M25 33v15"/>'),
    "normas": ("Normas, conferência",
               '<path d="M18 8h22l8 8v40H18z"/><path d="M40 8v8h8"/>'
               f'<path d="M25 36l6 6 11-12" stroke="{VERDE}"/>'),
    "saas": ("Plataforma Aurion",
             '<path d="M20 48a10 10 0 1 1 3-19 13 13 0 0 1 25 4 9 9 '
             '0 0 1-2 15z"/>'),
    "trainer": ("Trainer, treino",
                '<path d="M14 24v16M24 18v28M40 18v28M50 24v16'
                'M24 32h16"/>'),
    "otimizacao-3d": ("Otimização 3D",
                      '<path d="M32 10l20 11v22L32 54 12 43V21z"/>'
                      '<path d="M12 21l20 11 20-11M32 32v22"/>'),
    "render-ia": ("Renderização assistida",
                  '<circle cx="32" cy="32" r="20"/>'
                  '<circle cx="32" cy="32" r="7"/>'
                  '<path d="M32 12v13M49 42H36M15 42h13"/>'),
}


def minerva_avatar(estado):
    """Robô de coração aceso. O estado muda olho, coração e sinal."""
    if estado == "aprova":
        olhos = ('<path d="M22 34c2-3 6-3 8 0M38 34c2-3 6-3 8 0"/>')
        cor, escala = AMARELO, 1.15
        sinal = (f'<circle cx="54" cy="52" r="9" fill="{AZUL}" '
                 'stroke="none"/><path d="M50 52l3 3 5-6" '
                 f'stroke="{OSSO}"/>')
        titulo = "Minerva aprovou"
    elif estado == "rejeita":
        olhos = ('<path d="M23 30l6 6M29 30l-6 6M39 30l6 6M45 30l-6 6"/>')
        cor, escala = "#7c8794", 0.8
        sinal = ('<circle cx="54" cy="52" r="9" fill="#a63a2e" '
                 'stroke="none"/><path d="M51 49l6 6M57 49l-6 6" '
                 f'stroke="{OSSO}"/>')
        titulo = "Minerva rejeitou"
    else:
        olhos = ('<circle cx="26" cy="33" r="3" fill="' + TINTA +
                 '" stroke="none"/>'
                 '<circle cx="42" cy="33" r="3" fill="' + TINTA +
                 '" stroke="none"/>'
)
        cor, escala = AMARELO, 1.0
        sinal = ""
        titulo = "Minerva, aguardando sua decisão"
    corpo = (
        '<path d="M34 6v8"/><circle cx="34" cy="5" r="3" '
        f'fill="{AMARELO}" stroke="none"/>'
        '<path d="M16 15l-3-7M52 15l3-7"/>'
        '<rect x="13" y="14" width="42" height="38" rx="13"/>'
        '<path d="M13 34H8M60 34h-5"/>' + olhos +
        '<path d="M28 44c2 2 10 2 12 0"/>' +
        '<path d="M20 66c2-7 7-11 14-11s12 4 14 11"/>' +
        coracao(34, 61, escala, cor) + sinal)
    texto = svg(corpo, titulo)
    return texto.replace('viewBox="0 0 64 64"', 'viewBox="0 0 68 70"')


# acento por modulo (documentado no manual vigente)
ACENTOS = {
    "vesta": AMBAR, "vulcano": AMBAR, "jupiter": AMBAR,
    "netuno": PETROLEO, "mep": AMBAR, "flora": VERDE_TEC,
    "naiade": PETROLEO, "apolo": AMBAR, "topos": VERDE_TEC,
    "stadium": AZUL, "saturno": VIOLETA, "minerva": AMBAR,
    "mercurio": VIOLETA, "lares": VERDE_TEC, "muros": AZUL,
    "normas": VERDE_TEC, "saas": AZUL, "trainer": AZUL,
    "otimizacao-3d": AZUL, "render-ia": AZUL,
}
# paleta pessoal proibida na identidade vigente (guarda em teste)
PROIBIDAS = ["#17211a", "#14532d", "#d97706", "#f4f1e8", "#6d28d9"]


def main():
    manifesto = []
    for nome, (titulo, desenho) in sorted(LOGOS.items()):
        texto = svg(desenho, titulo)
        destino = AQUI / "logos" / f"{nome}.svg"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        manifesto.append((f"identidade/logos/{nome}.svg", texto))
    for estado in ("aguardando", "aprova", "rejeita"):
        texto = minerva_avatar(estado)
        destino = AQUI / "minerva" / f"minerva-{estado}.svg"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        manifesto.append((f"identidade/minerva/minerva-{estado}.svg", texto))
    linhas = ["# Manifesto da identidade vigente do produto", "",
              "Identidade aprovada pelo dono em 26/12/2026 (proposta",
              "da rodada 22): grafite/aco, acentos por disciplina,",
              "Minerva de coracao aceso ambar. Sem push nesta rodada:",
              "nada enviado ao repositorio diaseng/aurion-bim; PR#1",
              "segue draft aguardando o primeiro check. Gestos da",
              "rodada 14, paleta pessoal fora.", "",
              "| Arquivo local | Bytes | SHA-256 |", "|---|---:|---|"]
    for caminho, texto in manifesto:
        bruto = texto.encode("utf-8")
        linhas.append(f"| {caminho} | {len(bruto)} | "
                      f"{hashlib.sha256(bruto).hexdigest()} |")
    linhas += ["",
               "Caminhos no repo (entrada aguarda aprovacao do push):",
               "frontend/public/branding/modules/<modulo>/<modulo>_icon.svg",
               "e frontend/public/branding/avatars/minerva/minerva_avatar.svg",
               "(estado aguardando). Diana/Janus seguem sem desenho:",
               "sem funcao confirmada pelo dono, sem logo."]
    (AQUI / "MANIFESTO.md").write_text(
        "\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{len(LOGOS)} logos, 3 estados da Minerva, "
          f"{len(manifesto)} arquivos no manifesto vigente")


if __name__ == "__main__":
    main()
