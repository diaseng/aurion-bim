#!/usr/bin/env python3
"""Aurion BIM — API local de autoextração/ingestão mensal SINAPI.

Executa o plano especificado na rodada sinapi-rt-decisao-27dez
(`PLANO_API_AUTOEXTRACAO`), atrás da interface congelada (nenhuma tela
é tocada aqui):

Pipeline determinístico, idempotente e fail-closed:
  gatilho mensal -> ZIP oficial entregue pelo dono (upload ou inbox)
  -> hash SHA-256 + fingerprint de layout contra baseline
  -> ingestão das UFs pedidas em uma passagem (27 possíveis)
  -> sincronização da fila dos 147 elementos por UF
  -> revalidação dos de-paras confirmados (sumiu/sem preço = suspenso)
  -> publicação interna: manifesto + cobertura por UF (sem preço)

Autoextração NÃO é scraping: nada aqui baixa da CAIXA, contorna robots
ou automatiza a consulta web. A entrada é o arquivo oficial que o dono
baixa no navegador e entrega por upload/inbox. Agendamento mensal
(cron dias 10/13/16) segue NÃO instalado — `cron.example` é proposta.

Contratos:
- Bind só loopback (staging privado atrás de proxy do dono); expor
  fora exige TLS + conta do backend, fora deste módulo.
- Papéis por token Bearer: viewer lê status/cobertura/metodologia/
  atualização; editor/owner ingere, importa decisões e orça. Sem
  tokens configurados, escrita exige `permitir_escrita_local=True`
  explícito (dev/staging loopback) — nunca silencioso.
- Idempotência mes+sha256+ufs: reingerir o mesmo ZIP é no-op
  auditado; retificação (mesmo mês, hash novo) vira versão nova ao
  lado da antiga e revalida a fila; layout divergente do baseline
  recusa antes de gravar (aceitar layout novo é ato explícito).
- Sem redistribuição: nenhuma resposta leva tabela de preços. Preço
  só aparece em item de orçamento com de-para confirmado vigente.
- Preço ausente = ausência declarada; BDI só declarado; selo RT
  vazio; veredito é do profissional habilitado.

Stdlib apenas. Uso:
  python3 aurion_sinapi_api.py servir --dados ./dados-sinapi --porta 8766
  python3 aurion_sinapi_api.py ingerir <zip> --ufs MG,SP --dados ./dados-sinapi
  python3 aurion_sinapi_api.py inbox --dados ./dados-sinapi --ufs MG
  python3 aurion_sinapi_api.py status --dados ./dados-sinapi
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import io
import json
import os
import re
import threading
import zipfile
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import aurion_orcamento_pipeline as pipe
import aurion_sinapi_decisao_rt as dec
import aurion_sinapi_diff as diffmod
import aurion_sinapi_extras as extrasmod
import aurion_sinapi_elementos as el
import aurion_sinapi_mapeamento as mapa
import aurion_sinapi_uf as ufmod
import sinapi_connector as conn

SELO = el.SELO
FONTE_PADRAO = conn.FONTE_PADRAO
MAX_UPLOAD = el.MAX_BYTES          # 120 MiB, mesmo teto do ingestor
MAX_JSON = 2 * 1024 * 1024
MAX_CSV = 2 * 1024 * 1024
PAPEIS_LEITURA = ("viewer", "editor", "owner")
PAPEIS_ESCRITA = ("editor", "owner")


class RecusaAPI(ValueError):
    """Recusa nomeada com status HTTP; nada parcial é gravado."""

    def __init__(self, mensagem, status=400):
        super().__init__(mensagem)
        self.status = status


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sem_preco(obj):
    """Guarda anti-redistribuição: recusa serializar tabela de preços.

    Manifesto/cobertura/status não podem conter chaves de preço por
    registro. (Orçamento confirmado é o único caminho com preço e não
    passa por aqui.)"""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("precos", "preco", "preco_unitario") or (
                    k == "registros" and isinstance(v, (dict, list))):
                raise RecusaAPI(
                    f"resposta conteria tabela de preços ({k!r}) — "
                    "redistribuição não presumida", 500)
            _sem_preco(v)
    elif isinstance(obj, list):
        for v in obj:
            _sem_preco(v)
    return obj


class ServicoSinapi:
    """Estado persistente da ingestão mensal (versões + filas por UF).

    Layout em disco (privado, nunca servido como arquivo):
      <dados>/registro.json            baseline, versão ativa, versões
      <dados>/versoes/<mes>-<sha12>/arquivo.zip   ZIP oficial do dono
      <dados>/fila-<UF>.sqlite         fila RT persistente por UF
      <dados>/inbox/                   ZIPs entregues pelo dono
    """

    def __init__(self, dados_dir, *, hoje=None):
        self.dados = Path(dados_dir)
        self.dados.mkdir(parents=True, exist_ok=True)
        (self.dados / "versoes").mkdir(exist_ok=True)
        (self.dados / "inbox").mkdir(exist_ok=True)
        self._hoje = hoje or date.today
        self._lock = threading.RLock()
        self._cache = {}            # chave -> resultado ingerir_zip_ufs
        self._cache_extras = {}     # chave -> extras (referência sem preço)
        self._filas = {}            # uf -> FilaElementos
        self._fichas = None
        self.registro = self._ler_registro()

    # ---------------------------------------------------------- disco
    def _ler_registro(self):
        p = self.dados / "registro.json"
        if p.exists():
            try:
                r = json.loads(p.read_text(encoding="utf-8"))
            except (ValueError, OSError) as e:
                raise RecusaAPI(f"registro.json ilegível: {e}", 500)
            r.setdefault("versoes", {})
            r.setdefault("ativa", None)
            r.setdefault("baseline_fingerprint", None)
            r.setdefault("auditoria", [])
            return r
        return {"versoes": {}, "ativa": None,
                "baseline_fingerprint": None, "auditoria": []}

    def _gravar_registro(self):
        tmp = self.dados / "registro.json.tmp"
        tmp.write_text(json.dumps(self.registro, ensure_ascii=False,
                                  indent=2), encoding="utf-8")
        tmp.replace(self.dados / "registro.json")

    def _auditar(self, evento, detalhe):
        ant = (self.registro["auditoria"][-1]["hash"]
               if self.registro["auditoria"] else "GENESIS")
        corpo = json.dumps({"evento": evento, "detalhe": detalhe,
                            "anterior": ant}, ensure_ascii=False,
                           sort_keys=True)
        self.registro["auditoria"].append({
            "evento": evento, "detalhe": detalhe,
            "em": self._hoje().isoformat(), "hash_anterior": ant,
            "hash": _sha(corpo.encode())})

    def fichas(self):
        if self._fichas is None:
            self._fichas = mapa.fichas_todas()
        return self._fichas

    def fila(self, uf):
        # Servidor HTTP é multithread; o acesso é serializado pelo
        # lock do serviço, mas a conexão precisa aceitar outra thread
        # (criada num handler, fechada no processo principal).
        with self._lock:
            if uf not in self._filas:
                conectar = pipe.sqlite3.connect
                pipe.sqlite3.connect = lambda p: conectar(
                    p, check_same_thread=False)
                try:
                    self._filas[uf] = el.FilaElementos(
                        self.dados / f"fila-{uf}.sqlite")
                finally:
                    pipe.sqlite3.connect = conectar
            return self._filas[uf]

    def fechar(self):
        for f in self._filas.values():
            f.db.close()
        self._filas.clear()

    # ------------------------------------------------------- ingestão
    def _resultado_ativa(self):
        """Resultado multi-UF da versão ativa (reingerido do ZIP em
        disco na primeira leitura após restart — cache versionado)."""
        chave = self.registro["ativa"]
        if not chave:
            return None
        return self._resultado_versao(chave)

    def _resultado_versao(self, chave):
        """Resultado multi-UF de uma versão gravada (ativa ou não),
        com hash conferido no restart. Versão desconhecida recusa."""
        if chave not in self.registro["versoes"]:
            raise RecusaAPI(
                f"versão {chave!r} não consta (gravadas: "
                f"{sorted(self.registro['versoes'])})", 404)
        if chave not in self._cache:
            v = self.registro["versoes"][chave]
            data = (self.dados / "versoes" / chave /
                    "arquivo.zip").read_bytes()
            if _sha(data) != v["sha256"]:
                raise RecusaAPI(
                    "ZIP em disco diverge do hash registrado — "
                    "versão corrompida, nada servido", 500)
            self._cache[chave] = ufmod.ingerir_zip_ufs(
                v["nome"], data, ufs=v["ufs"], fonte=v["fonte"],
                hoje=self._hoje())
        return self._cache[chave]

    def ingerir(self, nome, data, *, ufs, fonte=FONTE_PADRAO,
                aceitar_layout_novo=False):
        """Pipeline completo. Retorna manifesto/cobertura (sem preço)."""
        with self._lock:
            ufs = ufmod.validar_ufs(ufs)
            if not data or len(data) > MAX_UPLOAD:
                raise RecusaAPI("arquivo vazio ou acima do teto de "
                                "120 MiB", 413)
            if not zipfile.is_zipfile(io.BytesIO(data)):
                raise RecusaAPI("arquivo não é ZIP — esperado o ZIP "
                                "mensal oficial CAIXA/SINAPI")
            sha = _sha(data)
            # Idempotência: mesmo hash já ingerido cobrindo as UFs.
            for chave, v in self.registro["versoes"].items():
                if v["sha256"] == sha and set(ufs) <= set(v["ufs"]):
                    self._auditar("ingestao_noop_idempotente",
                                  {"chave": chave, "ufs": ufs})
                    self._gravar_registro()
                    return {"resultado": "no_op_idempotente",
                            "chave": chave, "mes": v["mes"],
                            "sha256": sha, "ufs": v["ufs"],
                            "ativa": self.registro["ativa"] == chave,
                            "aviso": "mesmo arquivo já ingerido "
                                     "(mes+sha+ufs); nada regravado",
                            "selo": SELO}
            # Expansão de UFs do mesmo arquivo: reingerir união.
            for v in self.registro["versoes"].values():
                if v["sha256"] == sha:
                    ufs = sorted(set(ufs) | set(v["ufs"]))
                    break
            try:
                resultado = ufmod.ingerir_zip_ufs(
                    nome, data, ufs=ufs, fonte=fonte, hoje=self._hoje())
            except (ufmod.RecusaUF, el.RecusaElementos,
                    conn.SinapiError) as e:
                raise RecusaAPI(f"ingestão recusada: {e}", 422)
            geral = resultado["manifesto_geral"]
            mes, fingerprint = geral["mes"], geral["layout_fingerprint"]
            baseline = self.registro["baseline_fingerprint"]
            if baseline and fingerprint != baseline \
                    and not aceitar_layout_novo:
                raise RecusaAPI(
                    "layout mudou: fingerprint "
                    f"{fingerprint} ≠ baseline {baseline} — PARAR, "
                    "conferir mapeamento item a item e só então "
                    "reingerir com aceitar_layout_novo (fail-closed; "
                    "nada gravado)", 409)
            chave = f"{mes}-{sha[:12]}"
            retificacao = any(
                v["mes"] == mes and v["sha256"] != sha
                for v in self.registro["versoes"].values())
            # Grava versão ao lado das antigas (nunca sobrescreve).
            destino = self.dados / "versoes" / chave
            destino.mkdir(parents=True, exist_ok=True)
            (destino / "arquivo.zip").write_bytes(data)
            cobertura = ufmod.cobertura_por_uf(resultado)
            self.registro["versoes"][chave] = {
                "mes": mes, "sha256": sha, "nome": nome,
                "fonte": fonte, "ufs": ufs,
                "layout_fingerprint": fingerprint,
                "ingerido_em": self._hoje().isoformat(),
                "retificacao": retificacao,
                "avisos": geral["avisos"],
                "cobertura": cobertura,
                "manifestos_uf": {
                    uf: {k: resultado["por_uf"][uf]["manifesto"][k]
                         for k in ("uf", "uf_nome", "regiao",
                                   "localidade_coleta",
                                   "encargos_sociais", "mes",
                                   "registros", "contagens",
                                   "quarentena_total")}
                    for uf in ufs}}
            anterior = self.registro["ativa"]
            self.registro["ativa"] = chave
            self._cache[chave] = resultado
            if baseline is None:
                self.registro["baseline_fingerprint"] = fingerprint
                self._auditar("baseline_layout_definido",
                              {"fingerprint": fingerprint, "mes": mes})
            elif fingerprint != baseline:
                self.registro["baseline_fingerprint"] = fingerprint
                self._auditar("layout_novo_aceito_explicito",
                              {"de": baseline, "para": fingerprint,
                               "mes": mes})
            # Vincular 147 + revalidar confirmados, por UF.
            fichas = self.fichas()
            por_uf = {}
            for uf in ufs:
                ingerida = resultado["por_uf"][uf]
                indice = el.IndiceBase(ingerida["registros"])
                fila = self.fila(uf)
                sinc = fila.sincronizar_indexado(fichas, ingerida,
                                                 indice)
                reval = self._revalidar_confirmados(fila, ingerida)
                por_uf[uf] = {
                    "sincronizacao_fila": sinc["contagem"],
                    "revalidacao": reval,
                    "cobertura_confirmada":
                        fila.cobertura(fichas)["cobertura"],
                    "resumo_vinculos": el.resumo_vinculos(
                        sinc["avaliacoes"], fichas)}
            self._auditar("ingestao", {
                "chave": chave, "mes": mes, "ufs": ufs,
                "retificacao": retificacao,
                "ativa_anterior": anterior})
            self._gravar_registro()
            return _sem_preco({
                "resultado": "ingerido", "chave": chave, "mes": mes,
                "sha256": sha, "ufs": ufs,
                "layout_fingerprint": fingerprint,
                "retificacao": retificacao,
                "avisos_localidade": geral["avisos"],
                "cobertura_por_uf": cobertura,
                "vinculo_147_por_uf": por_uf,
                "aviso": "candidato não precifica: cobertura sobe só "
                         "com decisão confirmar do RT; preço ausente "
                         "é ausência declarada",
                "selo": SELO})

    def _revalidar_confirmados(self, fila, ingerida):
        """De-para confirmado cujo código sumiu, mudou de descrição/
        unidade ou perdeu preço no regime confirmado: suspende e
        bloqueia preço até o RT decidir. Nunca reconfirma sozinho."""
        registros = ingerida["registros"]
        mes = ingerida["manifesto"]["mes"]
        vigentes, suspensos = 0, []
        for r in list(fila.db.execute(
                "SELECT * FROM fila WHERE estado='confirmado_vigente'")):
            registro = json.loads(r["registro"])
            reg = registros.get(registro["codigo"])
            motivo = None
            if reg is None:
                motivo = (f"código {registro['codigo']} ausente na "
                          f"base {mes}")
            elif reg["descricao"] != registro.get(
                    "descricao_na_confirmacao") or \
                    mapa.norm_unidade(reg["unidade"]) != \
                    mapa.norm_unidade(
                        registro.get("unidade_na_confirmacao", "")):
                motivo = "descrição/unidade mudou na nova base"
            elif reg["precos"].get(
                    registro.get("regime_confirmado")) is None:
                motivo = ("sem preço no regime confirmado na nova "
                          "base — ausência na fonte")
            if motivo is None:
                vigentes += 1
                fila.db.execute(
                    "UPDATE fila SET mes_base=? WHERE elemento_id=?",
                    (mes, r["elemento_id"]))
            else:
                suspensos.append({"elemento_id": r["elemento_id"],
                                  "codigo": registro["codigo"],
                                  "motivo": motivo})
                fila.db.execute(
                    "UPDATE fila SET estado='suspenso',mes_base=? "
                    "WHERE elemento_id=?", (mes, r["elemento_id"]))
        if vigentes or suspensos:
            fila._auditar("revalidar_api", {"mes": mes,
                                            "vigentes": vigentes,
                                            "suspensos": suspensos})
        fila.db.commit()
        return {"vigentes": vigentes, "suspensos": suspensos}

    def processar_inbox(self, *, ufs):
        """Autoextração mensal: ingere ZIPs que o dono deixou na
        inbox (idempotente). Não baixa nada; arquivo recusado fica
        na inbox com o motivo no relatório."""
        saida = []
        for p in sorted((self.dados / "inbox").glob("*.zip")):
            try:
                r = self.ingerir(p.name, p.read_bytes(), ufs=ufs)
                saida.append({"arquivo": p.name,
                              "resultado": r["resultado"],
                              "mes": r["mes"], "chave": r["chave"]})
            except RecusaAPI as e:
                saida.append({"arquivo": p.name,
                              "resultado": "recusado",
                              "motivo": str(e)})
        return {"inbox": str(self.dados / "inbox"),
                "processados": saida,
                "aviso": "entrada é do dono (download no navegador "
                         "oficial); sem scraping, sem contorno de "
                         "robots", "selo": SELO}

    # -------------------------------------------------------- leitura
    def status(self):
        ativa = self.registro["ativa"]
        v = self.registro["versoes"].get(ativa) if ativa else None
        return _sem_preco({
            "servico": "aurion-sinapi-api-local",
            "versao_ativa": ativa,
            "mes_base": v["mes"] if v else None,
            "ufs_ingeridas": v["ufs"] if v else [],
            "sha256": v["sha256"] if v else None,
            "layout_fingerprint":
                v["layout_fingerprint"] if v else None,
            "baseline_fingerprint":
                self.registro["baseline_fingerprint"],
            "versoes": sorted(self.registro["versoes"]),
            "cobertura_confirmada_por_uf": {
                uf: self.fila(uf).cobertura(self.fichas())["cobertura"]
                for uf in (v["ufs"] if v else [])},
            "rt": "selo vazio 0/21 — decisão é do profissional",
            "cobranca": "off", "dado_real": False,
            "atualizacao": self.atualizacao(),
            "selo": SELO})

    def ufs(self):
        ativa = self.registro["ativa"]
        if not ativa:
            raise RecusaAPI("nenhuma base ingerida — ausência "
                            "declarada, nenhum preço inventado", 404)
        v = self.registro["versoes"][ativa]
        return _sem_preco({"mes": v["mes"], "ufs": v["cobertura"],
                           "manifestos": v["manifestos_uf"],
                           "selo": SELO})

    def metodologia(self):
        return _sem_preco({"metodologia": ufmod.METODOLOGIA,
                           "plano_api": ufmod.PLANO_API_AUTOEXTRACAO,
                           "selo": SELO})

    def atualizacao(self, *, sha_candidato=None,
                    fingerprint_candidato=None):
        ativa = self.registro["ativa"]
        if not ativa:
            return {"mes_base": None,
                    "gatilhos": [{"gatilho": "sem_base",
                                  "detalhe": "nenhuma base ingerida "
                                             "— dono baixa o ZIP "
                                             "oficial e ingere"}],
                    "proximas_tentativas":
                        ufmod.plano_tentativas(self._hoje()),
                    "cron": "não instalado — ativar só com "
                            "aprovação do dono",
                    "selo": SELO}
        v = self.registro["versoes"][ativa]
        codigos = []
        for uf in v["ufs"]:
            codigos += [r["codigo"] for r in self.fila(uf).db.execute(
                "SELECT codigo FROM fila "
                "WHERE estado='confirmado_vigente' AND codigo IS NOT NULL")]
        estado = ufmod.estado_atualizacao(
            mes_base=v["mes"], hoje=self._hoje(), sha_base=v["sha256"],
            sha_candidato=sha_candidato,
            fingerprint_base=v["layout_fingerprint"],
            fingerprint_candidato=fingerprint_candidato,
            codigos_confirmados=codigos)
        estado["cron"] = ("não instalado — proposta dias 10/13/16, "
                          "ativar só com aprovação do dono")
        return _sem_preco(estado)

    def _ingerida_uf(self, uf):
        uf = ufmod.validar_ufs([uf])[0]
        resultado = self._resultado_ativa()
        if resultado is None:
            raise RecusaAPI("nenhuma base ingerida — ausência "
                            "declarada", 404)
        if uf not in resultado["por_uf"]:
            raise RecusaAPI(
                f"UF {uf} não ingerida na versão ativa "
                f"({sorted(resultado['por_uf'])}) — preço de outra "
                "UF não orça esta obra; ingerir a UF da obra", 409)
        return uf, resultado["por_uf"][uf]

    def fila_csv(self, uf):
        uf, ingerida = self._ingerida_uf(uf)
        fichas = self.fichas()
        indice = el.IndiceBase(ingerida["registros"])
        sinc = self.fila(uf).sincronizar_indexado(fichas, ingerida,
                                                   indice)
        return dec.exportar_fila_decisao_csv(sinc["avaliacoes"], fichas)

    def progresso(self, uf):
        uf, _ = self._ingerida_uf(uf)
        return _sem_preco(dec.progresso_fila(self.fichas(),
                                             self.fila(uf)))

    # ------------------------------------------------ diff / virada
    def _versao_anterior(self, chave_para):
        """Versão gravada imediatamente anterior (mês, depois chave)
        à `chave_para`, ou None se ela é a primeira."""
        versoes = self.registro["versoes"]
        if chave_para not in versoes:
            raise RecusaAPI(f"versão {chave_para!r} não consta", 404)
        # Ordem de ingestão (dict/JSON preservam): ordenar pela chave
        # inverteria retificações do mesmo mês (hash não é relógio).
        ordenadas = list(versoes)
        i = ordenadas.index(chave_para)
        return ordenadas[i - 1] if i > 0 else None

    def _ingerida_versao_uf(self, chave, uf):
        uf = ufmod.validar_ufs([uf])[0]
        resultado = self._resultado_versao(chave)
        if uf not in resultado["por_uf"]:
            raise RecusaAPI(
                f"UF {uf} não ingerida na versão {chave} "
                f"({sorted(resultado['por_uf'])}) — diff é por UF, "
                "sem emprestar base de outra UF", 409)
        return uf, resultado["por_uf"][uf]

    def diff(self, uf, *, de=None, para=None):
        """Diff entre duas versões gravadas (padrão: anterior ->
        ativa). Somente leitura, sem preço na saída."""
        with self._lock:
            para = para or self.registro["ativa"]
            if not para:
                raise RecusaAPI("nenhuma base ingerida — ausência "
                                "declarada, diff impossível", 404)
            de = de or self._versao_anterior(para)
            if not de:
                raise RecusaAPI(
                    "só há uma versão gravada — diff entre meses "
                    "exige a base do mês seguinte (ou retificação) "
                    "ingerida; nada inventado", 409)
            uf, antiga = self._ingerida_versao_uf(de, uf)
            _, nova = self._ingerida_versao_uf(para, uf)
            try:
                r = diffmod.diff_bases(antiga, nova)
            except diffmod.RecusaDiff as e:
                raise RecusaAPI(f"diff recusado: {e}", 422)
            r["versoes"] = {"de": de, "para": para}
            return _sem_preco(r)

    def virada_previa(self, uf, *, para=None):
        """Prévia dry-run da virada para `para` (padrão: ativa):
        diff contra a anterior + impacto previsto na fila RT.
        Não grava, não suspende, não ativa nada."""
        with self._lock:
            para = para or self.registro["ativa"]
            if not para:
                raise RecusaAPI("nenhuma base ingerida — ausência "
                                "declarada, prévia impossível", 404)
            uf, nova = self._ingerida_versao_uf(para, uf)
            previa = diffmod.previa_impacto_fila(self.fila(uf), nova)
            anterior = self._versao_anterior(para)
            if anterior:
                _, antiga = self._ingerida_versao_uf(anterior, uf)
                try:
                    d = diffmod.diff_bases(antiga, nova)
                except diffmod.RecusaDiff as e:
                    raise RecusaAPI(f"diff recusado: {e}", 422)
            else:
                d = None
            return _sem_preco({
                "uf": uf, "versao_para": para,
                "versao_anterior": anterior,
                "diff": d,
                "diff_ausencia": None if d else
                    "primeira versão gravada — sem mês anterior "
                    "para comparar; prévia cobre só o impacto na fila",
                "impacto_fila_rt": previa, "dry_run": True,
                "selo": SELO})

    def diff_csv(self, uf, *, de=None, para=None):
        r = self.virada_previa(uf, para=para) if de is None else None
        if r is not None and r["diff"] is not None:
            return diffmod.relatorio_virada_csv(
                r["diff"], r["impacto_fila_rt"])
        return diffmod.relatorio_virada_csv(self.diff(uf, de=de,
                                                      para=para))


    # ------------------------------------------------- extras Caixa
    def _extras_ativa(self):
        chave = self.registro["ativa"]
        if not chave:
            raise RecusaAPI("nenhuma base ingerida — extras exigem o "
                            "ZIP mensal oficial entregue pelo dono", 409)
        if chave not in self._cache_extras:
            v = self.registro["versoes"][chave]
            data = (self.dados / "versoes" / chave /
                    "arquivo.zip").read_bytes()
            if _sha(data) != v["sha256"]:
                raise RecusaAPI("ZIP em disco diverge do hash "
                                "registrado — nada servido", 500)
            try:
                extras = extrasmod.ingerir_extras_zip(v["nome"], data)
            except extrasmod.RecusaExtras as e:
                raise RecusaAPI(f"extras recusados: {e}", 422)
            if extras["manifesto"]["mes"] not in (None, v["mes"]):
                raise RecusaAPI(
                    "mês dos extras diverge do mês da base ativa — "
                    "recusado, sem misturar meses", 422)
            self._cache_extras[chave] = extras
        return self._cache_extras[chave]

    def extras_resumo(self):
        return _sem_preco(extrasmod.resumo(self._extras_ativa()))

    def composicao_analitica(self, codigo, *, expandir=False):
        if not codigo:
            raise RecusaAPI("código da composição não declarado")
        try:
            return _sem_preco(extrasmod.composicao_analitica(
                self._extras_ativa(), codigo, expandir=expandir))
        except extrasmod.RecusaExtras as e:
            raise RecusaAPI(str(e), 422)

    def familia_insumo(self, codigo, uf):
        if not codigo or not uf:
            raise RecusaAPI("insumo e UF declarados são exigidos")
        try:
            return _sem_preco(extrasmod.familia_do_insumo(
                self._extras_ativa(), codigo, uf))
        except extrasmod.RecusaExtras as e:
            raise RecusaAPI(str(e), 422)

    def mao_de_obra(self, codigo, uf, regime):
        if not codigo or not uf or not regime:
            raise RecusaAPI("código, UF e regime declarados são exigidos")
        try:
            return _sem_preco(extrasmod.mao_de_obra(
                self._extras_ativa(), codigo, uf, regime))
        except extrasmod.RecusaExtras as e:
            raise RecusaAPI(str(e), 422)

    def manutencoes(self, codigo=None):
        return _sem_preco(extrasmod.manutencoes(
            self._extras_ativa(), codigo))

    # -------------------------------------------------------- escrita
    def decisoes(self, uf, texto_csv, *, aplicar=False):
        with self._lock:
            uf, ingerida = self._ingerida_uf(uf)
            if not texto_csv or len(texto_csv.encode()) > MAX_CSV:
                raise RecusaAPI("CSV de decisões vazio ou acima do "
                                "teto", 413)
            indice = el.IndiceBase(ingerida["registros"])
            try:
                r = dec.importar_decisoes_csv(
                    texto_csv, self.fichas(), ingerida, self.fila(uf),
                    indice, aplicar=aplicar)
            except (dec.RecusaDecisao, el.RecusaElementos) as e:
                raise RecusaAPI(f"decisões recusadas: {e}", 422)
            if aplicar and not r["erros"]:
                self._auditar("decisoes_rt_aplicadas",
                              {"uf": uf, "aplicadas": r["aplicadas"],
                               "ja_aplicadas": r["ja_aplicadas"]})
                self._gravar_registro()
            return _sem_preco(r)

    def orcamento(self, payload):
        if not isinstance(payload, dict):
            raise RecusaAPI("payload de orçamento deve ser objeto JSON")
        uf_bruta = payload.get("uf")
        if not uf_bruta:
            raise RecusaAPI("UF da obra não declarada — orçamento "
                            "exige UF declarada pelo profissional")
        uf, ingerida = self._ingerida_uf(uf_bruta)
        ufmod.gate_uf_da_obra(uf, ingerida)
        regime = payload.get("regime")
        if regime not in el.REGIMES:
            raise RecusaAPI(
                f"regime não declarado ou inválido: {regime!r} — "
                f"declarar um de {el.REGIMES} (decisão do RT)")
        bdi_decl = payload.get("bdi")
        if not isinstance(bdi_decl, dict) or not bdi_decl:
            raise RecusaAPI("BDI não declarado — BDI é declarado "
                            "pelo profissional, software não escolhe")
        try:
            bdi = pipe.bdi_componentes(
                ac=bdi_decl.get("ac", 0), df=bdi_decl.get("df", 0),
                r=bdi_decl.get("r", 0), sg=bdi_decl.get("sg", 0),
                l=bdi_decl.get("l", 0),
                tributos=bdi_decl.get("tributos", 0))
            orc = dec.orcar_projeto(
                payload.get("elementos"), self.fichas(), self.fila(uf),
                ingerida, desonerado=(regime == "com_desoneracao"),
                bdi=bdi, uso=payload.get("uso", "demonstracao"))
        except (pipe.RecusaPipeline, dec.RecusaDecisao,
                el.RecusaElementos, ufmod.RecusaUF) as e:
            raise RecusaAPI(f"orçamento recusado: {e}", 422)
        orc["uf_obra"] = uf
        return orc


# ------------------------------------------------------------- HTTP
def criar_servidor(servico, *, host="127.0.0.1", porta=8766,
                   tokens=None, permitir_escrita_local=False):
    """tokens: {token: papel}. Bind só loopback nesta camada."""
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise RecusaAPI(
            "bind fora de loopback recusado nesta camada — staging "
            "privado atrás de proxy/TLS do dono, com conta do backend")
    tokens = dict(tokens or {})

    class Handler(BaseHTTPRequestHandler):
        server_version = "AurionSinapiLocal/1"
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):  # sem preço/dado no log
            pass

        def _papel(self):
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                apresentado = auth[7:].strip()
                for token, papel in tokens.items():
                    if hmac.compare_digest(apresentado, token):
                        return papel
                return None
            return None

        def _exigir(self, papeis):
            papel = self._papel()
            if papel in papeis:
                return papel
            if not tokens and permitir_escrita_local \
                    and papeis is PAPEIS_ESCRITA:
                return "owner-local-declarado"
            if not tokens and papeis is PAPEIS_LEITURA:
                return "viewer-local"
            raise RecusaAPI(
                "autenticação/papel insuficiente para esta rota "
                f"(exige {'/'.join(papeis)})", 401 if papel is None
                else 403)

        def _corpo(self, teto):
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                raise RecusaAPI("Content-Length inválido")
            if n <= 0 or n > teto:
                raise RecusaAPI(f"corpo vazio ou acima do teto "
                                f"({teto} bytes)", 413)
            data = self.rfile.read(n)
            self._corpo_lido = True
            if len(data) != n:
                raise RecusaAPI("corpo truncado")
            return data

        def _drenar_corpo(self):
            # Erro antes de ler o corpo (auth/rota) com upload grande
            # geraria broken pipe no cliente: drena (limitado) ou
            # fecha a conexão.
            if getattr(self, "_corpo_lido", True):
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = 0
            if 0 < n <= MAX_UPLOAD:
                restante = n
                while restante:
                    bloco = self.rfile.read(min(restante, 65536))
                    if not bloco:
                        break
                    restante -= len(bloco)
            else:
                self.close_connection = True
            self._corpo_lido = True

        def _enviar(self, status, corpo, tipo="application/json"):
            if isinstance(corpo, (dict, list)):
                data = json.dumps(corpo, ensure_ascii=False,
                                  default=str).encode()
            elif isinstance(corpo, str):
                data = corpo.encode()
            else:
                data = corpo
            self.send_response(status)
            self.send_header("Content-Type",
                             f"{tipo}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def _rota(self, metodo):
            # Serializa o serviço (fila SQLite + registro): ingestão
            # mensal é rara, leitura é barata; concorrência não pode
            # intercalar escrita parcial.
            with servico._lock:
                return self._rota_serializada(metodo)

        def _rota_serializada(self, metodo):
            self._corpo_lido = False
            url = urlparse(self.path)
            rota, q = url.path.rstrip("/") or "/", parse_qs(url.query)
            def qp(nome, padrao=None):
                v = q.get(nome, [padrao])[0]
                return v
            try:
                if metodo == "GET" and rota in ("/healthz",):
                    return self._enviar(200, {"status": "ok"})
                if metodo == "GET" and rota == "/v1/sinapi/status":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.status())
                if metodo == "GET" and rota == "/v1/sinapi/ufs":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.ufs())
                if metodo == "GET" and rota == "/v1/sinapi/metodologia":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.metodologia())
                if metodo == "GET" and rota == "/v1/sinapi/atualizacao":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.atualizacao(
                        sha_candidato=qp("sha_candidato"),
                        fingerprint_candidato=qp(
                            "fingerprint_candidato")))
                if metodo == "GET" and rota == "/v1/sinapi/fila-rt":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(
                        200, servico.fila_csv(qp("uf", "MG")),
                        "text/csv")
                if metodo == "GET" and rota == "/v1/sinapi/diff":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.diff(
                        qp("uf", "MG"), de=qp("de"), para=qp("para")))
                if metodo == "GET" and rota == "/v1/sinapi/diff.csv":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(
                        200, servico.diff_csv(
                            qp("uf", "MG"), de=qp("de"),
                            para=qp("para")), "text/csv")
                if metodo == "GET" and rota == \
                        "/v1/sinapi/virada-previa":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.virada_previa(
                        qp("uf", "MG"), para=qp("para")))
                if metodo == "GET" and rota == "/v1/sinapi/progresso":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(
                        200, servico.progresso(qp("uf", "MG")))
                if metodo == "GET" and rota == "/v1/sinapi/extras":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.extras_resumo())
                if metodo == "GET" and rota == \
                        "/v1/sinapi/composicao-analitica":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.composicao_analitica(
                        qp("codigo"),
                        expandir=(qp("expandir", "0") or "0").lower()
                        in ("1", "sim", "true")))
                if metodo == "GET" and rota == "/v1/sinapi/familia":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.familia_insumo(
                        qp("insumo"), qp("uf")))
                if metodo == "GET" and rota == "/v1/sinapi/mao-de-obra":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.mao_de_obra(
                        qp("codigo"), qp("uf"), qp("regime")))
                if metodo == "GET" and rota == "/v1/sinapi/manutencoes":
                    self._exigir(PAPEIS_LEITURA)
                    return self._enviar(200, servico.manutencoes(
                        qp("codigo")))
                if metodo == "POST" and rota == "/v1/sinapi/ingestoes":
                    self._exigir(PAPEIS_ESCRITA)
                    nome = qp("nome", "SINAPI-upload.zip")
                    if not re.fullmatch(r"[\w.\- ]{1,120}", nome):
                        raise RecusaAPI("nome de arquivo inválido")
                    ufs = (qp("ufs", "MG") or "MG").split(",")
                    data = self._corpo(MAX_UPLOAD)
                    r = servico.ingerir(
                        nome, data, ufs=ufs,
                        fonte=self.headers.get("X-Fonte", FONTE_PADRAO),
                        aceitar_layout_novo=(
                            self.headers.get(
                                "X-Aceitar-Layout-Novo", "")
                            .strip().lower() in ("sim", "true", "1")))
                    return self._enviar(
                        200 if r["resultado"].startswith("no_op")
                        else 201, r)
                if metodo == "POST" and rota == "/v1/sinapi/inbox":
                    self._exigir(PAPEIS_ESCRITA)
                    ufs = (qp("ufs", "MG") or "MG").split(",")
                    return self._enviar(200,
                                        servico.processar_inbox(
                                            ufs=ufs))
                if metodo == "POST" and rota == "/v1/sinapi/decisoes":
                    self._exigir(PAPEIS_ESCRITA)
                    texto = self._corpo(MAX_CSV).decode(
                        "utf-8", errors="strict")
                    aplicar = (qp("aplicar", "0") or "0").lower() \
                        in ("1", "sim", "true")
                    return self._enviar(200, servico.decisoes(
                        qp("uf", "MG"), texto, aplicar=aplicar))
                if metodo == "POST" and rota == "/v1/sinapi/orcamentos":
                    self._exigir(PAPEIS_ESCRITA)
                    payload = json.loads(
                        self._corpo(MAX_JSON).decode("utf-8"))
                    return self._enviar(200,
                                        servico.orcamento(payload))
                raise RecusaAPI(f"rota não encontrada: {metodo} "
                                f"{rota}", 404)
            except RecusaAPI as e:
                self._drenar_corpo()
                return self._enviar(e.status,
                                    {"erro": str(e), "selo": SELO})
            except (ValueError, UnicodeDecodeError) as e:
                self._drenar_corpo()
                return self._enviar(400, {"erro": f"entrada "
                                                  f"inválida: {e}",
                                          "selo": SELO})
            except Exception as e:  # fail-closed, sem vazar interno
                self._drenar_corpo()
                return self._enviar(500, {"erro": "erro interno "
                                                  "registrado; nada "
                                                  "parcial gravado",
                                          "tipo": type(e).__name__,
                                          "selo": SELO})

        def do_GET(self):
            self._rota("GET")

        def do_POST(self):
            self._rota("POST")

        def do_PUT(self):
            self._rota("PUT")

        def do_DELETE(self):
            self._rota("DELETE")

    return ThreadingHTTPServer((host, porta), Handler)


def _tokens_do_ambiente():
    bruto = os.environ.get("AURION_SINAPI_TOKENS_JSON", "")
    if not bruto:
        return {}
    tokens = json.loads(bruto)
    if not isinstance(tokens, dict) or any(
            p not in PAPEIS_LEITURA for p in tokens.values()):
        raise RecusaAPI("AURION_SINAPI_TOKENS_JSON inválido "
                        "(mapa token->viewer|editor|owner)")
    return tokens


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="API local SINAPI do Aurion (loopback, sem "
                    "scraping, sem redistribuição)")
    ap.add_argument("comando", choices=("servir", "ingerir", "inbox",
                                        "status", "atualizacao",
                                        "diff", "virada-previa"))
    ap.add_argument("arquivo", nargs="?")
    ap.add_argument("--dados", default="./dados-sinapi")
    ap.add_argument("--ufs", default="MG")
    ap.add_argument("--porta", type=int, default=8766)
    ap.add_argument("--aceitar-layout-novo", action="store_true",
                    help="só após refação conferida do mapeamento")
    ap.add_argument("--permitir-escrita-local", action="store_true",
                    help="dev/staging loopback sem token (explícito)")
    args = ap.parse_args(argv)
    servico = ServicoSinapi(args.dados)
    try:
        if args.comando == "servir":
            srv = criar_servidor(
                servico, porta=args.porta,
                tokens=_tokens_do_ambiente(),
                permitir_escrita_local=args.permitir_escrita_local)
            print(f"aurion-sinapi-api em http://127.0.0.1:"
                  f"{args.porta}/v1/sinapi/status (loopback)")
            srv.serve_forever()
            return 0
        if args.comando == "ingerir":
            if not args.arquivo:
                ap.error("ingerir exige o caminho do ZIP oficial")
            p = Path(args.arquivo)
            r = servico.ingerir(
                p.name, p.read_bytes(),
                ufs=args.ufs.split(","),
                aceitar_layout_novo=args.aceitar_layout_novo)
        elif args.comando == "inbox":
            r = servico.processar_inbox(ufs=args.ufs.split(","))
        elif args.comando == "status":
            r = servico.status()
        elif args.comando == "diff":
            r = servico.diff(args.ufs.split(",")[0])
        elif args.comando == "virada-previa":
            r = servico.virada_previa(args.ufs.split(",")[0])
        else:
            r = servico.atualizacao()
        print(json.dumps(r, ensure_ascii=False, indent=2, default=str))
        return 0
    except RecusaAPI as e:
        print(json.dumps({"erro": str(e), "selo": SELO},
                         ensure_ascii=False))
        return 2
    finally:
        servico.fechar()


if __name__ == "__main__":
    raise SystemExit(main())
