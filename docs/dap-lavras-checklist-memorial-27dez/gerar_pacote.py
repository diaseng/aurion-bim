#!/usr/bin/env python3
"""Gera pacote DAP Lavras: checklist + memorial + quadro (MD/JSON/PDF A4 ensaio)."""
import hashlib, json, os, re, textwrap
import aurion_dap_lavras as dap

BASE = os.path.dirname(os.path.abspath(__file__))


def br(texto):
    """Decimal com vírgula na saída humana (JSON segue numérico)."""
    return re.sub(r"(\d)\.(\d)", r"\1,\2", texto)
PACOTE = os.path.join(BASE, "pacote")


def checklist_md(m, itens, v):
    linhas = ["# Checklist DAP/PAS Lavras — peças exigidas x estado do pacote",
              "", f"**{m['título']}** · {m['data']} · hash do modelo "
              f"`{v['hash_modelo_sha256'][:16]}...`",
              f"Veredito: **{v['veredito']}** · presente {v['contagem']['presente']}, "
              f"parcial {v['contagem']['parcial']}, ausente {v['contagem']['ausente']}, "
              f"não aplicável {v['contagem']['nao_aplicavel']} "
              f"de {v['total_itens']} itens · RT {v['rt_assinados']} · "
              f"{v['status_prefeitura']}", "",
              "| ID | Peca | Estado | Responsável | Evidência | Ação |",
              "|---|---|---|---|---|---|"]
    for i in itens:
        linhas.append(f"| {i['id']} | {i['título']} ({i['fonte']}) | "
                      f"{i['estado']}{' (bloqueante)' if i['bloqueante'] else ''} | "
                      f"{i['responsável']} | {i['evidência']} | {i['ação']} |")
    linhas += ["", "Evidência externa so entra declarada pelo responsável; "
               "o software não verifica documento nem assina por ninguém. "
               "Selo genérico declarado: modelo oficial (download/DWG, "
               "LC 425/2021) não localizado em 27/12/2026."]
    return "\n".join(linhas) + "\n"


def quadro_md(m):
    linhas = ["# Quadro de parâmetros urbanísticos — calculado x exigido", "",
              "| Parametro | Calculado (modelo) | Exigido | Fonte |",
              "|---|---|---|---|"]
    for q in dap.quadro_parametros(m):
        linhas.append(f"| {q['parametro']} | {q['calculado']} | {q['exigido']} | {q['fonte']} |")
    linhas += ["", "Sem certidão/informações básicas do lote concreto não ha "
               "'conforme': o exigido fica declarado como pendente."]
    return "\n".join(linhas) + "\n"


def gerar_pdf(m, itens, v, caminho):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    def pagina(pdf, título, linhas, rodape):
        fig = plt.figure(figsize=(8.27, 11.69))  # A4 ensaio declarado
        fig.text(0.07, 0.96, título, fontsize=13, weight="bold", va="top")
        fig.text(0.07, 0.935, "Aurion BIM · pacote DAP Lavras (ensaio) · "
                 "NÃO APROVADO · RT 0/21 · SINAPI 0/147", fontsize=8, va="top")
        y = 0.90
        for linha in linhas:
            for parte in textwrap.wrap(br(linha), 108) or [""]:
                if y < 0.06:
                    pdf.savefig(fig); plt.close(fig)
                    fig = plt.figure(figsize=(8.27, 11.69)); y = 0.95
                fig.text(0.07, y, parte, fontsize=8.2, va="top",
                         family="DejaVu Sans Mono" if parte.startswith("  ") else "DejaVu Sans")
                y -= 0.0165
        fig.text(0.07, 0.035, rodape, fontsize=7.5, va="bottom")
        pdf.savefig(fig); plt.close(fig)

    rodape = (f"Hash do modelo {v['hash_modelo_sha256'][:16]}... · {m['data']} · "
              "software e ferramenta; veredito do RT/autoridade · A4 = ensaio, "
              "protocolo físico A1/A0 escala 1:100 (LC 425/2021)")
    with PdfPages(caminho) as pdf:
        linhas = [f"Veredito: {v['veredito']}",
                  f"Presente {v['contagem']['presente']} · parcial {v['contagem']['parcial']} · "
                  f"ausente {v['contagem']['ausente']} · não aplicável "
                  f"{v['contagem']['nao_aplicavel']} — de {v['total_itens']} itens",
                  f"Bloqueantes: {', '.join(v['bloqueantes']) or 'nenhum'}", ""]
        for i in itens:
            linhas.append(f"[{i['estado'].upper()}] {i['id']} — {i['título']}")
            linhas.append(f"  fonte: {i['fonte']} · responsável: {i['responsável']}")
            linhas.append(f"  evidência: {i['evidência']}")
            linhas.append(f"  ação: {i['ação']}")
        pagina(pdf, "Checklist DAP/PAS — Lavras (MG)", linhas, rodape)
        linhas = []
        for q in dap.quadro_parametros(m):
            linhas.append(f"{q['parametro']}: calculado {q['calculado']} | "
                          f"exigido {q['exigido']} | fonte {q['fonte']}")
        linhas.append("")
        linhas += dap.memorial_descritivo(m).replace("**", "").splitlines()
        pagina(pdf, "Quadro de parâmetros + memorial descritivo", linhas, rodape)


def main():
    os.makedirs(PACOTE, exist_ok=True)
    m = dap.golden_case()
    itens, v = dap.checklist(m), dap.veredito(m)
    arquivos = {
        "checklist-dap-lavras.md": checklist_md(m, itens, v),
        "memorial-descritivo.md": dap.memorial_descritivo(m),
        "quadro-parametros-urbanisticos.md": quadro_md(m),
    }
    for nome, conteudo in arquivos.items():
        with open(os.path.join(PACOTE, nome), "w", encoding="utf-8") as f:
            f.write(br(conteudo))
    gerar_pdf(m, itens, v, os.path.join(PACOTE, "pacote-dap-lavras-ensaio-A4.pdf"))
    estado = {"modelo": m, "áreas": dap.áreas(m), "veredito": v,
              "checklist": itens, "quadro_parametros": dap.quadro_parametros(m),
              "selo_oficial_localizado": False, "sinapi_confirmado": "0/147",
              "rt_assinados": "0/21"}
    with open(os.path.join(BASE, "estado.json"), "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=1)
    manifesto = {}
    for nome in sorted(os.listdir(PACOTE)):
        if nome == "manifesto.json":
            continue  # manifesto não hasheia a si mesmo
        dados = open(os.path.join(PACOTE, nome), "rb").read()
        manifesto[nome] = {"bytes": len(dados),
                           "sha256": hashlib.sha256(dados).hexdigest()}
    with open(os.path.join(PACOTE, "manifesto.json"), "w", encoding="utf-8") as f:
        json.dump({"hash_modelo_sha256": v["hash_modelo_sha256"],
                   "veredito": v["veredito"], "arquivos": manifesto},
                  f, ensure_ascii=False, indent=1)
    print(json.dumps({"veredito": v["veredito"], "contagem": v["contagem"],
                      "bloqueantes": v["bloqueantes"],
                      "hash": v["hash_modelo_sha256"][:16]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
