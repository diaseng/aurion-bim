# Strings extraídas — continuação 11 (30/12/2026)

75 chaves novas reais (1384 → 1459), nenhuma inventada. Verificação automática de proveniência: cada fragmento do valor pt-BR (entre `{param}` nos templates) ocorre verbatim na fonte, ignorando quebras de linha e concatenação de strings — 75/75. Fontes: `skills.py` (blob 87bde1653cdb68967b0cd035ba1daf51928f3d93) e `demo_facade.py` (blob 7045909f400da6f1c9e5b23d1ed77d9f587600b1) de diaseng/themis-ai lidos via GitHub connector; `frontend/src/components/layout/ModuleSwitcherBar.tsx` (blob 5ed51837e523385a51237a88895184eea85a8be4) e `ConsolePanel.tsx` (blob 4ac97ccb5b5ccdb6f0955bd7f95e97cb959a7ba5) de diaseng/aurion-bim na branch `feat/i18n-pacotes-pais-30dez`. Traduções pt-PT/en/es internas, revisão nativa pendente. Categoria `documentos` já existia como valor (`verilastro.documents_scope_option`) e não foi duplicada; nomes de skill/módulo são identificador/dado e ficam como o servidor envia.

## Verilastro — categorias do catálogo (skills.py)

- `verilastro.skill_category_cadastro` = 'cadastro'
- `verilastro.skill_category_pesquisa` = 'pesquisa'
- `verilastro.skill_category_cliente` = 'cliente'
- `verilastro.skill_category_escritorio` = 'escritorio'

## Verilastro — descrições das 25 skills (skills.py SKILLS; também são as tools do agente)

- `verilastro.skill_cadastro_desc` = 'Cadastra um cliente no escritório (persistência durável).'
- `verilastro.skill_processo_desc` = 'Cadastra um processo e o vincula a um cliente.'
- `verilastro.skill_agenda_desc` = 'Agenda um compromisso (audiência, prazo, reunião).'
- `verilastro.skill_tarefa_desc` = 'Cria uma tarefa com prioridade e responsável.'
- `verilastro.skill_documento_desc` = 'Gera um documento jurídico, salva na memória e exporta (DOCX/PDF).'
- `verilastro.skill_ocr_desc` = 'Indexa um upload PDF/DOCX no acervo do escritório.'
- `verilastro.skill_pesquisa_juridica_desc` = 'Pesquisa legislação na base legal estática.'
- `verilastro.skill_rag_desc` = 'Recupera trechos relevantes da Base Jurídica (RAG).'
- `verilastro.skill_jurisprudencia_desc` = 'Pesquisa jurisprudência no provedor configurado.'
- `verilastro.skill_knowledge_desc` = 'Busca federada em todo o conhecimento do escritório (Knowledge Hub).'
- `verilastro.skill_timeline_desc` = 'Monta a linha do tempo (documentos, processos, tarefas, agenda) de um cliente.'
- `verilastro.skill_memoria_desc` = 'Busca nos documentos gerados e no acervo (memória documental).'
- `verilastro.skill_modelos_desc` = 'Lista os modelos documentais (internos + customizados).'
- `verilastro.skill_analise_documento_desc` = 'Analisa documento local (classificação, resumo, cláusulas, riscos com evidência).'
- `verilastro.skill_comparar_documentos_desc` = 'Compara dois documentos apontando diferença, local, impacto e evidência.'
- `verilastro.skill_review_tabela_desc` = 'Bulk review: tabela em lote sobre um conjunto de documentos com citação por documento/página, filtro, retry, revisão humana e export CSV.'
- `verilastro.skill_consulta_processo_desc` = 'Consulta metadados e movimentações de um processo no DataJud/CNJ pelo número CNJ ou alias do tribunal.'
- `verilastro.skill_pesquisa_profunda_desc` = 'Deep research: dossiê multi-fonte (legislação, KB, jurisprudência) com citação, lacunas e etapas; opcionalmente exporta md/json.'
- `verilastro.skill_operacional_desc` = 'Gestão operacional do escritório: lançamentos financeiros (honorários/despesas/custas), time tracking, resumos agregados e relatório gerencial com export CSV.'
- `verilastro.skill_tenants_desc` = 'Multi-tenancy: cria e administra escritórios isolados (registry, membros, resolução fail-closed e export por tenant).'
- `verilastro.skill_ambientes_desc` = 'Preflight de produção: ambiente atual (THEMIS_AMBIENTE), checks de infraestrutura e perfil do escritório com a fonte de cada campo (leitura).'
- `verilastro.skill_demo_desc` = 'Modo demonstração: ativação, reset para dados sintéticos (com backup, só em modo demo) e roteiro de demonstração offline.'
- `verilastro.skill_colaboracao_desc` = 'Comentários com menções @usuário em clientes/processos/tarefas/documentos, notificações e feed de atividade.'
- `verilastro.skill_edicao_dirigida_desc` = 'Edição cirúrgica dirigida: análise determinística de intenção de edição (alvo vs. abrangente), FileManifest do acervo (templates + documentos gerados com provenance), localização de alvo com evidência e bloco de contexto cirúrgico para o gerador (offline, sem LLM).'
- `verilastro.skill_conectores_desc` = 'Interoperabilidade com o escritório real: importa ICS (agenda), vCard (contatos) e e-mail .eml (com anexos); exporta a agenda em ICS e os clientes em vCard 3.0.'

## Verilastro — descrições das 13 rotas dedicadas (demo_facade.py extras)

- `verilastro.route_documento_context_desc` = 'upload → pergunta ancorada → diff → confirmar (v2; PDF escaneado/image vira job assíncrono de OCR com progresso por /demo/jobs)'
- `verilastro.route_ocr_assincrono_desc` = 'OCR das páginas escaneadas em segundo plano (timeout 45 s/página, concorrência 2) — quota própria por página/hora·IP'
- `verilastro.route_documento_analyze_desc` = 'análise de documentos do acervo (read-only)'
- `verilastro.route_documento_generate_desc` = 'geração determinística de documentos (tipos completos do gerador, rotulagem DEMO — forçada)'
- `verilastro.route_documento_montar_desc` = 'extração → proposta de cadastro processual → confirmação explícita no CRM'
- `verilastro.route_escritorio_office_desc` = 'lancamentos financeiros/time tracking (escritas preview → confirmar) e resumos/relatorios'
- `verilastro.route_crm_desc` = 'leituras FACT_FROM_CRM + escritas preview → confirmar (add_task, add_appointment, add_contact, add_observation, task_status) com auditoria'
- `verilastro.route_acervo_desc` = 'listagem do acervo do tenant demo'
- `verilastro.route_jobs_desc` = 'jobs assíncronos com progresso por etapas (query/analyze pesados)'
- `verilastro.route_support_desc` = 'canal de suporte do visitante (abrir ticket / consultar status)'
- `verilastro.route_editor_continuidade_desc` = "continuidade 'continue aquele documento': recuperar da memória do tenant demo para revisão e salvar nova versão (histórico preservado) — escrita com preview → confirmar"
- `verilastro.route_artefatos_download_desc` = 'download real dos artefatos gerados pela própria sessão (.docx/.pdf/.csv/…) ou do acervo demo — provenance fail-closed, limite de bytes F17'
- `verilastro.route_supervisor_agente_desc` = 'espelho read-only do Supervisor do agente: allowlist fail-closed (leitura vs escrita), RBAC real, caps do loop — nada executa aqui'

## Aurion — ModuleSwitcherBar + ConsolePanel (tsx)

- `aurion.workspace_module_selector_aria` = 'Seletor de modulos do workspace'
- `aurion.console_status_dock_template` = 'Status dock | {name}'
- `aurion.console_layout_template` = 'layout {preset} | implementation {implementation}'
- `aurion.console_pipeline` = 'Pipeline'
- `aurion.console_logs` = 'Logs'
- `aurion.console_session_summary` = 'Session summary'
- `aurion.console_product_label` = 'Produto:'
- `aurion.console_workflow_label` = 'Workflow:'
- `aurion.console_selected_elements_label` = 'Elementos selecionados:'
- `aurion.console_preset_label` = 'Preset:'
- `aurion.console_focus_label` = 'Foco:'
- `aurion.console_workspace_status` = 'Workspace status'
- `aurion.console_measure` = 'Medida'
- `aurion.console_no_active_dimension` = 'sem cota ativa'
- `aurion.console_constraint` = 'Constraint'
- `aurion.console_free` = 'livre'
- `aurion.console_snap` = 'Snap'
- `aurion.console_contextual` = 'contextual'
- `aurion.console_hint` = 'Hint'
- `aurion.console_no_context_hint` = 'Sem dica contextual'
- `aurion.console_handoff_pipeline` = 'Handoff pipeline'
- `aurion.console_shell_ribbon_loaded_log` = '[OK] shell ribbon carregada'
- `aurion.console_waiting_workspace_events_log` = '[INFO] aguardando eventos do workspace'
- `aurion.console_selected_items_template` = '{count} item(ns)'
- `aurion.console_stage_hub_detail` = 'entrada comercial'
- `aurion.console_stage_vesta_detail` = 'authoring base'
- `aurion.console_stage_technical_label` = 'Técnicas'
- `aurion.console_stage_atlas_detail` = 'job dispatch'
- `aurion.console_stage_chronos_detail` = 'schedule'
- `aurion.console_stage_hermes_detail` = 'sync e eventos'
- `aurion.console_stage_gaia_detail` = 'contexto geográfico'
- `aurion.console_stage_hephaestus_detail` = 'processamento pesado'
- `aurion.console_stage_closeout_detail` = 'custos e package'

## Fiação (sem chave nova)
- Demo Verilastro: labels Título/Prioridade/Prazo (opcional) marcados `data-i18n` (429 → 432 marcas no arquivo).
- Viewer Harpya: `<title>`, HUD modo/peça iniciais marcados `data-i18n` (97 → 100 marcas).
- Aurion: `ModuleSwitcherBar.tsx` (aria do seletor) e `ConsolePanel.tsx` (abas, resumo de sessão, métricas, pipeline, logs vazios) fiados com `t()`+`useI18nTick`; nomes de módulo/apresentação e valores do HUD ficam como dado.
- Catálogo Verilastro: com as descrições/categorias/rotas agora como valor pt-BR conhecido, o `data-i18n-server` da demo traduz nome/categoria/descrição ao trocar idioma; desconhecido segue como veio.
