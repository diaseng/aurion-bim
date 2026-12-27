#!/usr/bin/env python3
"""Preparacao do primeiro CI verde (rodada 51): auditoria dos
workflows lidos na branch do PR#1 e proposta corrigida em
ci-proposto/, sem enfraquecer teste nenhum.

Estado conferido em 26/12/2026: check runs do PR#1 = 0 porque
GitHub Actions esta desligado nas configuracoes do repositorio
(diagnostico R49/R50). O conector nao expoe Actions/settings:
ligar e clique do dono. Workflows atuais na branch: build,
hf-deploy-template, hf_deploy, node-build, playwright,
python-validate (ja sem mascara na branch; a mascara segue na
main e sai no merge), test. hf_deploy dispara em push na main
e publica se HF_TOKEN/AURION_HF_REPO_ID existirem: revisar
antes de qualquer merge. CI nao e afirmado ate o primeiro
check ser lido.
"""
from __future__ import annotations

from pathlib import Path

from comum import SELO

BASE = Path(__file__).resolve().parent
PROPOSTO = BASE / "ci-proposto" / ".github" / "workflows"

WORKFLOWS_BRANCH = [
    ("build.yml", "push main/master + pull_request",
     "npm install/build/typecheck/test + playwright"),
    ("hf-deploy-template.yml", "workflow_dispatch",
     "template, nao publica sem secrets"),
    ("hf_deploy.yml", "push main/master + workflow_dispatch",
     "RISCO NO MERGE: publica demo se HF_TOKEN e "
     "AURION_HF_REPO_ID definidos"),
    ("node-build.yml", "push + pull_request",
     "npm ci/test/build raiz e frontend"),
    ("playwright.yml", "pull_request + workflow_dispatch",
     "npm install + playwright test"),
    ("python-validate.yml", "push + pull_request",
     "pytest sem mascara na branch (mascara so na main)"),
    ("test.yml", "pull_request + workflow_dispatch",
     "npm install + npm test"),
]
PASSO_DONO = ("Repo diaseng/aurion-bim -> Settings -> Actions "
              "-> General -> Allow all actions and reusable "
              "workflows -> Save. Depois: push novo ou Re-run; "
              "ler o primeiro check antes de aprovar merge.")
ORDEM_MERGE = [
    "1. Dono liga Actions (passo acima) e aprova a proposta "
    "de workflow (python-validate com cache/timeout/"
    "permissions; hf_deploy so manual) ou mantem os atuais "
    "sabendo do disparo na main.",
    "2. Push da proposta na branch draft (permissao de "
    "workflows do app pode dar 403: nesse caso o dono cola "
    "os dois arquivos de ci-proposto/ pela interface).",
    "3. Primeiro check run lido: vermelho esperado na "
    "primeira rodada; corrigir por blocos na fonte, nunca "
    "remascarar (sem || true, sem continue-on-error).",
    "4. Checks verdes ou vermelhos nomeados e aceitos pelo "
    "dono, um a um (build/node/playwright/python/test).",
    "5. Conferir HF_TOKEN/AURION_HF_REPO_ID: se existirem e "
    "hf_deploy seguir automatico, o merge publica a demo.",
    "6. So entao merge do PR#1 com aprovacao explicita "
    "nomeada do dono; sem auto-merge.",
]


def auditar_proposto():
    achados = []
    for nome in ("python-validate.yml", "hf_deploy.yml"):
        texto = (PROPOSTO / nome).read_text(encoding="utf-8")
        achados.append({
            "arquivo": nome,
            "sem_mascara": "|| true" not in texto
            and "continue-on-error" not in texto,
            "permissions_read": "contents: read" in texto,
            "timeout": "timeout-minutes" in texto,
            "deploy_automatico_main":
            "branches: [main" in texto})
    return achados


def checklist():
    return {"check_runs_pr1": 0,
            "causa": "GitHub Actions desligado nas "
                     "configuracoes do repositorio",
            "ci_afirmado": False,
            "passo_dono": PASSO_DONO,
            "workflows_branch": [
                {"arquivo": a, "gatilho": g, "nota": n}
                for a, g, n in WORKFLOWS_BRANCH],
            "proposta_auditada": auditar_proposto(),
            "ordem_merge": ORDEM_MERGE,
            "merge_feito": False, "selo": SELO}
