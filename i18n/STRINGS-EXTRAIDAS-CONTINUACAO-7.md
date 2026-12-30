# Strings extraídas — continuação 7 (30/12/2026)

108 chaves novas reais (885 → 993), nenhuma inventada. Verificação automática de proveniência: cada fragmento do valor pt-BR (entre `{param}` nos templates) ocorre verbatim na fonte, ignorando marcação inline e quebras de linha; 13 candidatas descartadas por já existirem como chave/valor (reuso na fiação). Templates `{param}` são a concatenação real da tela com o valor dinâmico nomeado. Traduções pt-PT/en/es internas, revisão nativa pendente.

Contagem por prefixo: verilastro 454, aurion 388, harpya 129, app 22.

## demo Verilastro `deployment/pages-demo/public/index.html` (JS dinâmico)

- `verilastro.ai_active_chain` = 'IA ativa · {chain}'
- `verilastro.ai_active_cache_chain` = 'IA ativa (cache) · {chain}'
- `verilastro.ai_degraded_status` = 'IA degradada ({status})'
- `verilastro.ai_cache_status` = 'IA (cache · {status})'
- `verilastro.ai_free_active` = 'free · ativa'
- `verilastro.ai_degraded_lower` = 'degradada'
- `verilastro.session_ttl_template` = 'Cria/renova a sessão do visitante (TTL absoluto de {minutes} min por IP).'
- `verilastro.bases_queryable` = '{count} bases consultáveis neste momento'
- `verilastro.bases_more_gated` = '(outras {count} capacidades ficam disponíveis à frente)'
- `verilastro.artifact_generated_download` = 'Artefato gerado: {file} — aba “Downloads” baixa os bytes.'
- `verilastro.last_download_ok` = 'Último download OK: {file} ({bytes} B, fonte={source}).'
- `verilastro.download_failed_browser` = 'Download falhou no navegador: {error}'
- `verilastro.confirm_write_action` = '✅ confirmar escrita: {action}'
- `verilastro.catalog_applications_count` = 'Aplicações do catálogo ({total}) — {exposed} expostas na demo'
- `verilastro.federated_scopes` = 'Escopos da consulta federada (knowledge): {scopes}'
- `verilastro.limits_f17_template` = 'Limites (F17): {limits}'
- `verilastro.network_quota_badge` = 'rede · quota {quota} por hora·IP'
- `verilastro.loop_ceiling` = '{steps} (teto {ceiling})'
- `verilastro.loop_active` = 'ativo'
- `verilastro.rbac_write_confirm` = 'RBAC: {rbac} · escrita exige confirmação: {confirm}'
- `verilastro.reading_list` = 'Leitura: {items}'
- `verilastro.writing_list` = 'Escrita: {items}'
- `verilastro.on_facade` = 'Na fachada: {facade}'
- `verilastro.tool_label` = 'Tool'
- `verilastro.reading_label` = 'Leitura'
- `verilastro.writing_label` = 'Escrita'
- `verilastro.tour_step_running` = '• em execução'
- `verilastro.tour_milestone` = 'Marco {minute} de 25 min · etapa {step}/{total} — {label} [dados sintéticos · DEMO —]'
- `verilastro.tour_step_failed` = 'Passo do tour falhou: {error}'
- `verilastro.tour_interrupted_full` = 'Roteiro interrompido na etapa {step}/{total}. Nenhuma alteração anterior foi desfeita; confirme-a na saída auditável.'
- `verilastro.caps_of_total` = '{exposed} de {total}'
- `verilastro.min_per_ip` = '{minutes} min / IP'
## demo Verilastro `deployment/pages-demo/public/index.html` (HTML)

- `verilastro.finance_entry_option` = 'financeiro — lançamento'
- `verilastro.time_record_option` = 'tempo — registro'
- `verilastro.ai_label` = 'IA'
## viewer Harpya `viewer-25dez/index.html` (JS dinâmico)

- `harpya.mixed_lower` = 'misto'
- `harpya.cad_conceptual_upper` = 'CAD CONCEITUAL'
- `harpya.area_density_hint` = 'área {area} m² × {density} kg/m²'
- `harpya.area_approx_density_hint` = 'área ≈ {area} m² × {density} kg/m²'
- `harpya.reserve_conceptual` = 'valor-reserva conceitual'
## viewer Harpya `viewer-25dez/index.html` (JS, fragmentos unidos)

- `harpya.premise_template` = 'Premissa da estimativa: densidades areais de {material} assumidas (asa {wing}, fuselagem {fuselage}, empenagem {tail} kg/m²) + reservas fixas de propulsão/sistemas/trem. É ordem de grandeza para estudo conceitual — não é cálculo estrutural, não inclui combustível/bateria, tripulação nem margens, e não valida a aeronave.'
## viewer Harpya `viewer-25dez/index.html` (JS dinâmico)

- `harpya.live_total_mass` = 'Massa total estimada {mass} quilogramas, com as premissas exibidas.'
- `harpya.numeric_value_label` = '{label} (valor numérico)'
## viewer Harpya `viewer-25dez/index.html` (JS, fragmentos unidos)

- `harpya.solver_none_p` = 'Nenhum solver está conectado a este viewer: não há cálculo aerodinâmico, estrutural, de desempenho ou de estabilidade rodando aqui — portanto nenhum resultado é exibido.'
## viewer Harpya `viewer-25dez/index.html` (JS dinâmico)

- `harpya.solver_needs_p` = 'Para existir de verdade, este modo precisaria de, no mínimo:'
- `harpya.solver_need_geometry` = 'geometria validada exportada do CAD (não só o desenho conceitual);'
- `harpya.solver_need_solver` = 'solver escolhido e auditado (método, malha e limites declarados);'
- `harpya.solver_need_loads` = 'casos de carga e condições definidos por responsável técnico.'
- `harpya.solver_honest_empty` = 'Até lá, qualquer número aqui seria invenção. Preferimos o vazio honesto.'
## viewer Harpya `viewer-25dez/index.html` (JS, fragmentos unidos)

- `harpya.cert_none_p` = 'Este viewer não verifica requisito normativo nenhum e a aeronave desenhada não é certificada nem está em processo de certificação por esta ferramenta.'
## viewer Harpya `viewer-25dez/index.html` (JS dinâmico)

- `harpya.cert_needs_p` = 'Certificação de verdade exigiria, entre outros:'
- `harpya.cert_need_basis` = 'base de certificação aplicável definida com a autoridade competente;'
- `harpya.cert_need_project` = 'projeto executivo assinado por responsável técnico habilitado;'
- `harpya.cert_need_tests` = 'ensaios, análises e documentação de conformidade rastreáveis.'
- `harpya.cert_no_seal` = 'Nenhum selo, checklist verde ou “aprovado” é mostrado porque nada foi verificado.'
- `harpya.wingspan_dim` = 'ENVERGADURA {value} m'
- `harpya.length_dim` = 'COMPRIMENTO {value} m'
## Aurion app 29/12 `your_files/aurion-bim/refino-reversa-29dez/app/app.js` (JS dinâmico)

- `aurion.no_kernel` = 'sem kernel'
- `aurion.execute_lower` = 'executar'
- `aurion.shortcut_suffix` = '· atalho {shortcut}'
- `aurion.selected_element` = 'selecionado: {id} · {category}'
- `aurion.declared_tolerance` = 'tolerância declarada {tolerance} m'
- `aurion.family_range_template` = 'faixa da família {min}–{max} {unit}'
- `aurion.type_level_note` = 'tipo {type} · nível {level}'
- `aurion.restrictions_template` = 'Restrições: {restrictions}'
- `aurion.command_not_found_template` = 'Comando não encontrado: {text}'
- `aurion.invalid_json_error` = 'JSON inválido: {error}'
- `aurion.refusal_status` = 'Recusa {status}: {error} — {detail}'
- `aurion.sketch_points_status` = 'sketch: {count} ponto(s) — Fechar sketch ou Sketch → extrusão'
- `aurion.wall_first_point_template` = 'parede: primeiro ponto {x}, {y} — clique no segundo'
- `aurion.inference_template` = '· inferência: {lines}'
- `aurion.distance_to` = '{distance} m até {target}'
- `aurion.no_neighbor_directions` = 'sem vizinho nas direções'
- `aurion.progress_verified` = 'Progresso {progress} — verificado no modelo'
- `aurion.favorite_label` = 'Favoritar {label}'
- `aurion.families_count_fav` = '{count} família(s) · favoritos ★ · recentes ↺'
- `aurion.conceptual_premise_suffix` = '· premissa/conceitual'
- `aurion.source_template` = 'fonte: {source}'
- `aurion.license_date` = 'licença: {license} · data: {date}'
- `aurion.attribution_template` = 'atribuição: {attribution}'
- `aurion.version_hash_lod` = 'versão {version} · hash {hash} · LOD proxy {proxyTri}tri/{proxyKb}KB × render {renderTri}tri'
- `aurion.rt_empty_decision` = 'RT: decisão vazia (0/21)'
- `aurion.sources_count_checked` = '{count} fonte(s) · conferido {date} · só permitido ingere sem autorização prévia'
- `aurion.species_count_own` = '{count} espécie(s) · ilustração própria, não é foto'
- `aurion.sinapi_line` = 'SINAPI {uf} · base {base} · seleção {selection} · confirmado RT {rt}'
## Aurion app 29/12 `your_files/aurion-bim/refino-reversa-29dez/app/index.html` (rótulos visíveis de opção; valor preservado ao fiar)

- `aurion.phase_demolition_label` = 'demolicao'
- `aurion.option_main_label` = 'principal'
- `aurion.workspace_full_label` = 'completo'
- `aurion.workspace_architecture_label` = 'arquitetura'
- `aurion.workspace_structure_label` = 'estrutura'
- `aurion.workspace_installations_label` = 'instalacoes'
- `aurion.workspace_joinery_label` = 'marcenaria'
- `aurion.workspace_landscaping_label` = 'paisagismo'
- `aurion.workspace_land_roads_label` = 'terreno-vias'
- `aurion.workspace_work_budget_label` = 'obra-orcamento'
- `aurion.flora_tree_label` = 'arvore'
- `aurion.flora_fruit_tree_label` = 'arvore_frutifera'
- `aurion.flora_palm_label` = 'palmeira'
- `aurion.flora_shrub_label` = 'arbusto'
- `aurion.flora_climber_label` = 'trepadeira'
- `aurion.flora_groundcover_label` = 'forracao'
- `aurion.flora_lawn_label` = 'gramado'
- `aurion.flora_interior_label` = 'interior'
- `aurion.light_full_sun_label` = 'sol_pleno'
- `aurion.light_full_sun_partial_label` = 'sol_pleno_meia_sombra'
- `aurion.light_partial_sun_label` = 'meia_sombra_sol'
- `aurion.light_partial_label` = 'meia_sombra'
- `aurion.light_partial_deep_label` = 'meia_sombra_sombra'
